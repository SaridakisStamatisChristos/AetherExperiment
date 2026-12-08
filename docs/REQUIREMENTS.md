# Requirement and evidence register

Candidate for A/B scoped evidence: `0e9fdd89ac403b308eaa9e44af84c7b9eab92c24`. [75 passing scoped tests](https://github.com/SaridakisStamatisChristos/AetherExperiment/actions/runs/48046853855). A3–A5 predecessor run 48046481546 passed 70 tests. Historical native browser regressions remain open at E/F.

**Gate closure: 10 VERIFIED / 20 OPEN.** OPEN means an implementation and observed evidence may exist, but at least one hard acceptance or dependency requirement remains unresolved. It does not mean absent functionality. No deviation approved. Gate state is conservative; passing the aggregate suite is not proof of all handoff criteria. Full definitions and dependencies are in [MASTER_HANDOFF_V1.md](MASTER_HANDOFF_V1.md). Test names below refer to `tests/`; exact per-target execution and hashes are in the native matrix evidence. Evidence from prior candidates is identified separately.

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
| C1 | Bounded native CPU process execution | OPEN | scheduler.py; scheduler.py; engine.py; test_parallel_parity; test_fail_and_retry; test_missing_metric_and_oversize; test_native_browser_workstation | Native spawn, seeded result parity, worker bound and exception/process-exit handling observed; deterministic independent sequential/parallel parity and all output-envelope shape rejection cases remain. |
| C2 | Timeouts, pause and cancellation | OPEN | scheduler.py; store.py; test_pause_and_cancel; test_deadline; test_native_browser_workstation | Pre-dispatch cancellation uses zero attempts; deadline and active pause flow exercised. Explicit publication race and managed child PID cleanup assertions outstanding. |
| C3 | Checkpoint, restart and retry | OPEN | store.py; scheduler.py; test_crash_recovery; test_store; test_fail_and_retry; test_backup | Real spawned crash after blob publication, stale lease refusal, recovery and retry count verified. Full crash-point matrix and uninterrupted-control semantic hash comparison remain. |
| C4 | Provenance and resource-safe result ingestion | OPEN | registry.py; store.py; scheduler.py; test_resource_and_corruption; test_missing_metric_and_oversize; test_trajectory; test_explicit_input; test_analysis_identity_and_import_boundary; test_adversarial_zip | Typed ingestion and imported-origin boundary implemented. Full worker-side traversal/oversize and required metric failure ledger cases not independently demonstrated. |
| C5 | Execution integrity and campaign control gate | OPEN | scheduler.py; store.py; workbench.py; test_fail_and_retry; test_pause_and_cancel; test_deadline; test_resource_and_corruption; benchmark.json | 1,000 sequential trials recorded; bounded small spawn trials and failure states tested. Combined four-state campaign, 1,000-trial native process stress and disk-full/DB-lock fault matrix outstanding. |
| D1 | Descriptive and design-aware uncertainty | OPEN | analysis.py; test_moments_oracle; test_numerical_stability::test_nearby_large_observations; test_missing_withholds; test_factorial; test_sobol_units | Core oracle results, edge counts and overflow, failure suppression and non-IID exclusions observed. Predecessor C5 remains open; no claim of dependency-closed gate. |
| D2 | Baseline, paired and independent contrasts | OPEN | analysis.py; test_crn; test_moments_oracle; test_stochastic_unplanned_contrast_is_exploratory; test_native_browser_workstation | Paired seeded delta, Welch formula and exploratory withholding observed. Full mismatch/duplicate/zero-baseline/incomplete-pair/Bonferroni fixture matrix outstanding. |
| D3 | Factorial and blocked effect analysis | OPEN | analysis.py; test_factorial; test_block; test_factorial_independent_matrix_oracle | Exact analytic effects and independent matrix oracle; block offsets cancel in each block. Missing-cell and categorical-label acceptance fixtures remain. |
| D4 | Local sensitivity and parameter response | OPEN | sensitivity.py; test_derivative; test_sensitivity_endpoints; test_crn | Central and one-sided derivative oracles and invalid endpoints observed; dedicated paired additive-noise derivative and step-collapse evidence outstanding. |
| D5 | Monte Carlo and research analysis gate | OPEN | analysis.py; test_sobol_units; test_missing_withholds; test_analysis_identity_and_import_boundary; test_cache_persists; test_stochastic_unplanned_contrast_is_exploratory | One-scramble interval withheld, independent scramble means and cache identity observed. Fixed-seed IID versus QMC analytic-error report and failure-set cache/export lineage completeness outstanding. |
| E1 | Editable plan and design workbench | OPEN | workbench.py; static/; test_http; test_native_browser_workstation; test_cli_sdk_digest; test_explicit_input | Actual browser grid/stochastic preview, freeze, execution. Full invalid field-specific edit, reload/CLI parity and arbitrary payload browser assertions outstanding. |
| E2 | Run dashboard and durable controls | OPEN | workbench.py; scheduler.py; store.py; test_native_browser_workstation; test_fail_and_retry; test_pause_and_cancel; test_store | Live dashboard and failure/attempt inspection, active pause/resume and SQL paging implemented. Browser process restart and publication race acceptance remain. |
| E3 | Scientific design and response visualization | OPEN | visualization.py; workbench.py; test_native_browser_workstation; test_export_bundle_replay; browser-benchmark-manifest.json; scientific-data.json; response.svg | Actual chart data and screenshots, response/distribution/convergence/effect outputs. Complete-grid masked surfaces, linked zoom/selection and paired/independent interval interaction acceptance outstanding. |
| E4 | Research comparison and evidence inspector | OPEN | analysis.py; workbench.py; store.py; test_analysis_identity_and_import_boundary; test_stochastic_unplanned_contrast_is_exploratory; test_native_browser_workstation | Self-comparison zero, provenance and analysis lineage present. Full compatible campaign pair diagnostics, analysis revision editor and replay-status inspection not complete. |
| E5 | Guided scientific laboratory gallery | OPEN | gallery/01.json–19.json; test_gallery; test_native_browser_workstation | 19 local editable examples cover all nine registered evaluators and seven designs. All SDK runs observed. Independent per-example numeric/status oracle and all-example CLI execution register outstanding. |
| F1 | Portable results and publication-quality reports | OPEN | exports.py; visualization.py; test_export_bundle_replay; scientific-data.json; response.svg; benchmark.json | Typed CSV, HTML escaping, chart and report generation observed. Complete mixed-type missing/unit roundtrip and render-input parity fixture matrix outstanding. |
| F2 | Research bundles and reproducible replay | OPEN | bundles.py; store.py; test_export_bundle_replay; test_adversarial_zip; test_explicit_input; test_backup | Four hostile ZIP cases and byte-identical seeded replay verified. Expansion-bomb fixture, failed-result replay and changed-code explicit replay policy acceptance remain. |
| F3 | Scientific and adversarial verification gate | OPEN | tests/; scripts/qualify.py; known-counterexamples.md; this register; native-first-matrix.json | Independent oracles, fault injection, resource tests and guarded offline native suite observed. Open adversarial and scientific criteria above prevent full closure. |
| F4 | Performance, README, install and licensing | OPEN | scripts/benchmark.py; benchmark.json; browser-benchmark-manifest.json; README.md; LICENSE; THIRD_PARTY_NOTICES.md | Three repetitions with actual image/hash evidence and same-result small-worker comparison. Benchmark is explicitly an ancestor SHA, parent Python allocation only. Final-source benchmark/complete redistribution review and F3 closure outstanding. |
| F5 | Exact-candidate native release qualification | OPEN | scripts/qualify.py; native-first-matrix.json; native-final-matrix.json; GitHub Actions run 48036056796 | 1/4 repaired-candidate cells observed successful at this checkpoint; remaining status is not inferred. A–F prerequisite criteria are not all closed; no release approval or tag. |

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
