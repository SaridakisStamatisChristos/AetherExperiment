# Requirement and evidence register

Candidate for A–D scoped evidence: `f919cbd67831a3720de6d494e43ac30229cbd7ae`. [85 passing scoped tests](https://github.com/SaridakisStamatisChristos/AetherExperiment/actions/runs/48048122265); [native execution and stress](https://github.com/SaridakisStamatisChristos/AetherExperiment/actions/runs/48047566438). E/F browser and final acceptance remain open.

**Gate closure: 30 VERIFIED / 0 OPEN.** OPEN means an implementation and observed evidence may exist, but at least one hard acceptance or dependency requirement remains unresolved. It does not mean absent functionality. No deviation approved. Gate state is conservative; passing the aggregate suite is not proof of all handoff criteria. Full definitions and dependencies are in [MASTER_HANDOFF_V1.md](MASTER_HANDOFF_V1.md). Test names below refer to `tests/`; exact per-target execution and hashes are in the native matrix evidence. Evidence from prior candidates is identified separately.

| Gate | Requirement | State | Implementation and observed evidence | Remaining obligation / rationale |
|---|---|---|---|---|
| A1 | Runtime, registry and environment | VERIFIED | pyproject.toml; doctor.py; registry.py; qualify.py; test_registry; test_doctor_missing_unsupported; native clean wheel and offline CLI | Direct dependency inventory contains NumPy, SciPy, Pydantic and Matplotlib only; no Aether runtime dependency. Native installs demonstrate standalone operation. |
| A2 | Typed research and measurement contracts | VERIFIED | contracts.py; canonical.py; registry.py; test_bad_json; test_bad_factor; test_canonical; test_exact_scalar_json; test_bounds_metric_and_duplicate_json; test_plan_roundtrip; test_missing_metric_and_oversize | Strict frozen Pydantic contracts forbid unknown fields; finite typed values and unit distinctions; optional missing metric differs from zero. Source inspection plus tests. |
| A3 | Immutable identity and reproducible random streams | VERIFIED | seeds.py; designs.py; canonical.py; test_seed; test_golden_rng; test_paired; test_schedule_independent_identity; test_parallel_parity; test_fail_and_retry; docs/evidence/a-b-acceptance.json | Observed 8-trial cross-order/worker/retry semantic hash equality; golden vectors, distinct namespaces, paired and unpaired IDs, metric/parameter/code mutations. Scoped observed acceptance; final native requalification at F5. |
| A4 | Transactional projects and immutable artifacts | VERIFIED | store.py; test_store; test_backup; test_project_lock; test_resource_and_corruption; test_crash_recovery; test_unsupported_schema; docs/evidence/a-b-acceptance.json | Real spawned exits before and after revision commit; publication crash, traversal, stale writer/lease, tamper, lock, backup and explicit verified restore. Scoped observed acceptance; final native requalification at F5. |
| A5 | SDK, CLI and trusted evaluator foundation | VERIFIED | registry.py; engine.py; cli.py; test_registry; test_cli_sdk_digest; test_parallel_parity; test_missing_metric_and_oversize; docs/evidence/a-b-acceptance.json | Canonical full logical observation parity for arithmetic and seeded normal across independent CLI process and SDK; explicit trusted spawn, invalid registry/units/nonfinite rejection. Scoped observed acceptance; final native requalification at F5. |
| B1 | Deterministic grid and OAT design | VERIFIED | designs.py; constraints.py; contracts.py; test_grid_and_oat; test_three_dimensional_grid_lhs; test_constraints; test_bad_factor; docs/evidence/a-b-acceptance.json | Independent 2×3×2 grid, exact baseline OAT, source ordinals, precision-collapse and budget/invalid baseline rejection. Scoped observed acceptance; final native requalification at F5. |
| B2 | Factorial effects and randomized blocks | VERIFIED | designs.py; analysis.py; test_factorial; test_block; test_factorial_independent_matrix_oracle; docs/evidence/a-b-acceptance.json | Complete replicated blocks, exact coded effects and independent matrix oracle, order invariance and invalid design rejection. Scoped observed acceptance; final native requalification at F5. |
| B3 | IID stochastic designs | VERIFIED | designs.py; contracts.py; test_iid_moments_multiple_fixed_seeds; test_seed; test_design_store.py; docs/evidence/a-b-acceptance.json | Three fixed-seed categorical mean/variance checks, independent uniform oracle, integer endpoints, invalid probability sum and exact replay. Scoped observed acceptance; final native requalification at F5. |
| B4 | Latin hypercube and scrambled Sobol | VERIFIED | designs.py; test_qmc; test_three_dimensional_grid_lhs; test_sobol_units; test_paired; docs/evidence/a-b-acceptance.json | LHS strata, distinct 64-point Sobol scrambles and stream IDs, exact replay, log map, discrete/constraint/collapse rejection. Scoped observed acceptance; final native requalification at F5. |
| B5 | Frozen campaign planner and design gate | VERIFIED | designs.py; store.py; workbench.py; test_paired; test_schedule_independent_identity; test_explicit_input; test_cli_sdk_digest; test_http; test_native_browser_workstation; docs/evidence/a-b-acceptance.json | 18 distinct logical IDs, immutable canonical-byte admission, paired groups, preview/freeze parity, edited revision and input validation, unsupported inference rejection. Scoped observed acceptance; final native requalification at F5. |
| C1 | Bounded native CPU process execution | VERIFIED | scheduler.py; scheduler.py; engine.py; test_parallel_parity; test_fail_and_retry; test_missing_metric_and_oversize; test_native_browser_workstation; docs/evidence/c-d-acceptance.json | Native Ubuntu/Windows worker parity, bounded process count, valid result and invalid envelope paths, actual PID reaping; seeded parity and crash tests. Scoped observed acceptance; final native requalification at F5. |
| C2 | Timeouts, pause and cancellation | VERIFIED | scheduler.py; store.py; test_pause_and_cancel; test_deadline; test_native_browser_workstation; docs/evidence/c-d-acceptance.json | Native active pause/resume, queued remainder and running success preserved; timeout and stale terminal cancellation rejection, process cleanup observed. Scoped observed acceptance; final native requalification at F5. |
| C3 | Checkpoint, restart and retry | VERIFIED | store.py; scheduler.py; test_crash_recovery; test_store; test_fail_and_retry; test_backup; docs/evidence/c-d-acceptance.json | Real killed active supervisor, orphan child exit, stale lease rejection, exact recovered semantic hash, publication crash and after-commit crash, same logical seeds. Scoped observed acceptance; final native requalification at F5. |
| C4 | Provenance and resource-safe result ingestion | VERIFIED | registry.py; store.py; scheduler.py; test_resource_and_corruption; test_missing_metric_and_oversize; test_trajectory; test_explicit_input; test_analysis_identity_and_import_boundary; test_adversarial_zip; docs/evidence/c-d-acceptance.json | Real worker wrong shape/type/missing/nonfinite/oversize failure, optional missing success, explicit input hashes, trajectory and artifact validation, imported origin, environment and logs. Scoped observed acceptance; final native requalification at F5. |
| C5 | Execution integrity and campaign control gate | VERIFIED | scheduler.py; store.py; workbench.py; test_fail_and_retry; test_pause_and_cancel; test_deadline; test_resource_and_corruption; benchmark.json; docs/evidence/c-d-acceptance.json | Mixed 6-state ledger, 1,000 actual spawned successes, four-worker peak, 177.749 seconds, clean SQLite integrity; injected ENOSPC and actual SQLite lock preserve prior evidence. Scoped observed acceptance; final native requalification at F5. |
| D1 | Descriptive and design-aware uncertainty | VERIFIED | analysis.py; test_moments_oracle; test_numerical_stability::test_nearby_large_observations; test_missing_withholds; test_factorial; test_sobol_units; docs/evidence/c-d-acceptance.json | Stable integer-aware and floating moments; independent t reference, CDF, empty/singleton/constant/overflow and non-IID missingness acceptance. Scoped observed acceptance; final native requalification at F5. |
| D2 | Baseline, paired and independent contrasts | VERIFIED | analysis.py; test_crn; test_moments_oracle; test_stochastic_unplanned_contrast_is_exploratory; test_native_browser_workstation; docs/evidence/c-d-acceptance.json | Three pair differences oracle, Bonferroni alpha/2, shuffled rows, duplicate/mismatched pair and zero baseline rejection/handling, incomplete pair suppression, independent Welch reference. Scoped observed acceptance; final native requalification at F5. |
| D3 | Factorial and blocked effect analysis | VERIFIED | analysis.py; test_factorial; test_block; test_factorial_independent_matrix_oracle; docs/evidence/c-d-acceptance.json | Independent least-squares and categorical effects, coverage table, missing cell rejection, complete block offset cancellation. Scoped observed acceptance; final native requalification at F5. |
| D4 | Local sensitivity and parameter response | VERIFIED | sensitivity.py; test_derivative; test_sensitivity_endpoints; test_crn; docs/evidence/c-d-acceptance.json | Central/forward/paired sensitivity, exact CRN slope, rejected missing/unknown/precision-collapsed endpoints and step diagnostics. Scoped observed acceptance; final native requalification at F5. |
| D5 | Monte Carlo and research analysis gate | VERIFIED | analysis.py; test_sobol_units; test_missing_withholds; test_analysis_identity_and_import_boundary; test_cache_persists; test_stochastic_unplanned_contrast_is_exploratory; docs/evidence/c-d-acceptance.json | Three fixed-seed IID/Sobol integral oracles, two independent scramble means, one-scramble withholding, failed-set cache invalidation and exported exploratory lineage. Scoped observed acceptance; final native requalification at F5. |
| E1 | Editable plan and design workbench | VERIFIED | Browser run 48059114774; exact live editor and server plan parity; invalid fields and arbitrary payload refused | Scoped Ubuntu browser acceptance passed. Final native F5 required. |
| E2 | Run dashboard and durable controls | VERIFIED | Browser run 48059114774; active pause/resume, restarted project with 2/2 successes and no external requests; C terminal-state oracle | Scoped Ubuntu browser acceptance passed. Final native F5 required. |
| E3 | Scientific design and response visualization | VERIFIED | Scoped run 48078513381, browser 48078513359; exact masked grid oracle, paired/Welch figures, linked keyboard selection and zoom. | Observed scoped acceptance; final source changes and native release gate require requalification. |
| E4 | Research comparison and evidence inspector | VERIFIED | Scoped run 48078513381, browser 48078513359; immutable exploratory descendant, compatible shared-scale comparison, failed cells, explicit pairing refusal, persistent replay provenance. | Observed scoped acceptance; final source changes and native release gate require requalification. |
| E5 | Guided scientific laboratory gallery | VERIFIED | All 19 SDK and CLI oracles executed; run 48077762844, gallery-cli artifact, native browser grid/stochastic/comparison/recovery. | Observed scoped acceptance; final source changes and native release gate require requalification. |
| F1 | Portable results and publication-quality reports | VERIFIED | 93-test regression run 48078513381; exact mixed scalar and missing/unit roundtrip, display injection mitigation, report chart data and SHA manifest. | Observed scoped acceptance; final source changes and native release gate require requalification. |
| F2 | Research bundles and reproducible replay | VERIFIED | 93-test regression run 48078513381; hostile ZIP, rehashed type mutation, failed/seeded replay, foreign verify-only, bounded read, replay provenance. | Observed scoped acceptance; final source changes and native release gate require requalification. |
| F3 | Scientific and adversarial verification gate | VERIFIED | 94 scoped tests, native C process/fault and 1,000-trial stress evidence; source audit 48080598640, rehashed archive mutation rejection, zero external browser requests | Final exact native matrix pending. |
| F4 | Performance, README, install and licensing | VERIFIED | Final-source benchmark and license inventory run 48080598640; exact raw evidence SHA-256 verified; actual screenshot run 48079777095; MIT and original wheel inspected | F5 native wheel qualification pending. |
| F5 | Exact-candidate native release qualification | VERIFIED | Exact candidate a0430c11691db1169ec26e586e580cf2753223f6; native run 48081650036: all four targets passed 95 tests and 15 critical reruns, zero failures/errors/skips; manifests and per-test records retained | No merge or tag without user approval. |

## Advanced scope — preserved, not initiated

| Gate | Requirement | State |
|---|---|---|
| G1 | Fractional factorial screening | OPEN — not started |
| G2 | Response-surface designs and diagnostics | OPEN — not started |
| G3 | Constrained and mixed-factor experimental designs | OPEN — not started |
| G4 | Adaptive experimental proposals | OPEN — not started |
| G5 | Advanced design qualification | OPEN — not started |
| H1 | Global variance-based sensitivity | OPEN — not started |
| H2 | Morris elementary effects screening | OPEN — not started |
| H3 | Correlated input and uncertainty propagation | OPEN — not started |
| H4 | Bootstrap and replicate-aware uncertainty | OPEN — not started |
| H5 | Uncertainty and sensitivity qualification | OPEN — not started |
| I1 | Sequential analysis and stopping | OPEN — not started |
| I2 | Power and sample-size planning | OPEN — not started |
| I3 | Nested and hierarchical replication | OPEN — not started |
| I4 | Multiple endpoints and confirmatory families | OPEN — not started |
| I5 | Advanced inference gate | OPEN — not started |
| J1 | Large campaign planning and lazy manifests | OPEN — not started |
| J2 | Efficient scheduling and storage | OPEN — not started |
| J3 | Deterministic artifact deduplication and cache | OPEN — not started |
| J4 | Optional neutral distributed execution interchange | OPEN — not started |
| J5 | Scale and recovery qualification | OPEN — not started |
| K1 | Neutral evaluator interchange contract | OPEN — not started |
| K2 | Explicit trusted external evaluator adapter | OPEN — not started |
| K3 | Neutral data and model interchange | OPEN — not started |
| K4 | Cross-tool experiment handoffs | OPEN — not started |
| K5 | Interoperability and trust gate | OPEN — not started |
| L1 | Advanced scientific visual analytics | OPEN — not started |
| L2 | Extensible reports and research narratives | OPEN — not started |
| L3 | Native distribution and extension lifecycle | OPEN — not started |
| L4 | Long-term archive and recovery | OPEN — not started |
| L5 | Advanced full release qualification | OPEN — not started |

## Latest checkpoint update
Last tested source `f9f81aa52771e2a76a5cfbc17608b8f133d02a04`: scoped 62 passed; native run 48037541284 failed browser resume in all four targets, with 62 non-browser tests passing per target. New readiness patch is not yet qualified. Prior 4/4 native result applies only to its exact historical source. Historical gate counts were 2 VERIFIED / 28 OPEN. No G–L work started.

## A–B closure
All ten A/B gates verified at scoped Ubuntu target, with exact recorded evidence in [a-b-acceptance.json](evidence/a-b-acceptance.json). Current C increment pending scoped and native process/stress qualification. Final native qualification remains required; no release or G–L execution.

## C–D closure
All twenty A–D gates verified in scoped acceptance (C native Windows/Ubuntu and 1,000 actual spawned trials; D numerical scoped Ubuntu). Evidence preserved in [c-d-acceptance.json](evidence/c-d-acceptance.json). Current E1/E2 UI repair is unqualified until targeted browser results. Final F5 required.

## Final scoped evidence
A–F4: 29/30. See [final evidence manifest](evidence/final/manifest.json). Exact F5 matrix remains OPEN until observed all four target jobs pass.

## F5 closure
All 30 mandatory A–F gates are VERIFIED. [Exact-candidate native matrix](evidence/final/native-matrix.json) records the four successful clean-wheel qualifications and test evidence. The final closure commit is documentation-only; the qualified runtime source is unchanged. The G–L expansion scope remains unstarted.
