#!/usr/bin/env python3
"""Read-only live checks and startup-error report for All of Create 2.9."""

import collections
import datetime as dt
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import urllib.request
import zipfile


RELEASE = Path("/opt/minecraft/releases/all-of-create/2.9")
SLOT = Path("/opt/minecraft/slots/mc")
REPORT_DIR = Path("/var/log/aoc-v2.9-diagnostics")
ERROR = re.compile(r"\[[^]]+/ERROR\]")
RECIPE = re.compile(r"Parsing error loading recipe ([a-z0-9_.-]+):")
NAMESPACE = re.compile(r"\]:([a-z0-9_.-]+):")

report = {
    "started_utc": dt.datetime.now(dt.timezone.utc).isoformat(),
    "release": str(RELEASE),
    "status": "running",
    "checks": {},
    "findings": {},
}
step = "initialization"


def say(message):
    print(message, flush=True)


def check(name, function):
    global step
    step = name
    say(f"[CHECK] {name} ...")
    result = function()
    report["checks"][name] = result
    say(f"[PASS]  {name}")
    return result


def run(command, *, cwd=None, timeout=90):
    result = subprocess.run(
        command, cwd=cwd, text=True, capture_output=True, timeout=timeout, check=False
    )
    if result.returncode:
        detail = (result.stderr or result.stdout).strip().splitlines()
        raise RuntimeError(
            f"{' '.join(command)} exited {result.returncode}: "
            + (detail[-1][:300] if detail else "no details")
        )
    return result.stdout.strip()


def check_release():
    if not SLOT.samefile(RELEASE):
        raise RuntimeError("mc slot does not point to the 2.9 release")
    world = RELEASE / "world" / "level.dat"
    if not world.is_file() or world.stat().st_size == 0:
        raise RuntimeError("fresh world/level.dat is missing or empty")
    return {"slot": str(SLOT.resolve()), "world_level_bytes": world.stat().st_size}


def check_services():
    services = [
        "minecraft.service",
        "minecraft-exporter-homestead.service",
        "minecraft-mod-watcher.service",
        "minecraft-backup-homestead.timer",
        "minecraft-backup-verify-homestead.timer",
    ]
    states = {service: run(["systemctl", "is-active", service]) for service in services}
    return states


def check_api():
    with urllib.request.urlopen("http://127.0.0.1:5000/status", timeout=8) as response:
        data = json.load(response)
    if (
        not data.get("online")
        or data.get("server", {}).get("version") != "All of Create 2.9"
    ):
        raise RuntimeError("status API does not report All of Create 2.9 online")
    return {"online": True, "version": data["server"]["version"]}


def check_mods():
    mods = RELEASE / "mods"
    baseline = RELEASE / "mod_checksums.sha256"
    if not baseline.is_file():
        raise RuntimeError("mod checksum baseline is missing")
    expected = sum(1 for line in baseline.read_text().splitlines() if line.strip())
    jars = sorted(mods.glob("*.jar"))
    if len(jars) != expected:
        raise RuntimeError(
            f"mod jar count {len(jars)} differs from baseline {expected}"
        )
    run(["sha256sum", "--check", str(baseline)], cwd=mods, timeout=180)
    return {"jar_count": len(jars), "sha256": "passed"}


def inspect_log():
    log = RELEASE / "logs" / "latest.log"
    if not log.is_file():
        raise RuntimeError("latest.log is missing")
    counts = collections.Counter()
    namespaces = collections.Counter()
    examples = collections.defaultdict(list)
    with log.open(errors="replace") as stream:
        for line in stream:
            if not ERROR.search(line):
                continue
            if "Couldn't parse element" in line:
                category = "loot_table_parse"
                match = NAMESPACE.search(line)
            elif "Parsing error loading recipe" in line:
                category = "recipe_parse"
                match = RECIPE.search(line)
            elif "invalid dist DEDICATED_SERVER" in line:
                category = "client_class_on_server"
                match = None
            elif "Native backend failed to load" in line:
                category = "powergrid_native_backend"
                match = None
            else:
                category = "other"
                match = None
            counts[category] += 1
            if match:
                namespaces[match.group(1)] += 1
            if len(examples[category]) < 3:
                examples[category].append(line.strip()[:350])
    summary = {
        "error_count": sum(counts.values()),
        "categories": dict(counts),
        "namespaces": dict(namespaces.most_common(20)),
        "examples": dict(examples),
        "log": str(log),
    }
    report["findings"]["startup_errors"] = summary
    for category, count in counts.most_common():
        say(f"[FIND]  {category}: {count}")
    if namespaces:
        say(
            "[FIND]  top affected namespaces: "
            + ", ".join(f"{name}={count}" for name, count in namespaces.most_common(8))
        )
    return {"lines_with_errors": summary["error_count"]}


def inspect_jar_sources():
    namespaces = set(report["findings"]["startup_errors"]["namespaces"])
    sources = collections.defaultdict(list)
    unreadable = []
    for jar in sorted((RELEASE / "mods").glob("*.jar")):
        try:
            with zipfile.ZipFile(jar) as archive:
                found = {
                    parts[1]
                    for name in archive.namelist()
                    if name.startswith("data/")
                    for parts in [name.split("/", 2)]
                    if len(parts) == 3 and parts[1] in namespaces
                }
            for namespace in found:
                sources[namespace].append(jar.name)
        except (OSError, zipfile.BadZipFile) as exc:
            unreadable.append(f"{jar.name}: {exc}")
    if unreadable:
        raise RuntimeError("unreadable mod jars: " + "; ".join(unreadable[:5]))
    result = {name: names[:12] for name, names in sorted(sources.items())}
    missing = sorted(namespaces - sources.keys())
    report["findings"]["namespace_sources"] = result
    report["findings"]["namespaces_without_mod_data"] = missing
    say(
        f"[FIND]  {len(result)} affected namespaces have mod data; {len(missing)} do not"
    )
    return {"jars_scanned": len(list((RELEASE / "mods").glob("*.jar")))}


def save_report():
    REPORT_DIR.mkdir(mode=0o750, parents=True, exist_ok=True)
    stamp = dt.datetime.now(dt.timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    target = REPORT_DIR / f"report-{stamp}.json"
    with tempfile.NamedTemporaryFile(
        mode="w", encoding="utf-8", dir=REPORT_DIR, prefix=".report-", delete=False
    ) as output:
        json.dump(report, output, indent=2, sort_keys=True)
        output.write("\n")
        temporary = Path(output.name)
    temporary.chmod(0o640)
    os.replace(temporary, target)
    say(f"[REPORT] {target}")


def main():
    if os.geteuid() != 0:
        say("[ERROR] run with sudo to read the release and write the report")
        return 1
    result_code = 0
    try:
        check("active release and fresh world", check_release)
        check("services and backup timers", check_services)
        check("local status API", check_api)
        check("mod inventory and SHA-256 baseline", check_mods)
        check("startup log classification", inspect_log)
        check("mod data source scan", inspect_jar_sources)
        report["status"] = (
            "completed_with_findings"
            if report["findings"]["startup_errors"]["error_count"]
            else "passed"
        )
        say(f"[RESULT] {report['status']}")
        result_code = 2 if report["status"] == "completed_with_findings" else 0
    except (
        OSError,
        RuntimeError,
        subprocess.TimeoutExpired,
        ValueError,
        zipfile.BadZipFile,
    ) as exc:
        report["status"] = "failed"
        report["failed_step"] = step
        report["failure"] = str(exc)
        say(f"[ERROR] {step}: {exc}")
        result_code = 1
    finally:
        report["finished_utc"] = dt.datetime.now(dt.timezone.utc).isoformat()
        try:
            save_report()
        except OSError as exc:
            say(f"[ERROR] could not save report: {exc}")
            result_code = 1
    return result_code


if __name__ == "__main__":
    sys.exit(main())
