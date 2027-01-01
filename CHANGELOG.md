# Changelog

> Windows delivery: this package is included in [MSI 1.7.0.1](https://github.com/townlight/townlight/releases/tag/townlight-beta-1-windows-1.7.0.1); [installed acceptance](https://github.com/townlight/townlight/releases/download/townlight-beta-1-windows-1.7.0.1/ACCEPTANCE-Windows-1.7.0.1.md) applies only to the identified artifact. Earlier entries retain their original release context.


All notable changes to TownLight Station will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and this project uses [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

- License note: versions already released keep the license they shipped with (AGPL-3.0-only); new versions are Apache-2.0 for code and CC BY 4.0 for documents.

### Changed
- Bumped the Townlight Core pin to `townlight-core==1.3.0.dev6` and raised the FastAPI lower bound to `>=0.135,<1` for the Agent-Ready middleware.
- Updated README, user manual, landing page, and Agent API guide for the Agent-Ready Standard v1.0 surface and `townlight.org` links.
- Pinned GitHub Actions to commit SHAs in the Windows contracts, operator UI, and CodeQL workflows and added an `agent-manifest` CI job.
- Fixed the `agent-manifest` CI check name so the Dependabot update keeper matches it, and pinned the keeper workflow to townlight/.github commit `1297cd344f0b6e34d8f8e01229f60f936c9dd25b`.
- Isolated Agent-Ready tests from the real Agent Access sidecar (the test app is built per test after `conftest.py` isolation, with a test that the real profile path is never used) and added a real `create_app` test that verifies the Agent-Ready mount, `/health` readiness behavior, and public OpenAPI response media types.
- Split the public rate limit into a discovery bucket at the configured limit and a separate playback bucket at 10 times that limit, capped at 600 per minute (the maximum supported rate limit), so video range requests are not blocked by discovery traffic; added `Cache-Control: no-store`, `Referrer-Policy: no-referrer`, `X-Content-Type-Options: nosniff`, and the operator Content-Security-Policy headers to Agent-Ready 403/429 replies and all handled responses.
- `/health` now returns `503` when the recorder database is not ready instead of an unhandled `500`; added a `dev` optional-dependency extra (`pytest`) so `pip install -e ".[dev]"` installs the test runner; added Content-Security-Policy header tests.
- Corrected docs and manifest wording for `/health` readiness and fields, playback response media types (`video/mp4`, `text/vtt`, `video/mp2t`), operator console static assets versus operator API routes, API docs reachability on loopback, the Windows-installed recorder `TOWNLIGHT_STATION_STAFF_API_KEY` environment variable, and the pinned Townlight Core source install step; fixed `beta-1/USER-MANUAL.md` links and replaced remaining `townlight.github.io` links with `townlight.org`.
- Added root `ruff.toml` (excludes vendored `beta-1/media-source`, marks `townlight_station` first-party) and ordered imports in `operations.py`.

- Recorder storage made before the Apache-2.0 relicense is adopted on upgrade instead of refused.

- Replaced the withdrawn one-station-week/three-station-week commissioning checks with the current
  exact-candidate fresh-install, configure, run, restart, and four-to-eight-hour beta-soak evidence
  boundary. Added an honest public project-status report and marked historical proof language as
  superseded without changing the candidate-specific records.

### Added
- Added the ForkCommons Agent-Ready Standard v1.0 surface for unreleased `main`: `/robots.txt`, `/llms.txt`, `/api/v1/public/openapi.json`, operator-managed public-agent policy and rate limits, scoped delegated Bearer tokens, `POST /api/v1/agent/mcp` (`station_health`), and the persisted agent audit log. The operator console, recording, scheduling, playout, publication, and API docs routes are human-only gates blocked for agent Bearer tokens. `install-manifest.json` records Level 1 for the packaged 0.4.4 MSI and Level 3 for unreleased `main`.

- Commissioning now uses the canonical 11-screen operator workflow over the server's 22 ordered
  authority checks. Every current check is assigned exactly once; missing, unknown, or duplicated
  authority remains visibly blocked with its evidence, and an unmapped server-selected current step
  overrides stale browser navigation instead of falling back to a different screen. Publishing and
  automation gaps use explicit server-owned routes to their existing setup workspaces. The displayed
  30-minute objective is labeled as an operator target that still requires separate timed proof.

- The live-audio worker process proof now waits for a bounded real UDP datagram from its generated
  fixture before transferring the input port to the worker. This removes a fixed startup sleep that
  could race under load while retaining the end-to-end decoded-audio amplitude assertion.

- Added a bounded, deterministic as-run runtime-projection foundation that accepts
  only already authenticated catalog/schedule-enriched journal takes, exposes
  explicit unavailable states, and renders escaped UTC CSV/XMLTV without asserting
  export delivery or field proof.

- Added single-writer SQLite persistence for a bounded as-run projection checkpoint
  and append-only immutable projection evidence. Exact replay is durable and
  idempotent across restart; conflicting evidence and checkpoint rollback fail closed.

- Added authenticated Setup Admin/Meeting Operator bounded as-run page and CSV/XMLTV
  export reads with server-attributed append-only access audit records. No browser
  route can submit an aired fact, catalog binding, schedule binding, or projection.

- Added a trusted durable-journal adapter for timed scheduled-airing events. It
  persists replay-safe projections with exact schedule/catalog joins where
  available, and explicitly marks unavailable taxonomy/authority and untimed gaps.

- The operator console now includes a Publishing authority workspace. Enabled Setup Admins can
  create and revise bounded account and target records with the server's exact compare-and-swap
  revision, while permitted readers can inspect redacted current records, bounded immutable
  history, and the authoritative commissioning readiness state. The browser accepts no credential
  secret or trusted connection-test evidence and explicitly distinguishes connection authority
  from publication, delivery, receiver acceptance, and audience reach.

- Caption egress evidence now has an append-only SQLite authority bound to the exact installed
  candidate/source commit, channel output configuration and sink, committed schedule report and
  asset, caption policy revision, caption track revision/digest, proof-owned MPEG-TS artifact hash,
  and independent decoded-text digest. Verified outcomes require nonempty decoded cues and exact
  expected/decoded count and digest equality; stale policy, track, schedule, or output bindings fail
  closed. The independent decoder now accepts only an exact executable path, hashes that decoder,
  bounds capture/output size and execution time, parses its SRT result, and hashes canonical semantic
  text; a real generated CEA-708 MPEG-TS capture proves the path. Durable proof jobs now bind the
  precomputed expected window, enforce one active request per channel/sink, advance by leased CAS,
  recover expired work without retaining partial capture facts, and atomically append the immutable
  proof with terminal completion. Authenticated per-channel APIs now create those jobs from bounded
  operator intent only: the server requires the exact acknowledged asset on a fresh on-air runtime,
  selects a future cue-bearing window, derives policy/track/candidate/configuration facts, rejects
  forged authority fields, and exposes channel-scoped job status plus bounded proof history. The
  channel controller now serializes caption and loudness use of the exact final-sink capture tap,
  renews leases while waiting/capturing/analyzing, starts only inside the bounded scheduled on-air
  window, verifies every worker identity and artifact digest, atomically promotes the proof-owned
  transport, independently decodes it off-loop, rechecks candidate/configuration authority at the
  final write boundary, and atomically records either verified or honest mismatch evidence. Disabled
  or controllerless channels and every operational failure become durable failed truth while cleanup
  removes only deterministic TownLight-owned artifacts. The service uses only a private absolute
  decoder path, and the installer now stages a pinned hash-verified BtbN LGPL FFmpeg executable and
  its license with decoder hashes in the candidate and installation receipts.

- Asset caption authority now stores bounded, ordered, non-overlapping cue sets against the exact
  content-addressed media identity, language, and CEA service. Writes require ready media, reject
  on-air mutation and identity rebinding, use compare-and-swap revisions, and append a complete
  immutable cue snapshot for every accepted change. Authenticated asset routes expose compact track
  lists and full current/audit reads; only Setup Admins may replace cue authority, and caller-forged
  actor, audit, path identity, stale revision, oversized body, or occupied service slots fail closed.
  The Media console now provides a responsive per-asset editor with bounded WebVTT/SRT import,
  timing/text validation, source provenance, current cue digest, and immutable revision visibility.
  Scheduled playout now selects the channel-policy-matching track only after the exact asset take is
  acknowledged, translates the committed media offset into bounded worker-relative cue delays,
  catches up still-active cues, skips expired cues, and fails visibly on a mismatched worker
  acknowledgment without treating dispatch as decode-back proof.

- Setup Admins can now persist a stopped-channel CEA-708/disabled policy with bounded service and
  language metadata through the operator console and an audited revision-guarded API. Worker
  protocol v7 carries the exact durable authority before Ready; the media graph applies the selected
  service and rejects caption cues when the policy is disabled or absent.

- Setup Admins can now append accepted or rejected external receiver evidence for an exact enabled
  output. The server binds each immutable receipt to the authenticated actor, verified installed
  candidate, and canonical output configuration; stale receipts remain historical and cannot turn
  headend readiness or commissioning green. Local transport and external evidence remain separate in
  both the API and operator console.

- Output proof now captures the exact selected UDP/SRT branch rather than a shared loudness/mux
  variant. The bounded request supports the required ten-minute commissioning sample, migrates
  existing proof/job tables without losing history, and advances commissioning only for a current
  candidate/configuration-bound passing 600-second proof.

- Commissioning support bundles now receive an append-only operator-attributed receipt only when the
  server can bind them to a completed guided broadcast. The commissioning report reopens the
  managed ZIP and verifies its current size and SHA-256; missing or changed bytes fail closed.

- StationBox network readiness now uses the configured Windows Time source for a bounded
  three-sample UDP request/reply proof. A hostname-backed completed exchange proves name resolution;
  SRT, arbitrary destinations, headend delivery, and receiver acceptance remain explicitly unknown.

- A shared-machine Windows Sandbox ownership guard now serializes pre-launch checks, rejects any
  active or unknown sandbox owner, records only exact harness-launched process identity in immutable
  evidence, and contains no broad cleanup or process-termination path. Its exact-name process
  snapshot works under the ordinary user token instead of requiring elevated CIM access. Read-only
  checks now report `none_observed`, exact TownLight ownership, or `external_or_unclaimed` instead
  of calling an idle instant "available"; every observed process remains a no-touch launch blocker.
  The clean-install harness uses that guard as its only launch path, mounts only the exact candidate,
  installer verifier, and guest harness as separate read-only inputs, writes only to a dedicated
  TownLight ProgramData evidence boundary, authenticates the exact clean commit and installer on
  both sides, and waits for guest-authored evidence without terminating the shared Sandbox host.

- Windows development Cargo execution now starts through a checked-in GStreamer environment wrapper,
  with the target runner retained as a second fail-closed boundary, preventing test binaries and their
  child processes from opening modal missing-runtime dialogs.

- Installer preflight now rejects an existing TownLight application tree, service, or matching AppId uninstall registration before `ssInstall` can replace binaries, remove the private runtime, or stop a working service. It atomically claims an empty candidate directory, uses no-overwrite file staging, rejects an existing runtime root, and rolls back only candidate-owned application/services. The full setup executable is clean-install/reinstall-only; signed maintenance updates remain the in-place path, while ProgramData preserved by uninstall still permits reinstall.

- Fresh TownLight Station repository and native Rust control-plane foundation.
- Versioned station-profile read/write API with typed JSON errors.
- SQLite WAL persistence using the database runtime included with Windows.
- Validation for station identity, operator-visible name, and IANA timezone.
- HTTP health endpoint and end-to-end transport tests.
- Optimistic revision checks that reject stale station-profile updates without losing the winning change.
- Acyclic workspace boundaries for the domain model, SQLite storage, HTTP API, and `stationd` process.
- Versioned, bounded command and event frames for the channel-worker boundary, including incompatible-version and truncation rejection.
- Durable per-channel event journals with checksums, strict sequences, identity isolation, synchronized writes, restart recovery, and visible corruption failures.
- Executable `channel-worker` process that journals readiness, heartbeat, plan, rejection, and shutdown events before emitting them.
- Local-only duplex Windows named-pipe transport with a protected ACL, first-instance ownership, scoped names, and process-level command/event contract tests.
- Station-side worker supervisor with bounded launch and response waits, startup handshake validation, strict identity and sequence checks, restart recovery, acknowledged shutdown, and forced cleanup on failure or drop.
- Programmatically built persistent GStreamer video graph with raw fallback/program selection, OpenH264 encoding, uninterrupted MPEG-TS muxing, UDP output, bounded switch acknowledgement, and machine tests that verify TS framing and per-PID continuity across switches.
- Persistent stereo AAC joins the video graph through a synchronized source selector and sample-domain rate adjuster; the UDP proof now rejects missing A/V streams, backward PTS, and excessive A/V timing divergence across source switches.
- Native media validation and atomic SHA-256-addressed ingest with stored-copy revalidation and idempotent duplicate handling.
- Dynamic real-file decode into an already-running channel graph, live-clock source alignment, one-segment output timing, and ten-run fallback/file/fallback transport stress proof.
- Durable worker commands and events for identity-verified asset load, on-air take, and fallback return; the supervised process proof recovers the full transition journal after restart.
- Heap-backed media hashing avoids overflowing the constrained Windows worker main-thread stack.
- Transactional replacement of prepared file legs while fallback stays live, including generation-scoped GStreamer elements, ordered decoder teardown, canonical video-rate repair, and repeated two-asset worker/journal proof.
- Typed schedule and commit-to-air domain with active overlap, missing/unready/short-media, nearest-gap, adjacency, and time-overflow checks.
- SQLite schedule authority and loopback JSON endpoints that rerun the gate under a write lock and atomically persist operator approval before dispatch; race failures leave no report and do not change the draft item.
- Validated channel/output configuration plus daemon-owned per-channel orchestration that preloads approved assets, takes them at their scheduled start, returns to fallback at their scheduled end, and advances dispatch state only after durable worker acknowledgments.
- Crash reconciliation for queued and acknowledged schedule work: a replacement worker reloads the content-addressed asset and retakes it only while its committed time window remains active.
- Forward migration of the dispatch-status constraint so existing approval rows survive introduction of the terminal `completed` state.
- Exact-candidate installed-machine proof of timed asset preload, on-air take, fallback return, worker shutdown, database status, and durable per-channel journal evidence.
- Managed media-ingest API that is the only public route to `ready`: it validates real A/V, atomically copies and hashes into the station library, revalidates stored bytes, and rejects caller-declared readiness or invalid sources without library pollution.
- Durable background media-ingest jobs with visible pending/running/completed/failed state, atomic job-plus-asset completion, duplicate identity rejection, readable failure details, attempt counts, and automatic retry recovery after daemon interruption.
- Media-readiness dashboard and bounded upcoming-schedule missing-media alerts that check the filesystem, plus a Commit-to-Air gate that rejects formerly ready assets whose admitted file disappeared.
- Durable local, USB, and SMB/NAS watch-folder configuration and scan health, with extension filtering, size-and-mtime settle windows, persistent restart-safe observations, deterministic deduplication, post-copy identity verification, and bounded retry backoff for transient source failures.
- Ingest-time EBU R128 integrated-loudness analysis with atomic per-asset persistence, a -24 LUFS ±2 LU gate, operator-readable normalization guidance, per-asset readiness detail, dashboard visibility, and installer enforcement of the required private-runtime analyzer.
- Channel-worker ownership of fallback graph startup and shutdown, with supervisor proof that durable readiness corresponds to real MPEG-TS output.
- Native Windows Service Control Manager hosting for `stationd`, including loopback-only service configuration, cooperative stop and operating-system shutdown, startup status, persistent data-directory creation, and a machine-proven install/start/health/stop lifecycle.
- Self-contained elevated Windows installer with a hash-pinned private GStreamer runtime, delayed-auto service recovery, activation health gate, immutable candidate receipt, failed-install rollback, uninstall, and station-data-preserving reinstall proof.
- HTTP `Expect: 100-continue` support so standard Windows clients can submit API bodies without a request-body deadlock.
- Blocking per-client sockets behind the cooperative nonblocking listener, eliminating a Windows race that aborted clients which did not send request bytes immediately after connecting.

### Fixed

- Unattended clean installation no longer rolls back a healthy, exact candidate merely because the
  host cannot launch an interactive browser. Silent setup still queries the service-owned auth
  state and provisions the same protected one-time bootstrap authority, but leaves that authority
  in its ACL-protected handoff instead of exposing it or making console launch an activation gate.
