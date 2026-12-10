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
