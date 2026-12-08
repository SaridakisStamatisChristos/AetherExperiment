# Preserved counterexamples
- Early implementation included execution-order randomization in scientific identity. Repaired by separate design and order digests; regression test verifies equal trial IDs and streams.
- Browser JSON stringify originally coerced integral float literals into integer literals. Repaired by preserving typed raw plan JSON and validating forms server-side.
- Blocking pipe reads could delay deadline enforcement on partial envelopes. Replaced with atomic bounded worker envelopes and deadline checks.
- Earlier statistical scaling could lose variance for adjacent large observations. Replaced with standard-library exact-ratio moment calculations; regression fixture uses 1e16, 1e16+2, 1e16+4.
- Browser evidence runs 48033018882 and 48033214840 failed before browser execution because ubuntu-latest resolved to unsupported Ubuntu 26.04 for pinned Playwright. Ubuntu 24.04 pinned in 03bcaa4e4372e39eeb5e03478a81b6a869b4b157.
- An initial benchmark script referenced incorrect bundle return keys; corrected before benchmark qualification. No result or performance claim derived from this version.

- Candidate e986b1b31dee8ebf9587532d42dfec345fe9e43f, run 48036056796: three native browser pause/resume tests timed out after resume; 62 non-browser tests passed in each failed cell. Windows 3.12 passed all 63. Preserve failed run, do not treat first green matrix as current source evidence. Added explicit HTTP acknowledgement and serialized per-control browser actions before rerun; root cause remains to be demonstrated by observed results.

- Candidate 0aec168e29fcb9623b1899c452f79affec44c6db, run 48037160910: scoped 62 passed; Ubuntu/Python 3.12 browser received HTTP 400 `another campaign is running` on resume. This proves rejected scheduling, not loss of trial identity. Prior predicate treated any response without an active value as idle. New `/api/execution` reads the guarded scheduler state without opening SQLite; browser start checks it and qualification waits for an OK response with explicit null. No claim until new native results.

- Native matrices 48036056796 (1/4), 48037160910 (0/4), 48037541284 (0/4): browser resume failure; 62 non-browser tests passed per target. Latest correction uses explicitly awaited polling and bounded client readiness wait, not yet qualified. No acceptance criterion waived.

## E1 browser assertion (run 48049027158)
The HTTP form response succeeded, but Playwright `to_contain_text` targeted a textarea whose live value is assigned by JavaScript. Corrected to compare exact response `plan_json` with `to_have_value`, independently inspect the question field, and prove reload overwrites deliberately altered editor content. This preserves the acceptance requirement rather than weakening it. Requalification pending.

## Restart network-audit race (48079394762)
A stale request from the old document to its original localhost port raced server replacement. The recovery ledger itself remained correct (2/2 successes). Close the old browser document before terminating the server; route the fresh document against the new origin. No external origin exception added. Stop polling on pagehide in production UI.
