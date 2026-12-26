# OPS-013 — All of Create 2.9 with a fresh world

## Release

CurseForge project 885460 lists client file 9916896 and server pack file 9916899
as the latest 1.21.1 NeoForge release on December 26, 2026. The server pack's
`variables.txt` requires NeoForge 21.1.267. The upstream server pack has no
separate changelog; the client release notes add Create: Oxidation and two fixes.

| Artifact | SHA-256 |
| --- | --- |
| `All_of_Create_v2.9_serverpack.zip` | `0688ff926a404a4a692e4c5f9f4a7a94aab13fc1febc1d0a6e94649b133879f0` |
| `neoforge-21.1.267-installer.jar` | `25bbe66e82205abeccdfd23bdac61e6a8e9ff1333885f3c9f31d392a5ec97e60` |

The new release lives at `/opt/minecraft/releases/all-of-create/2.9` and boots
with a new `world/`. The 2.6 release and its world stay intact for rollback.
The slot switch creates and verifies a final backup of the active 2.6 world.

## Host preflight

Use the dedicated `github-actions` SSH identity on port 2222. Transfer the
reviewed rollout files, verify the bundle SHA-256, and use its constrained
`sudo install` permission to place them in the root-owned directory
`/opt/parallel-works/aoc-v2.9-deploy`. Install the three `aoc-v2.9-*.service`
one-shot units from this repository into `/etc/systemd/system`, then reload
systemd. Before installing, inspect the host:

```bash
sudo test /opt/minecraft/slots/mc -ef /opt/minecraft/releases/all-of-create/2.6
sudo test -s /opt/minecraft/releases/all-of-create/2.6/world/level.dat
sudo systemctl is-active minecraft.service minecraft-backup-homestead.timer
sudo df -h /opt/minecraft
sudo ss -ntH state established '( sport = :25565 )'
```

The slot must point to 2.6, the primary service and backup timer must be
active, there must be room for the new release and a verified backup, and no
client may be connected during promotion. Check the latest backup verification
result and investigate failures before continuing.

## Stage and validate

```bash
sudo systemctl start aoc-v2.9-install.service
sudo systemctl start aoc-v2.9-validate.service
```

The installer verifies both pinned downloads, registers a separate release,
and creates a dedicated staging service on loopback port 25567. Validation
boots twice, checks the listener and world, and creates and reads back an
archive of the new world. The current 2.6 server remains on 25565. SkyFactory
stays paused while staging runs.

## Promote and verify

```bash
sudo systemctl start aoc-v2.9-promote.service
sudo test /opt/minecraft/slots/mc -ef /opt/minecraft/releases/all-of-create/2.9
sudo systemctl is-active minecraft.service minecraft-exporter-homestead.service minecraft-mod-watcher.service
curl -fsS http://127.0.0.1:5000/status
sudo systemctl start minecraft-backup-homestead.service
sudo systemctl start minecraft-backup-verify-homestead.service
```

Confirm `/status` reports `All of Create 2.9`, the game listener is reachable,
the new world has a `level.dat`, and the first new-world backup verifies. Then
publish the 2.9 client link and version text from the site changes.

If a later issue requires the old release, use the guarded switch. The 2.6
world and runtime are not modified by the 2.9 launch:

```bash
sudo /usr/local/sbin/minecraft-slot-switch mc all-of-create/2.6
```

## Diagnose the 2.9 startup errors

The server remains online, but its initial 2.9 startup logged 288 loot-table
parse errors and 55 recipe parse errors. The read-only diagnostic script checks
the live release, world, services, API, all 181 mod hashes, and the startup log.
It identifies affected namespaces and the jars containing their data. It
prints each check as it runs and saves a JSON report even if a check fails.

Run it from the VPS admin account:

```bash
sudo /usr/local/sbin/all-of-create-2.9-diagnostics
```

The report path is printed at the end under
`/var/log/aoc-v2.9-diagnostics/`. Exit code 0 means no findings, 2 means the
diagnostic completed with startup errors to review, and 1 means a check or
report write failed. An error message names the failed step immediately.
The script does not change mods, recipes, worlds, or services.
