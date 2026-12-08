# AetherExperiment v0.1.0rc1

First qualified release candidate — all 30 mandatory A–F implementation gates.

- Local-first, offline, CPU-only experimental design, process execution and research analysis.
- Grid, OAT, factorial, blocked, IID, Latin hypercube and scrambled Sobol designs.
- Immutable plans, seeded trials, transactional SQLite storage, pause/resume, recovery and retry.
- Interactive local browser workstation, CLI and Python SDK; 19 guided experiments.
- Failure-aware scientific graphics, exploratory revisions, exact typed CSV, portable research reports and verified bundles.
- MIT license; dependency inventory and actual benchmark/browser evidence preserved.

## Qualification

The exact native runtime candidate `a0430c11691db1169ec26e586e580cf2753223f6` passed 95 primary tests and 15 critical oracle reruns on each of Ubuntu 24.04 and Windows Server 2022, Python 3.11 and 3.12. All 440 executions passed; no failures, errors or skips. Final closure `13c8db2` passed scoped regression. Regular merge `1fd66f2e8af528ccca75a21aec516433743f0a3d` preserves all 41 development commits. The release commit changes only package version/license metadata, documentation and release automation. Scoped main qualification is required before publication.

[Native CI](https://github.com/SaridakisStamatisChristos/AetherExperiment/actions/runs/48081650036) · [Evidence](https://github.com/SaridakisStamatisChristos/AetherExperiment/tree/main/docs/evidence/final)

Install with Python 3.11/3.12 using the attached wheel and its declared dependencies. Runtime requires no network after dependency acquisition. Application-level network guards are not OS sandboxing. Browser downloads are limited to 64 MiB. G–L advanced scope is not part of this release candidate.
