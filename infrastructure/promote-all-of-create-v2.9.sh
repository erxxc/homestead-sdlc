#!/bin/bash
# Promote the validated fresh 2.9 world while retaining 2.6 for rollback.
set -euo pipefail
[ "${EUID:-$(id -u)}" -eq 0 ] || { echo "run as root" >&2; exit 1; }

OLD=/opt/minecraft/releases/all-of-create/2.6
TARGET=/opt/minecraft/releases/all-of-create/2.9
STAGING=minecraft-all-of-create-v2.9-staging.service
COMMITTED=0
PREPARED=0

set_property() {
  local file=$1 key=$2 value=$3 tmp line found=0
  tmp=$(mktemp "${file}.XXXXXX")
  while IFS= read -r line || [ -n "$line" ]; do
    if [[ "$line" == "$key="* ]]; then printf '%s=%s\n' "$key" "$value" >>"$tmp"; found=1
    else printf '%s\n' "$line" >>"$tmp"; fi
  done <"$file"
  [ "$found" -eq 1 ] || printf '%s=%s\n' "$key" "$value" >>"$tmp"
  mv -f "$tmp" "$file"
  chown minecraft:minecraft "$file"
  chmod 0600 "$file"
}
restore_staging_listener() {
  set_property "$TARGET/server.properties" server-ip 127.0.0.1
  set_property "$TARGET/server.properties" server-port 25567
  set_property "$TARGET/server.properties" rcon.port 25577
}
cleanup() {
  local rc=$?
  trap - EXIT
  if [ "$rc" -ne 0 ] && [ "$COMMITTED" -eq 0 ]; then
    if [ "$(readlink -f /opt/minecraft/slots/mc)" = "$TARGET" ]; then
      echo "Post-promotion check failed; restoring All of Create 2.6" >&2
      /usr/local/sbin/minecraft-slot-switch mc all-of-create/2.6 || true
    fi
    if [ "$PREPARED" -eq 1 ] && [ "$(readlink -f /opt/minecraft/slots/mc)" != "$TARGET" ]; then
      restore_staging_listener
    fi
  fi
  exit "$rc"
}
trap cleanup EXIT

[ "$(readlink -f /opt/minecraft/slots/mc)" = "$OLD" ] || { echo "mc must still point to 2.6" >&2; exit 1; }
systemctl is-active --quiet minecraft.service "$STAGING"
[ -s "$TARGET/world/level.dat" ] || { echo "2.9 staging world is missing" >&2; exit 1; }
[ -f "$TARGET/.parallel-works-profile.env" ] || { echo "2.9 release metadata is missing" >&2; exit 1; }
find /opt/minecraft/backups/all-of-create-staging -maxdepth 1 -name 'world-*.tar.gz' \
  -newer "$TARGET/UPSTREAM-PROVENANCE.txt" -print -quit | grep -q . || {
  echo "validated 2.9 staging world archive is missing" >&2; exit 1;
}
if ss -ntH state established '( sport = :25565 or sport = :25567 )' | grep -q .; then
  echo "a game client is connected" >&2; exit 1
fi

# The guarded switch creates and verifies a final 2.6 backup before stopping mc.
systemctl stop "$STAGING"
set_property "$TARGET/server.properties" server-ip ""
set_property "$TARGET/server.properties" server-port 25565
set_property "$TARGET/server.properties" rcon.port 25575
set_property "$TARGET/server.properties" motd "All of Create 2.9"
PREPARED=1
/usr/local/sbin/minecraft-slot-switch mc all-of-create/2.9

ready=0
for _ in $(seq 1 180); do
  systemctl is-failed --quiet minecraft.service && break
  if systemctl is-active --quiet minecraft.service \
    && grep -q 'Done (' "$TARGET/logs/latest.log" 2>/dev/null \
    && timeout 1 bash -c '</dev/tcp/127.0.0.1/25565' 2>/dev/null \
    && curl -fsS http://127.0.0.1:5000/status 2>/dev/null | grep -q '"version":"All of Create 2.9"'; then
    ready=1; break
  fi
  sleep 5
done
[ "$ready" -eq 1 ] || { echo "2.9 failed post-promotion checks" >&2; exit 1; }
systemctl is-active --quiet minecraft-exporter-homestead.service minecraft-mod-watcher.service
COMMITTED=1
trap - EXIT
echo "RESULT: PASS"
echo "mc -> $(readlink -f /opt/minecraft/slots/mc)"
echo "Rollback: /usr/local/sbin/minecraft-slot-switch mc all-of-create/2.6"
