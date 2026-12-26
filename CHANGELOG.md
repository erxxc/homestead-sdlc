# Changelog

## [Unreleased]
### Release
- Promoted All of Create 2.9 to the primary `mc` slot on December 26, 2026
  with a fresh, isolated world. The pinned NeoForge 21.1.267 release passed
  two staging boots, a read-back world archive, and a backup-first guarded
  switch. Its first production backup verified; the 2.6 world remains intact
  for rollback.

### Security
- Added a pinned, fail-closed All of Create 2.6 installation lane: the official
  pack and NeoForge 21.1.256 installer are SHA-256 verified, upstream dynamic
  bootstrap scripts are retained outside the executable path, NeoForge setup
  runs as `minecraft`, RCON credentials are injected at launch, and staging is
  constrained to a loopback listener and a 6 GiB systemd memory ceiling.
- Made release-slot changes transactional across every post-link operation.
  A failed integrity-baseline generation, service start, or health check now
  restores the prior symlink, profile, integrity baseline, and services.
- Configuration integrity now selects reviewed paths and baselines by active
  profile, preventing Homestead paths from blocking another isolated release.
- Fixed profile-variable handling in backup creation and verification:
  SkyFactory now archives `MC_WORLD_PARENT` instead of falling back to the
  Homestead world, and each verification lane honors its own `BACKUP_DIR`.
- GitHub Actions dependencies are pinned to immutable commit SHAs, including
  checkout, Python setup, CodeQL, ZAP, Checkov, SSH deployment, and markdown
  linting, removing mutable-tag execution from CI and deployment workflows.
- Custom-service hardening adds capability removal, read-only system views,
  private devices and temporary storage, narrow address families, and explicit
  write paths for the status API, audit logger, and mod watcher. A reviewed-path
  configuration-integrity gate is ready for KubeJS or future pack scripts.
- Administrative listeners are reduced to loopback where the service supports
  it, beginning with Uptime Kuma; OPS-006 documents equivalent Grafana and
  BlueMap changes plus the dual-firewall isolation required for Minecraft's
  wildcard RCON listener.
- Cloudflare Pages now sends CSP, HSTS, Permissions-Policy, clickjacking,
  MIME-sniffing, and referrer protections on every public site response.
- Uptime Kuma (C-019) moved from a per-user `pm2` daemon to a hardened native
  systemd unit: dedicated `uptime-kuma` system user, `ProtectSystem=strict`
  with the data dir as the only writable path, database no longer
  world-readable (it holds the Discord webhook), journald instead of
  unbounded log files, `OnFailure=` alerting with a 5-in-10-min start limit.
  Node upgraded 18.19.1 → 22.x from NodeSource via a manually verified
  keyring and pinned apt source (runbook OPS-005).
- Closed pentest finding F-001 / risk R-001: minecraft-exporter v0.24.0 reads
  the RCON credential from the restricted EnvironmentFile; no credential in
  the process list (threat model v1.3).
- Post-incident report for the 2026-08-13 backup integrity failure and RCON
  consumer outage (`reports/2026-08-13-backup-incident-and-rcon-remediation.md`).

### Added
- Promoted All of Create 2.6 to the primary `mc` slot after explicit NeoForge
  argument-file launch support, two clean staging boots, listener isolation
  checks, and a read-back world archive gate passed. Homestead 2.0.1 remains
  unchanged as the one-command rollback release; SkyFactory remains paused.
- Release-backed `mc` and `sb` slots with guarded, backup-first switching and
  automatic rollback. Homestead 2.0.1 now runs with a fresh world while the
  1.3.6 world, runtime, and final verified archive remain available. Its
  regenerable 35 GB BlueMap render cache was discarded to preserve backup
  headroom.
- Observability phase 2: profile availability SLOs, status-API player gauges,
  actionable Loki log alerts, monthly full-extraction restore drills, a weekly
  ntfy health digest, and a dedicated service-level Grafana dashboard.
- Monitoring depth pass: cloudflared metrics, predictive disk-capacity and
  monitoring-pipeline alerts, an expanded operations dashboard, and a
  provisioned Loki investigation dashboard for errors, Minecraft, audit, and
  backup streams.
- Centralized loopback-only logging with Loki 3.7 and Alloy: both Minecraft
  profiles, audit JSON, backup lifecycle logs, Nginx, and the systemd journal,
  with TSDB v13 storage, 14-day retention, and bounded ingestion.
- Uptime Kuma verified-backup heartbeat: the secret push URL remains root-only
  and uses Kuma's loopback listener; successful archive extraction is the only
  path that emits a heartbeat.
- Independent Homestead and SkyFactory backup lanes with profile-specific RCON
  ports, directories, verification heartbeats, retention caps, and staggered
  schedules to avoid disk and CPU contention.
- Hardened Cloudflare Tunnel installer for browser-based Grafana and Uptime
  Kuma administration: unprivileged service, file-backed token, loopback-only
  metrics, and no new inbound firewall exposure.
- Observability phase 1: separate Homestead and SkyFactory exporters,
  Prometheus alert rules, Alertmanager notification routing, bounded 30-day /
  2 GB metric retention, service and per-profile backup telemetry, and a
  provisioned Parallel Works Grafana overview. OPS-009 packages the root-owned
  changes as a portable, idempotent installer and defines a Cloudflare
  Access-protected browser administration path without public admin ports.
- Profile-aware public status and landing pages: SkyFactory sessions receive a
  dedicated landing page and intentional map-offline response while API status,
  player counts, backups, audit, alerts, and metrics remain available.
- OPS-008 and guarded release slots for reversible, isolated modpack sessions.
  SkyFactory 4.2.4 and both Homestead releases keep separate worlds, Java
  runtimes, logs, integrity baselines, and backups.
- OPS-007 defines a parallel, loopback-only migration lane for the planned
  Minecraft 1.21.1 NeoForge server pack, with a fresh-world feature matrix,
  promotion gates, and an exact rollback sequence that preserves the complete
  Fabric 1.20.1 runtime.
- Failure alerting (runbook OPS-004): a templated `minecraft-alert@.service`
  pushes an ntfy notification whenever a monitored unit enters failed state —
  native `OnFailure=` on the backup/verify/prune/audit/mod-watcher units,
  drop-in coverage for logrotate, minecraft, status-api, and the exporter.
  Closes the silent-failure gap behind the 2026-08-18 unnoticed backup
  refusal and the 4-month logrotate failure. The audit and mod-watcher
  crash-loops now trip a start limit (5 failures / 10 min) so they page
  instead of restarting forever.
- Public site: new Ops & Security page documenting the pipeline, backup
  lifecycle, supply-chain gate, pentest/threat-model process (including the
  F-001 arc and the 2026-08-13 incident), and measured performance —
  linked from every page nav, the command palette, and a new SDLC
  changelog entry.
- Installed the OPS-003 performance stack 2026-08-13 (spark, FerriteCore,
  ModernFix, Krypton, Lithium) via `security/install-mods.sh` — every jar
  SHA-512-verified, compatibility preflighted against the live loader, and
  admitted through the R-003 checksum gate (428 mods baselined).
- OPS-003 runbook: spark-first performance mod rollout (FerriteCore,
  ModernFix, Krypton, Lithium pinned with SHA-512 from Modrinth) through the
  existing mod supply-chain gate, plus world-border/Chunky pre-generation
  phase.
- Backup service now runs at Nice=19 with idle I/O scheduling so the
  midnight archive never competes with the game tick.
- World-consistent backup script: RCON save-off → save-all flush → tar to
  `.part` → atomic rename → save-on, with a ≥20 GiB free-disk preflight;
  prune now removes undersized truncation stubs when a healthy archive exists.
- Repo-managed backup lifecycle: codified daily backup units, new scheduled
  verification (00:45 UTC), and size-capped pruning (50 GiB cap, min 2 kept)
  replacing the on-VPS cron age-based cleanup; deployed via GitHub Actions
  with logrotate coverage for verify/prune logs. See runbook OPS-002.

### Fixed
- Uptime Kuma status checks now use the local API profile endpoints to avoid
  false flapping from sending two one-minute probes through the public
  rate-limited proxy. A separate five-minute `/health` probe retains public
  DNS, TLS, and reverse-proxy coverage. Notifications are ntfy-only.
- Security audit logging now detects Minecraft `latest.log` truncation and
  replacement instead of retaining a stale byte offset after restart or
  rotation. A systemd-managed state directory permits atomic state updates;
  the legacy state migrates automatically and records file identity.
  Regression tests cover append, truncate, replace, and legacy-state paths.
- Uptime Kuma had been crash-looping since the 2026-05-14 reboot — 102 days
  with no availability monitoring or Discord alerts (C-019 dark, including
  through the 2026-05-23 PoC summary). Root cause: the SQLite data dir was
  root-owned while pm2 ran the process as the admin user, so every start
  died on its first write and pm2 relaunched it every ~3 s (382k restarts,
  9.1 GB of pm2 logs — a large share of the "base disk growth" that forced
  the 2026-08-18 backup-cap rightsizing). Ownership fixed and logs flushed
  2026-08-24; supervision moved under systemd so it can never be silent
  again. Post-incident report:
  `reports/2026-08-24-uptime-kuma-outage.md`.
- Docs: `infrastructure/README.md` claimed `mc-restart` runs from a systemd
  timer — it runs from root's crontab (Sundays 03:00 UTC).
  `monitoring/uptime-kuma/README.md` pointed at a non-existent
  `/var/lib/uptime-kuma/kuma.db`; the data lives in `/opt/uptime-kuma/data`.
  Kuma's "Voice Chat" monitor is documented as misconfigured (TCP probe of
  a UDP port).
- Nightly logrotate run no longer exits 1 (failing silently since 2026-04-26):
  `minecraft-logrotate.conf` and the stock nginx package config both claimed
  the nginx logs, so logrotate flagged a duplicate and marked the unit failed
  every night — rotation itself kept working via our stanza. Resolution keeps
  the repo-managed 30-day stanza as sole owner, deletes the stock
  `/etc/logrotate.d/nginx`, and adds a deploy validation that fails if the
  stock file reappears.
- Backup retention cap rightsized 50 → 35 GiB (2026-08-18): base disk usage
  growth left less than the backup preflight's 20 GiB floor free with three
  archives retained, so the 00:00 backup correctly refused to run. Two
  archives steady-state restores writing headroom; sizing rule documented
  in OPS-002.
- RCON secrets-file parsing in status API, player-count metric script, and
  restart script now reads the `RCON_PASSWORD=` line instead of the whole
  file, tolerating the multi-line EnvironmentFile format OPS-001 introduces.
- Exporter unit passes `--web.listen-address=127.0.0.1:9225` — minecraft-exporter
  v0.24.0 ignores the legacy config-file listen address.
- OPS-001 secrets step is now an idempotent file rewrite with expanded
  post-change validation (exporter port, status API online flag, UFW check).

### Changed
- August 2026 dependency refresh via Dependabot: actions/checkout v7,
  markdownlint-cli2-action v24, flask-cors 6.0.5 merged; checkov-action,
  setup-python v7, and codeql-action 4.37.3 bumps in review.
- Quarterly threat-model review completed 2026-08-13 (v1.2) — no new threats,
  next review 2026-11-13.

### Fixed
- Deploy validation now retries the local status API check until the service
  accepts connections, fixing a restart race that failed otherwise healthy
  deploys.

## SDLC hardening — 2026-05-24
### Added
- Manual GitHub Actions launch triggers for ZAP, CodeQL, and Checkov evidence scans.
- Post-PR audit follow-up report covering VPS deploy, backup verification, Nginx tuning, and scan evidence updates.

### Changed
- Expanded GitHub Actions deploy to install runtime files on the VPS, restart affected services, and validate local API and metric health.
- Updated backup verification logging and archive path checks for clearer PASS/FAIL evidence.
- Tightened Minecraft logrotate validation with explicit `su root root` directives.

### Security
- Disabled ZAP GitHub issue writing while preserving scan artifacts.
- Tuned live BlueMap Nginx handling for `robots.txt` and security headers on non-2xx responses.

## [1.3.6] — 2026-05-15
- Minor modpack update — no notable changes

## [1.3.5] — 2026-05-07
- Minor modpack update — no notable changes

## [1.3.4] — 2026-05-02
### Changed
- Upgraded Homestead modpack 1.3.1 → 1.3.4
- JVM heap increased to Xmx10G for expanded mod set
- RAM baseline: 4.3GB (down from 8.8GB after client mod cleanup)
### Fixed
- Obsidian smithing template (Obsidian Equipment Reworked 0.4)
- Abacus out-of-memory error
### Added
- Create: Slice & Dice
### Removed
- JER (was causing server crashes)
- Client-only mods from server deployment

## [1.3.1] — 2026-04-10
### Added
- Initial Homestead server launch on Fabric 1.20.1

## SDLC PoC — 2026-04-26
### Added
- Initial repository structure
- CI/CD pipeline scaffolding
