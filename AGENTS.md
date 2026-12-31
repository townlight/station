# Townlight Station engineering boundaries

- Maintain the lightweight Python meeting recorder in beta-1/ and its TypeScript
  operator UI. Rust broadcast code is private in scottconverse/civiccast-lab.
- Read docs/RUST-SEPARATION.md. Do not restore Rust station code, impose Rust
  acceptance on the recorder or expand it into a full PEG product.
- Preserve pinned CivicCast bytes and media lock, staff authorization, private
  recordings, canonical meeting/agenda references and Records integrity.
- Preserve historical receipts, tags and released installer identities.
- Use meaningful affected checks and actual repository requirements. Reuse
  unchanged evidence; bookkeeping does not require a new signed installer.
- Work headlessly; preserve unrelated work, data, credentials and processes.
- Recorder source commands run from beta-1/. Rust launcher rules apply in Lab.

## CHECK TESTS TWICE RULE (Scott, Dec 10 2026) - every project, every agent, every time

Check every test twice before you run it, dispatch it, or build on it. Every time. No exceptions.
- Check 1: re-read the test against the code it tests. At each step: what process is running, what state exists, what happened just before (stops, restarts, in-memory vs saved state, timing, machine load).
- Check 2: confirm it another way before spending CI time, a long run, or money: a local run, a fixture test, or a written step-by-step trace.
- Only then run it. In your report, say what each check covered.
- Why: bad tests cost Scott time, usage, effort and money (Dec 10 2026: two rounds of hour-long CI exit runs failed only because of test mistakes a careful trace would have caught).
- Put this rule in every brief, handoff and prompt that you give to another agent.

## Agent-Ready wiring

- `beta-1/townlight_station/agent_ready.py` mounts the ForkCommons Agent-Ready Standard v1.0 surface (`mount_station_agent_ready(app)` is called at the end of `create_app` in `beta-1/townlight_station/api.py`).
- Public read-only routes are `/health` and `/v1/public/playback/{identity}` (+ `/captions`, `/program`). The operator console (`/`, `/operator.js`, `/operator.css`), `/operator/*`, every `/v1/*` staff route, `/api/v1/agent/*` policy/token/audit controls, and `/openapi.json`/`/docs`/`/redoc` are human-only gates blocked for agent Bearer tokens.
- Operator controls require `X-Townlight-Station-Staff-Key` (`TOWNLIGHT_STATION_STAFF_API_KEY`) with `X-Townlight-Station-Role: staff`. Keep the Agent Access sidecar (`townlight-station.json`) and `install-manifest.json` Level 1 (tagged MSI) / Level 3 (unreleased main) truth in sync; see `docs/AGENT-API.md`.
