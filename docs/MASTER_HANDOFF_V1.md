# AetherExperiment — Master Implementation Handoff v1.0

**Wave IV / 03 of 06 · Engineering & Research Infrastructure · 2026-12-07**  
**Target (proposed):** https://github.com/SaridakisStamatisChristos/AetherExperiment  
**Predecessor:** AetherData. **Successor:** AetherNotebook.  
**Authority:** Developer specification only. Inspect actual repository state before editing. No implementation, repository creation, tests, benchmarks or qualification are asserted by this document.  
**Release:** A–F, 30 mandatory subcampaigns. **Advanced:** G–L, 30 subcampaigns. All 60 initially OPEN.

## 1. Product decision and boundaries

Build an independent local-first computational research workstation for designing experiments, materializing bounded trial plans, executing trusted scientific evaluators, comparing replicated observations and preserving evidence. The unit of work is a trial with immutable parameters, input artifacts, evaluator identity, seed and measurement contract. A campaign is a frozen design plus its trial ledger, attempt history and analysis. A project may contain multiple campaigns. A scientist should be able to inspect, rerun and explain every recorded measurement without needing a cloud service or another Aether repository.

AetherExperiment owns computational experimental design, randomized allocation of trial order, parameter sampling, trial dispatch, reproducibility, failure-aware summaries and sensitivity studies. AetherStatistics owns broad inferential modeling; AetherOptimization owns general optimization algorithms; AetherData owns data cleansing and typed dataset pipelines; AetherGrid owns LAN distribution; AetherWorkflow owns cross-tool DAG orchestration; AetherNotebook owns arbitrary user-authored code and interactive notebooks. AetherLab will eventually integrate the tools via versioned neutral artifacts. AetherExperiment must not clone or depend on any of them, including their services, APIs, repos or internal schemas. Neutral export contracts and an explicit trusted SDK evaluator boundary enable future integration. Do not claim real-world causal validity, clinical trial readiness, independent biological replication, or laboratory instrument safety from computational fixtures.

### 1.1 User journey

1. Select an installed trusted evaluator or a built-in scientific benchmark; examine its parameter and output contract. Create a research question, baseline, declared metric direction, units, admissible factors, failure policy, budgets and analysis plan.
2. Select a grid, one-at-a-time, two-level factorial, randomized block, IID Monte Carlo, Latin hypercube or scrambled Sobol design. Preview actual trials, order, count, factor strata, replication and exclusion diagnostics before freezing.
3. Freeze a plan with versioned identities and deterministic seeds. Execute sequentially or through bounded local CPU worker processes. Inspect queued, running, completed, failed, cancelled and interrupted trials without losing failures.
4. Review raw outputs, comparable paired or independent contrasts, uncertainty appropriate to sampling design, descriptive distributions, response plots and sensitivity results. Compare only compatible metrics and experimental units. Never silently remove failed outcomes or conflate trial replicates with independent physical observations.
5. Pause at safe boundaries, cancel, restart, retry and recover; preserve attempt lineage. Save immutable revisions and export a neutral research bundle containing plan, inputs, outputs, manifests, diagnostics and reports. Replay explicitly against an installed compatible evaluator and report exact, tolerance-based or divergent results.

### 1.2 Mandatory release envelope

- Python 3.11/3.12 x86-64 on native Windows and Ubuntu, CPU only, offline following dependency acquisition. SDK, CLI and bundled local browser workbench share one scientific engine. Use actual algorithms and real persistent jobs; no mock UI panels claiming capabilities.
- Strict typed finite scalar factors (float64, integer, Boolean, category); immutable parameter vectors, explicit domains, scalar metric values and bounded numeric trajectory/table outputs. Units and metric semantics are part of identity. Typed constraints are bounded AST predicates; no eval, shell snippets or arbitrary expressions. Nonfinite observations produce structured failure or an explicitly missing metric, never a successful finite value.
- Core evaluator registry: audited built-in deterministic and stochastic computational models; trusted Python SDK registration in explicitly executed local developer code, with stable version, parameter schema and output schema. Browser/JSON/bundle imports may select only already-admitted evaluator IDs. No arbitrary imports, uploaded Python, shell commands, notebook execution, remote endpoints, or dynamic plugin loading from a project. No claim that trusted Python code is sandboxed. Core native browser must run built-ins without developer setup. Advanced external integration is opt-in.
- Local bounded process scheduling with spawn-compatible workers, independent RNG streams, exact trial identities, transactional state, safe cancellation, retry and restart recovery. At-least-once attempt recovery for pure computational evaluators; at-most-one accepted terminal result per logical trial. No exactly-once side-effect claim. No network scheduler, mandatory container runtime or GPU.
- Descriptive summaries, IID mean confidence intervals and explicitly paired contrasts with assumptions, factorial effects, OAT local sensitivity and design-aware Monte Carlo uncertainty. Do not provide p-values or IID intervals for deterministic grids or a single QMC design as though independent observations. Advanced inference and global sensitivity are G–L scope.
- Initial safety limits (configurable downward and locally upward after explicit preflight): 16 factors, 10,000 logical trials per campaign, 100 replicates per design point, 16 workers capped at available logical CPU count, 10 MB per result, 1 GiB per project artifact quota, 120 s per trial default timeout, 10 min default campaign budget; permit explicit larger campaign budget, no hidden unlimited modes. Bounds apply before materialization and during result acceptance. Document actual measured limitations; Python-level limits alone are not hard OS memory caps.

## 2. Technology and licensing decisions

Use source-layout Python, Pydantic for strict contracts, NumPy with explicit bit generator/SeedSequence, SciPy for distributions/QMC/t intervals, standard-library SQLite for durable state, multiprocessing spawn or a similarly qualified explicit process supervisor, Matplotlib for static scientific graphics, and bundled JS/CSS/SVG/Canvas with a loopback-only browser service. Use stdlib CSV/JSON for neutral core exchange; optional Arrow/Parquet adapter can be considered in advanced campaigns. No mandatory Jupyter, Docker, Redis, Celery, server database, cloud SDK or cluster. Keep dependency count proportional to functionality. Choose pinned compatible versions in A1, qualify actual resolved wheel sets on all four native combinations. Preserve runtime and test dependency separation. Python subprocess IPC must be controlled, bounded and trusted; never unpickle imported project data. No shell=True or import string derived from a project.

Source MIT is recommended, subject to ownership/rights review. Keep license and notices, publish dependency inventories and distinguish installing upstream wheels from redistributing bundled native libraries. Use original synthetic fixtures and declared example-data licenses. No user dataset exfiltration, remote fonts/CDNs, telemetry, account or startup downloads. Native installation means a working wheel/venv/CLI and browser, not a standalone desktop installer in A–F.

References for implementation choices (reviewed as documentation, not qualification evidence):
- SciPy QMC: https://docs.scipy.org/doc/scipy/reference/stats.qmc.html
- Sobol balance and `random_base2`: https://docs.scipy.org/doc/scipy/reference/generated/scipy.stats.qmc.Sobol.html
- Latin hypercube: https://docs.scipy.org/doc/scipy/reference/generated/scipy.stats.qmc.LatinHypercube.html
- NumPy independent RNG streams: https://numpy.org/doc/stable/reference/random/parallel.html
- Python 3.11 SQLite: https://docs.python.org/3.11/library/sqlite3.html
- Python 3.12 SQLite: https://docs.python.org/3.12/library/sqlite3.html

## 3. Architecture

```mermaid
flowchart LR
    R[Research question + analysis plan] --> P[Typed immutable experiment plan]
    E[Trusted evaluator registry] --> P
    P --> D[Design generator / budget preflight]
    D --> F[Frozen trials + seed manifest]
    F --> S[Local bounded scheduler]
    S --> W[CPU worker processes]
    W --> V[Validate measurements and artifacts]
    V --> L[Transactional attempt ledger]
    L --> A[Design-aware analysis]
    L --> C[Recovery / retry / checkpoint]
    C --> S
    A --> X[Plots / reports / research bundle]
    L --> X
    X --> Q[Verify / replay]
    U[SDK / CLI / browser] --> P
    U --> S
    U --> A
```

Recommended modules: `contracts`, `canonical`, `registry`, `evaluators`, `designs`, `constraints`, `seeds`, `plans`, `store`, `scheduler`, `worker`, `recovery`, `analysis`, `sensitivity`, `comparison`, `visualization`, `exports`, `bundles`, `cli`, `workbench`. Dependency direction from interfaces to services to core models; no UI-specific analysis or duplicated execution paths. Use a single repository root lock for mutating scheduling sessions and SQLite transactions for state ownership. Keep scientific engine callable directly without a server or SQLite. Scheduler worker processes do not mutate the ledger. A single validated result committer accepts worker messages; storage is the authority after restart, not an in-memory queue. Module names may change if justified; semantics may not.

### 3.1 Typed objects

`FactorSpec`: immutable unique stable identifier, display name, scalar type, domain (finite ordered bounds or distinct typed levels), scale (linear/log where positive), declared physical unit or dimensionless/unknown marker, role (treatment, nuisance/block, fixed), distribution where admitted, explicit categorical ordering only if relevant. Integers and bool distinct. Preserve declared level order. `MetricSpec`: metric ID, unit, quantity definition, direction (`min`, `max`, `none`), aggregation meaning, output type, valid range and tolerances. No implicit unit conversion; use exact matching canonical declarations in core. Unknown is not dimensionless.

`EvaluatorSpec`: stable ID/version, implementation digest or explicitly declared package+code identity, supported domain, stochastic flag, deterministic replay contract, typed inputs and metrics, cancellation support, resource estimator, code origin and license. Built-in IDs may not be overridden by project data. `ResearchPlan`: question, hypothesis if relevant, primary outcome, secondary outcomes, baseline, experimental unit, analysis family, sampling design, contrast type, exclusions, alpha, minimum sample/replicate rule, multiple-comparison policy, tolerance, budget and root entropy. Freeze before execution; exploratory changes produce descendants and are labeled post hoc. Not a cryptographic proof of preregistration timestamp.

`DesignSpec`: method ID/version, ordered factors, fixed settings, admitted constraints, size or grid levels, replication, block layout, randomization and paired-group policy, distribution transform, sampler configuration, seed scheme. `TrialSpec`: campaign ID, stable design point ID, replicate index, ordered canonical parameters, evaluator identity, immutable input references, RNG root/stream identity, block/pair identity and execution ordinal. `CampaignManifest`: schema version, plan digest, design digest, frozen trial manifest digest, expected counts and unit definitions. `TrialAttempt`: trial ID, attempt ordinal, unique lease token, status, timestamps, worker identity, diagnostics, optional output hashes, exit classification, bounded captured logs. `Observation`: successful validated measurement plus artifact refs, analysis eligibility, input/evaluator digests and metrics. `AnalysisResult`: selected plan/hash, trial set digest, estimand, design assumptions, included/excluded counts, failed cells, estimates, intervals or reason undefined, algorithm/version, warnings, plotted series, dependency inventory. `BundleManifest`: version, paths, byte counts, SHA-256, logical identities and exact replay policy. Reject unknown schema versions and unknown fields. No silent lossy migration.

### 3.2 Identity, ordering, seed policy

Use versioned canonical UTF-8 JSON with sorted object keys, explicitly ordered arrays, strict type tags when ambiguous, finite floats and documented negative-zero policy. Reject duplicate keys, NaN, infinity, bool-as-number and out-of-domain values. Store input artifact raw SHA-256 separately from logical plan digest. Use domain-separated SHA-256 with length-framed components. For example `trial_id = H('aetherexperiment/trial/v1', campaign_digest, point_ordinal, replicate_ordinal)`; campaign digest excludes timestamps, paths, worker count and mutable scheduling state, includes evaluator/version, factor order, root entropy and declared statistical policy. Keep distinct design points even if numerically equal by explicit repeated-point design; never collapse planned replicates. Include frozen row order in design hash; scheduling randomization is recorded as a permutation and must not affect IDs or results. Store raw float64 sampler coordinates and transformed parameters, not merely seed, because dependency version changes may affect generation. Reject overflow, precision-collapsed grids, unintended duplicate levels and invalid constraints before dispatch.

Use a documented derivation: hash stable canonical stream namespace + root seed + stable identity, split digest into eight unsigned 32-bit words with fixed byte order, pass to NumPy SeedSequence and an explicitly chosen bit generator (e.g. PCG64). Use separate namespaces for design sampling, run order, evaluator replication, bootstrap and advanced optimizer proposals. Do not derive seeds from PID, worker ordinal, wall clock, Python hash() or completion order. Unpaired trial streams include trial identity; explicitly paired common-random-number experiments derive a shared stream from block/replicate/pair-group identity and document required aligned random consumption. Never treat paired streams as independent samples. Retry preserves logical seed and parameters; attempt token changes. Log actual stream fingerprint and guard accidental collisions within a campaign; no mathematical guarantee of statistical independence. Reordering or changing worker count must not change trial identity or seed; numerical libraries may still differ across platforms. Replay distinguishes byte-identical artifacts, semantic equality under declared tolerance and divergence. Tolerance cannot hide unit, shape, status or missingness changes.

### 3.3 Design and analysis mathematics

For ordered levels L_i, full factorial has N=product_i |L_i| design points; total T=N*R for R replicates. Check exact integer product against budget before allocating. Last factor varies fastest; declared order canonical. One-at-a-time includes baseline once and each alternative level with other factors held at baseline; count 1+sum_i(|L_i|-1). Two-level factorial uses x_i in {-1,+1}, physically declared low/high values. For complete balanced cell means y(x), effect of subset S is `2 * 2^(-k) * sum_x y(x) product_{i in S} x_i`; intercept is mean, regression coefficient half effect. Compute main and two-factor effects initially. Incomplete factorial report missing cells and suppress complete-design effects rather than naive averaging. Balanced blocks: equal treatment coverage in each block, randomized order independently of evaluator seed. Blocked contrast is mean of within-block differences. Reject repeated measurement nesting unsupported by IID model.

IID Monte Carlo: sample admitted independent marginals (uniform continuous, bounded discrete uniform, categorical probabilities, normal with unbounded domain explicitly allowed only if evaluator supports it; prefer explicit bounded domain for core, reject unbounded normal unless declared supported). Never silently clip tails, round continuous designs to integers or reject sampled points and retain a false design label. Core continuous LHS/QMC supports bounded linear/log continuous factors only; constraints incompatible with their balance require refusal, not filtering. Optional filtered grid/OAT design reports all excluded candidates separately. LHS: each dimension contains exactly one point in every half-open stratum [j/N,(j+1)/N); inspect original unit coordinates; sample values map monotonically to domain. Scrambled Sobol: N=2^m, use random_base2, no thinning/skipping/rejection, independent scramble per randomized replicate. A single scramble is not an IID sample. For independent scrambles use replicate means as analysis units, not individual low-discrepancy points. Deterministic designs provide coverage and response contrasts, not sample-based uncertainty. Record sample type, transforms, endpoint policy, seed, sampler version and discrepancy only when meaningful. Stable computation of mean, variance and norms; overflow returns numerical_failure.

For eligible IID scalar observations with n>=2, mean m=sum(y)/n, sample variance s²=sum((y-m)²)/(n-1), standard error s/sqrt(n), two-sided Student t interval m +/- t_{1-alpha/2,n-1}*SE under declared independent sampling and normality or approximation assumptions. n=0: undefined; n=1: mean only; variance zero: report degenerate empirical interval with caution (not proof of no uncertainty). Report quantile definition (linear interpolation h=(n-1)p) and counts. Use pairwise contrasts d_i=y_{t,i}-y_{b,i}, require identical pair keys, metric definitions, complete pair policy, and declared common-random-number or matched design. Paired t interval uses d_i and its sample variance. For independent samples core supports Welch interval for difference of means: SE=sqrt(s_t²/n_t+s_b²/n_b), df=(v_t+v_b)²/(v_t²/(n_t-1)+v_b²/(n_b-1)), v=s²/n; document degenerate case. No auto-causal conclusion. Relative change `(t-b)/b` undefined at b=0; direction and unit semantics explicit. For failed trials report planned, eligible, successful, failed, incomplete and excluded counts; complete-case estimand conditional on success and possible selection bias. Default no confirmatory interval if planned outcomes missing; explicit exploratory complete-case policy allowed with warning. Never impute zero. No automatic significance hunting. Core can support one declared contrast or Bonferroni intervals for a fixed declared family (alpha/m); exploratory intervals marked unadjusted if not predeclared. Optional sequential stopping not core.

Finite differences: central derivative `[f(x+h)-f(x-h)]/(2h)` only when both points admitted, h representable and positive; one-sided forward/backward formula explicitly labeled at boundaries; record units y/x, perturbation, cancellation and step-size diagnostic (compare h and h/2). No derivative of categorical factors; use named level contrast. Core sensitivity is local OAT and factorial effects, not global variance-based importance. Stochastic derivative requires paired streams with matched seeds and replicate uncertainty; otherwise report only exploratory response difference. A derivative is not a guarantee of monotonicity or global causality.

### 3.4 Execution and durability contract

States per attempt: queued -> running -> succeeded | failed | timed_out | cancelled | interrupted. Trial state derived from accepted success or newest attempt and campaign policy; pending trials not implicitly failed. Scheduler may stop admitting new attempts (`pause`) and let current work finish; `cancel` prevents new attempts and requests cooperative cancellation, then bounded hard termination of managed built-in worker after grace period. A timeout uses monotonic elapsed time, not UTC timestamps. A process per active attempt or a qualified pool supervisor must support timeout cleanup without blocking indefinitely in `shutdown(wait=True)`. Windows spawn entry point guarded and picklable only for trusted local code. Cap CPU numerical threads (record effective BLAS limits if available); avoid multiplying thread pool counts by worker count. Do not promise hard memory containment for arbitrary Python or native code. No worker-created subprocesses in built-ins. Capture bounded stdout/stderr with truncation diagnostics; no secrets or entire private dataset in logs. Failure envelope includes reason, retryability, observed exit code and incomplete artifacts; never synthesize success from exit code alone.

Store plan revisions, campaigns, trials, attempts, accepted observations and artifact references in SQLite using explicit transactions and foreign keys, unique trial/attempt/acceptance constraints, parameterized SQL, schema migrations and deterministic query ordering. Use local disk, not a shared network DB. For result blobs: write to staging path, fsync where feasible, verify content hash, atomic replace into content-addressed store, then transactionally publish reference and terminal success with matching lease token. Never publish pointer to unwritten result. Crash between file and DB creates harmless orphan; startup validates references, quarantines corruption, lists orphans; GC explicit and never deletes referenced blobs. A stale completion is rejected if lease token changed or attempt no longer running. Startup takes exclusive local project lock; old running attempts marked interrupted only after lock ownership is established, no unbounded automatic retries. Preserve complete successes. Resume same frozen campaign queues only eligible pending/interrupted trials per explicit policy; failed attempts retry only on authorized policy. Retry same logical identity and seed, record ordinal; no attempt-count inflation in statistical sample. Completion and cancellation race resolved transactionally: first valid terminal transition wins, late messages retained as diagnostics, no overwrite. A campaign can be terminal with failures; `all_succeeded` separate from `completed`. Disk-full/DB-lock failures surfaced without silently dropping evidence. Use SQLite backup API or safe quiescent snapshot, not copying a live database file without WAL handling.

### 3.5 Security and resource boundaries

Loopback binding default and mandatory core browser mode; random per-session token, strict Host/Origin checks on mutating endpoints, CSRF defenses, no permissive CORS, restrictive CSP, escaped labels/text, no CDN. No automatic executable discovery on bundle import. Accept local data through bounded upload/copy with explicit user selection. Reject absolute paths, `..`, symlinks, archive duplicate names, case-fold collisions on Windows, ZIP bombs, unknown entries, traversal and malformed manifests; stream bounded extraction, verify before atomic publish. No pickle, eval, arbitrary SQL or shell. Treat imported result claims as untrusted until checks pass; hash integrity is not authenticity. A local trusted SDK extension is trusted code, not sandboxed. No networking by built-ins after dependency installation. Resource limits include campaign cardinality, total attempts, bytes, log output, queue occupancy, active processes, wall time and pagination. Avoid unchecked expansion of product or artifact list. Document what is enforced, best effort and unsupported. A plan must not become executable simply because archive integrity verifies.

## 4. Developer interfaces and project layout

Suggested layout: `src/aetherexperiment/`, `tests/unit/`, `tests/property/`, `tests/integration/`, `tests/browser/`, `examples/`, `docs/`, `scripts/`, `.github/workflows/`, `pyproject.toml`, `constraints.txt`, `LICENSE`, `THIRD_PARTY_NOTICES.md`, `AGENTS.md`, `CLAUDE.md`, `CHECKPOINT.md`.

SDK: `list_evaluators()`, `validate_plan(plan)`, `materialize(plan)`, `open_project(path)`, `submit(project, frozen_plan)`, `run_local(project, campaign_id, workers=...)`, `pause`, `cancel`, `resume`, `retry`, `get_trials`, `analyze`, `compare`, `verify_bundle`, `replay_bundle`. Return typed results, not unstructured exceptions for expected domain failures. SDK and CLI share commands with local service. Suggested CLI:

```text
aetherexperiment doctor
aetherexperiment evaluators
aetherexperiment validate examples/factorial.json
aetherexperiment plan examples/factorial.json --out frozen.json
aetherexperiment init ./lab
aetherexperiment run ./lab frozen.json --workers 2
aetherexperiment status ./lab <campaign-id> --json
aetherexperiment cancel ./lab <campaign-id>
aetherexperiment resume ./lab <campaign-id>
aetherexperiment analyze ./lab <campaign-id> --out analysis.json
aetherexperiment export ./lab <campaign-id> ./report
aetherexperiment bundle ./lab <campaign-id> evidence.zip
aetherexperiment verify evidence.zip
aetherexperiment replay evidence.zip ./fresh-lab
aetherexperiment serve ./lab --port 8765
```

If CLI control of an active scheduler uses a local command table, use SQLite transaction and bounded polling, not an unauthorized second scheduler. CLI exit codes document invalid input, unsupported capability, incomplete campaign and verification divergence separately. Machine-readable stdout; diagnostics stderr. Browser workbench supplies model catalog, plan editor, preview table, design scatter/strata, progress and attempts, failure filters, retry/resume controls, comparison and plots, artifact inspector and export. Use accessible labels, keyboard navigation, paginated results, warnings and textual data equivalents. Plot missing runs as gaps and failure symbols, not interpolated successes. Every chart references numeric data and unit metadata. Report time measured versus model output separate.

## 5. Campaigns A–F — mandatory release

Every package below requires implementation, tests, documentation and evidence at an exact tested revision. Acceptance criteria are minimum, not permission to omit other cross-cutting contracts. Do not substitute screenshots, mock interfaces or tests for absent functionality. Status starts OPEN for every package.

### Campaign A — Scientific foundation

#### A1 — Runtime, registry and environment

**Dependencies:** —.  
**Implementation:** Build src-layout package, pinned direct constraints, capability discovery, doctor, trusted evaluator contract and installable wheel. Establish strict environment metadata including Python, platform, package versions, bit generator, code identity and thread settings. Use a simple arithmetic evaluator for initial installation diagnostics.

**Minimum acceptance:** Clean imports from installed wheel, not source checkout; doctor detects missing dependency and unsupported interpreter; duplicate evaluator IDs and unresolved versions refused; no other Aether package required. Exercise installed CLI and registry offline.

**Evidence:** Wheel metadata, resolved version inventory, doctor output, dependency-boundary scan. State: OPEN.

#### A2 — Typed research and measurement contracts

**Dependencies:** A1.  
**Implementation:** Implement strict ResearchPlan, FactorSpec, MetricSpec, DesignSpec and trial/result envelopes. Explicit finite bounds, level order, scalar types, units, metric direction, hypotheses, analysis assumptions and budget. Provide JSON schemas with actionable field locations; distinguish absent observation from zero.

**Minimum acceptance:** Roundtrip bool, integer, category and finite floats without type coercion; reject duplicate JSON keys, unknown fields, NaN, infinity, reversed bounds, duplicate levels and incompatible metric definitions. Boundary fixtures include signed zero policy and unknown versus dimensionless unit.

**Evidence:** Canonical schema fixtures, error-code matrix, digest vectors. State: OPEN.

#### A3 — Immutable identity and reproducible random streams

**Dependencies:** A2.  
**Implementation:** Implement domain-separated canonical hashes, stable point/trial IDs and separate design/order/evaluation/analysis RNG namespaces. Persist entropy, sampler configuration and materialized parameter values. Paired CRN streams require explicit pairing declaration.

**Minimum acceptance:** Shuffled order, worker-count variation and retry preserve trial IDs and RNG outputs in pinned environment; distinct unpaired replicates have distinct derived stream identities; matching pair shares stream; modified parameter, metric or evaluator identity changes digest. Test known canonical encodings and seeded golden vectors.

**Evidence:** Seed manifest, identity fixtures, cross-order result hashes. State: OPEN.

#### A4 — Transactional projects and immutable artifacts

**Dependencies:** A2,A3.  
**Implementation:** Implement versioned SQLite schema, foreign keys, transactional revisions, optimistic revision conflict, staging/hash/atomic blob publication and project lock. Add schema migrations and backup/restore interface; quarantine corruption without destructive repair.

**Minimum acceptance:** Kill process before and after commit; previous accepted revision intact and unreferenced blob discoverable. Reject stale revision, tampered bytes, traversal, unsupported schema. Verify concurrent writers cannot both acquire scheduler ownership. Backup/restore preserves trial IDs and blobs.

**Evidence:** Crash-injection transcript, backup manifest, integrity-check report. State: OPEN.

#### A5 — SDK, CLI and trusted evaluator foundation

**Dependencies:** A1,A2,A3,A4.  
**Implementation:** Implement shared registry and plan validation/execution API, CLI doctor/evaluators/validate/plan and minimal sequential trial executor against built-ins. Define trusted local SDK evaluator registration, top-level spawn entry and explicit code identity. Add pure arithmetic and seeded normal-draw diagnostics.

**Minimum acceptance:** Same-input SDK/CLI result parity with canonical output; invalid evaluator fails before scheduling; project-supplied import paths never executed. Seeded outputs repeat across fresh processes; evaluator output with wrong units, missing required metrics or nonfinite values rejected.

**Evidence:** Executable fixture plans, CLI transcripts, typed API docs. State: OPEN.

### Campaign B — Experimental design and sampling

#### B1 — Deterministic grid and OAT design

**Dependencies:** A5.  
**Implementation:** Generate full factorial ordered Cartesian products and baseline-centered OAT, with numeric/categorical factors, fixed settings, stable design IDs and optional explicit typed constraint predicates. Precompute counts with arbitrary precision before allocation. Include excluded design records and reasons.

**Minimum acceptance:** For 2x3x2 grid produce exactly 12 rows, last factor fastest; 3-level and 2-level OAT gives 4 rows including one baseline. Reject duplicate levels, excessive products, impossible baseline and precision-collapsed numeric grids. Constraint filter retains source ordinals and exclusion count.

**Evidence:** Frozen manifests, independent itertools reference, cardinality rejection evidence. State: OPEN.

#### B2 — Factorial effects and randomized blocks

**Dependencies:** B1.  
**Implementation:** Generate complete balanced two-level factorials, replicate cells, randomize order and support balanced complete blocks with explicit block IDs. Use deterministic permutation separate from model seeds. Materialize coded columns and estimable main/two-factor effects metadata.

**Minimum acceptance:** For y=10+2x1-3x2+4x1x2 recover effects 4,-6,8; order change leaves estimates unchanged. Each block contains every treatment once; no duplicate IDs; reject confounded, incomplete or incompatible block definitions rather than silently using unblocked analysis.

**Evidence:** Design matrices, permutations, analytical effect oracle and invalid-design fixtures. State: OPEN.

#### B3 — IID stochastic designs

**Dependencies:** A5,A3.  
**Implementation:** Generate independent uniform continuous, bounded integer and categorical factors from explicit marginals and deterministic RNG. Log exact probabilities, domain and sample counts; no clipping or hidden rejection. Use independent design and model RNG; handle fixed factors and stochastic replicates.

**Minimum acceptance:** Test integer endpoints, category zero probabilities, invalid probability sum and domain containment. Seeded sample replay exact within pinned environment; independently compute mean/variance of uniform and categorical distribution; statistical checks use predeclared generous tolerance and multiple fixed seeds, not fragile p-value thresholds.

**Evidence:** Sampling manifest, distribution fixtures, seeded moment report. State: OPEN.

#### B4 — Latin hypercube and scrambled Sobol

**Dependencies:** B3.  
**Implementation:** Use scipy.stats.qmc with frozen raw unit coordinates, explicit monotone linear/log maps and sampler version. Continuous bounded factors only; no post-filtering that destroys balance. Independently scrambled Sobol replicates are separately identified groups.

**Minimum acceptance:** For LHS N=32,d=3 verify every stratum occurs once per dimension; Sobol N=64 verify power-of-two and finite coordinate/domain checks. Reject N=63 and incompatible discrete/conditional constraints; no skipped first point or thinning. Different scrambles have distinct stream IDs, rerun reproduces stored design.

**Evidence:** Raw coordinates, transformed table, strata and replay checks. State: OPEN.

#### B5 — Frozen campaign planner and design gate

**Dependencies:** B1,B2,B3,B4.  
**Implementation:** Combine designs, replicated trials, pairing groups, input artifacts, execution order, cost estimates and budgets into immutable campaign manifest. Support design preview and explicit freeze. Validate constraints before admission; distinguish excluded design candidate and failed executed trial.

**Minimum acceptance:** Independent count T=N*R, exactly one logical ID per row/replicate; freeze rejects invalid plan, unsupported inference design and missing evaluator input. Preview and actual submission same digest. Changing concurrency does not alter scientific manifest; editing frozen plan creates new revision.

**Evidence:** Coverage matrix, frozen manifests, preview/submit parity, resource estimates. State: OPEN.

### Campaign C — Trial execution and recovery

#### C1 — Bounded native CPU process execution

**Dependencies:** B5,A4.  
**Implementation:** Implement spawn-compatible process supervisor and single committer. Start at most configured workers; bounded submission, result IPC and logs; enforce schema on returned payload. Track actual attempt lifecycle and elapsed monotonic time. Qualify built-in evaluators with numeric thread cap.

**Minimum acceptance:** Sequential and 2-worker runs yield same logical result digest for deterministic and seeded evaluators; instrument max active workers; exception and unexpected process exit become failures; validate wrong shape/type/output size. Native Windows spawn must execute real worker, not a synchronous substitute.

**Evidence:** Process traces, peak worker counts, result parity and failure classifications. State: OPEN.

#### C2 — Timeouts, pause and cancellation

**Dependencies:** C1.  
**Implementation:** Implement no-new-admission pause, cooperative cancellation and bounded hard terminate for managed pure workers, monotonic deadlines, queue cancellation and shutdown cleanup. Explicit first-terminal-transition-wins policy; record late completions and reason.

**Minimum acceptance:** Slow fixture hits timeout without blocking on executor shutdown. Pause preserves running successes and queued remainder; resume dispatches only remaining eligible work. Cancel during result publication cannot overwrite accepted success. Verify no remaining managed child PIDs after test on Windows/Ubuntu.

**Evidence:** Deadline measurements, state-transition traces, cleanup evidence. State: OPEN.

#### C3 — Checkpoint, restart and retry

**Dependencies:** C1,C2,A4.  
**Implementation:** Persist complete trial and attempt ledger, deterministic seeds, lease tokens and command history. Resume exact frozen manifest after abrupt termination. Retry failed/interrupted trials only under policy with bounded attempts and preserved logical identity; completed trial never resubmitted implicitly.

**Minimum acceptance:** Inject crash while workers run, between artifact publish and DB commit and after commit; reopen marks old running attempts interrupted; completed successes unchanged; stale completion refused; retry same seed and new token. Compare final semantic results to uninterrupted control; attempt count does not inflate n.

**Evidence:** Recovery and replay manifests, crash transcripts, before/after hashes. State: OPEN.

#### C4 — Provenance and resource-safe result ingestion

**Dependencies:** C3.  
**Implementation:** Implement artifact validation, bounded tables/trajectories, metric schemas, source input hashes and content-addressed store. Capture warnings, timings, exit status, environment, code identity and optional bounded logs. Allow explicit import of observational results without labeling them executed.

**Minimum acceptance:** Tampered artifact fails verification; path traversal and oversized result fail without terminal success; missing required metric remains failure; optional missing metric recorded separately. Duplicate result acceptance rejected by lease/unique constraint; imported evidence retains origin label.

**Evidence:** Output schema examples, integrity and resource tests, artifact inventory. State: OPEN.

#### C5 — Execution integrity and campaign control gate

**Dependencies:** C1,C2,C3,C4.  
**Implementation:** Deliver campaign status, pagination, status filters, progress denominators, command table for active scheduler and explicit retry/resume policies. A terminal campaign with failures differs from all-succeeded. Implement disk quota and attempt budget accounting and practical local concurrency diagnostics.

**Minimum acceptance:** Execute mixed success/exception/timeout/cancelled campaign; verify state partition equals planned trials, no duplicate terminal acceptance, no missing observations hidden. Stress 1,000 cheap trials, bound queue and workers, simulate disk-full/DB-lock errors and retain previous committed evidence.

**Evidence:** Native execution report, status ledger, budget and stress traces. State: OPEN.

### Campaign D — Design-aware scientific analysis

#### D1 — Descriptive and design-aware uncertainty

**Dependencies:** C5.  
**Implementation:** Implement finite numeric summaries, counts, stable mean/sample variance, quantiles, empirical distribution and IID t interval with explicit experimental-unit assumptions. Distinguish deterministic grid, stochastic replicate, imported data and QMC. Report undefined cases, metric missingness and conditional complete-case analysis.

**Minimum acceptance:** For [1,2,3,4,5], mean=3, sample variance=2.5, SE=sqrt(.5); compare t quantile with SciPy reference. n=0/1, constant, overflow and missing outcomes handled explicitly. No IID interval for grid or one QMC scramble.

**Evidence:** Numeric table with oracle values, analysis eligibility tests, warning snapshots. State: OPEN.

#### D2 — Baseline, paired and independent contrasts

**Dependencies:** D1,B2.  
**Implementation:** Implement absolute and relative deltas, complete-pair joins by immutable pair keys, paired interval and independent Welch interval. Metric unit/definition compatibility, direction, declared family correction and explicit exploratory versus confirmatory flag.

**Minimum acceptance:** Pair differences [1,2,3] give mean=2, variance=1; shuffled rows unchanged; mismatched IDs, duplicate pairs, incompatible metrics and zero baseline handled. Compare Welch formula independently; incomplete planned pairs suppress default confirmatory interval; Bonferroni uses alpha/m.

**Evidence:** Contrast fixtures, eligibility ledger, exact pairing and comparison tests. State: OPEN.

#### D3 — Factorial and blocked effect analysis

**Dependencies:** D1,B2.  
**Implementation:** Compute balanced cell means, main and two-factor effects with coded contrasts; block-level contrasts and interaction tables; show coverage and replication count. Reject incomplete/unbalanced designs for complete factorial formulas; do not pretend aliasing can be solved from missing rows.

**Minimum acceptance:** Recover exact additive and interaction coefficients from B2 fixture; independent least squares on orthogonal design matrix yields half effects. Removing a cell produces unavailable complete-design effects. Block offsets cancel from within-block contrasts; categorical labels preserved.

**Evidence:** Factorial oracle, block fixture, effect tables and coverage report. State: OPEN.

#### D4 — Local sensitivity and parameter response

**Dependencies:** D2,B1.  
**Implementation:** Implement OAT comparisons, finite-difference central/one-sided derivatives with admitted parameter domains, representable steps, step-halving diagnostics and unit ratios. Stochastic comparisons require explicit paired design; categorical factors get level contrasts only.

**Minimum acceptance:** For f(x)=x² at x=2 central slope=4 within declared tolerance; forward slope=4+h, show truncation. Step collapse, invalid boundary, failed endpoint and unknown units never return fabricated derivative. Paired noise cancellation verified on seeded additive-noise model.

**Evidence:** Derivative fixtures, step-size diagnostics, parameter-response artifacts. State: OPEN.

#### D5 — Monte Carlo and research analysis gate

**Dependencies:** D1,D2,D3,D4,B4.  
**Implementation:** Provide estimator of IID mean and standard error, independent randomized-QMC replicate-mean uncertainty, convergence summaries with explicit prefix order, fixed analysis-plan lineage and analysis cache keyed by trial set. Retain all failures and eligibility reasons; no optional stopping claim.

**Minimum acceptance:** Integral of x² on [0,1] exact 1/3; compare IID and independent-scramble means over fixed seeds, report observed error without claiming universal QMC superiority. One scramble no interval, r>=2 scrambles use r means. Changing failed trial set invalidates cache; preplanned versus post-hoc distinction survives export.

**Evidence:** Analytic integral report, replicate means, failure accounting and analysis hashes. State: OPEN.

### Campaign E — Interactive research workstation

#### E1 — Editable plan and design workbench

**Dependencies:** C5,D5.  
**Implementation:** Implement loopback browser with local bundled assets, searchable evaluator registry, typed factor/domain/metric forms, design method selection, budget preview, root seed and analysis settings. Edit and freeze new revision without source edits. Dataset input selection bounded and explicit.

**Minimum acceptance:** Native browser constructs a grid and a stochastic plan, previews correct count, freezes, loads saved plan and matches CLI digest. Invalid form yields field-specific error and cannot submit. Unknown evaluator or arbitrary Python payload refused; no external requests.

**Evidence:** Browser screenshots, request trace, UI/SDK/CLI digest parity. State: OPEN.

#### E2 — Run dashboard and durable controls

**Dependencies:** E1.  
**Implementation:** Implement campaign list, progress by exact state, live bounded polling, attempt details and logs, pause/cancel/resume/retry with confirmation for destructive commands, persistence of completed results. Display interruption and actual worker count.

**Minimum acceptance:** Native browser runs short campaign with deliberate failures, shows exact terminal counts, pauses/resumes slow fixture, loads project after restart. Cancellation race and late message cannot change accepted result. Pagination works without loading all artifacts.

**Evidence:** Screenshots, browser lifecycle assertions, native job trace. State: OPEN.

#### E3 — Scientific design and response visualization

**Dependencies:** E1,D5.  
**Implementation:** Render parameter scatter/strata, factorial effect and interaction plots, response curves/surfaces on complete grids, convergence plots, histograms and paired/independent intervals with assumption labels. Missing/failed points explicit, color scale fixed for comparison, axis unit and orientation recorded. Provide numeric table for each figure.

**Minimum acceptance:** Compare plotted series to analysis artifacts and known grids; no interpolation across failure gaps; incomplete surface mask correct; no misleading interval on deterministic grid; test zoom/selection and keyboard access. Export actual chart data and validate axis labels.

**Evidence:** Numeric plot fixtures, SVG/PNG examples, native interaction test. State: OPEN.

#### E4 — Research comparison and evidence inspector

**Dependencies:** E2,E3.  
**Implementation:** Provide side-by-side compatible campaigns, baseline delta and pair diagnostics, selected analysis plan, provenance and attempt history. Read original artifacts safely; distinguish imported/unverified evidence and replay status. Allow analysis revision without mutating frozen trials.

**Minimum acceptance:** Compare same campaign gives exact zero delta when defined; reject unit/metric mismatch and ambiguous pairing; failed cells visible. Edit analysis after execution creates labeled exploratory descendant; browser report data equals SDK analysis output.

**Evidence:** Comparison JSON, screenshots, provenance and invalid-comparison tests. State: OPEN.

#### E5 — Guided scientific laboratory gallery

**Dependencies:** E1,E2,E3,E4.  
**Implementation:** Ship at least 18 editable offline experiments spanning factorial, OAT, block, IID, LHS, Sobol, seeded replication, paired comparison, sensitivity, failure and restart workflows. Each includes question, equations, expected numeric checks, assumptions, editable controls and limitations. Cover every admitted design and built-in evaluator.

**Minimum acceptance:** Run all examples through SDK/CLI, validate expected statuses and independent references; representative native browser executes at least grid, stochastic, comparison and recovery flow. No gallery entry relying on remote asset or absent evaluator.

**Evidence:** Gallery manifest, per-example validation report, actual output images. State: OPEN.

### Campaign F — Packaging and release qualification

#### F1 — Portable results and publication-quality reports

**Dependencies:** E5.  
**Implementation:** Implement canonical JSON, typed scalar CSV + schema sidecar, attempt ledger, numeric chart CSV, SVG/PNG and self-contained HTML with plan, methods, status counts, estimates, assumptions, environment and provenance. Preserve exact identities and failure values; escape all strings.

**Minimum acceptance:** Roundtrip integer/category/float/missing and units without loss; compare numeric chart artifacts to rendered figure inputs. Report includes failed trials and withheld intervals; no CDN/font calls, spreadsheet formula injection mitigated in explicit display CSV distinct from lossless typed export.

**Evidence:** Export schema, roundtrip fixtures, report examples and chart hashes. State: OPEN.

#### F2 — Research bundles and reproducible replay

**Dependencies:** F1,C3.  
**Implementation:** Package plan, frozen trials, typed inputs, ledger snapshot, outputs, analysis and manifest with hashes. Stream bounded verify/extract to fresh project. Replay only known compatible trusted evaluator, compare exact metadata and numeric tolerance policy; distinguish verify-only for unavailable evaluator.

**Minimum acceptance:** Tamper bytes, manifest, duplicate ZIP paths, symlink, traversal and excessive expansion rejected before publish. Replay deterministic and seeded examples, failure status preserved. Changed code identity requires explicit new replay policy; imported code never executed. Backup/restore recovery validated.

**Evidence:** Bundle fixtures, hash manifest, replay transcript and adversarial archives. State: OPEN.

#### F3 — Scientific and adversarial verification gate

**Dependencies:** F2,D5,E5.  
**Implementation:** Map every hard criterion to implementation and observed evidence. Independent analytical/reference implementations, seeded properties, fault injection, resource tests, process cleanup, offline checks and source/dependency boundary scan. Run focused local/Ubuntu tests during development; prepare native full matrix only at F5.

**Minimum acceptance:** Test exact factorial, pairing, seed stability, LHS strata, Sobol constraints, numerical uncertainty, crash points, stale tokens, resource exhaustion, invalid input and tampering. Minimize counterexamples; do not weaken thresholds to gain green status. Review sample-vs-attempt counting and incomplete-case policy.

**Evidence:** Requirement/evidence ledger, independent oracle tests, minimized counterexamples, qualification scripts. State: OPEN.

#### F4 — Performance, README, install and licensing

**Dependencies:** F1,F2,F3.  
**Implementation:** Measure representative trial materialization, scheduling overhead, CPU scaling, result persistence, analysis and report generation after semantic parity. At least 3 repeats, record hardware/runtime/thread/seed, failures, memory method and limitations. Publish graphical README with actual charts/screenshots and architecture, installation guide, MIT or justified license and notices.

**Minimum acceptance:** Reproduce benchmark script and raw output; distinguish total wall time from evaluator work and overhead. No claimed speedup unless workload semantics equal. README graphic must derive from actual recorded numeric result or real UI screenshot, not fabricated visual. License inventory and redistribution review documented.

**Evidence:** Raw benchmark JSON, actual visual assets, dependency inventory, license and install docs. State: OPEN.

#### F5 — Exact-candidate native release qualification

**Dependencies:** F1,F2,F3,F4.  
**Implementation:** Freeze candidate, audit 30 package criteria, build/install clean wheel on Windows/Ubuntu Python 3.11/3.12 using acquired wheelhouse and no-index install; run full native scientific, process, restart and browser suite, independent critical fixture reruns, report and bundle replay. Preserve exact SHA and artifacts, no tag/merge without approval.

**Minimum acceptance:** All four matrix cells pass mandatory tests with no unexpected skips; actual spawned workers and browser controls run on both OSes. Offline runtime guard and browser request routing recorded, not claimed as OS air gap. Publish verified/open/blocked rows with exact commands and hashes. Documentation descendants clearly distinguish tested source.

**Evidence:** Full CI job manifests, wheel/test/screenshot hashes, release report, checkpoint, signed-off limitation list. State: OPEN.

## 6. Campaigns G–L — advanced development

Not release prerequisites. Execute only after F5 and explicit user approval. All advanced packages inherit the same scientific, storage, safety and evidence contracts.

### Campaign G — Advanced experimental designs

#### G1 — Fractional factorial screening

**Dependencies:** F5.  
**Implementation:** Implement regular two-level fractional designs with explicit generators, defining relation, resolution and alias sets over GF(2). Report effects only with declared alias assumptions.

**Minimum acceptance:** For half fraction I=ABC verify A aliases BC, B aliases AC, C aliases AB; enumerate full columns independently. Reject inconsistent generators and unsupported nonregular designs.

**Evidence:** Alias table and design reference fixture. State: OPEN.

#### G2 — Response-surface designs and diagnostics

**Dependencies:** G1.  
**Implementation:** Add central composite and Box-Behnken for bounded continuous factors, center replicates, coded/physical maps, quadratic fitting with rank and lack-of-fit diagnostics. Explicit feasibility of axial points.

**Minimum acceptance:** Recover known quadratic coefficients from full-rank design; reject clipped axial points and rank-deficient fit; compare independent least squares and prediction residuals.

**Evidence:** Design matrices, quadratic oracle, domain rejection tests. State: OPEN.

#### G3 — Constrained and mixed-factor experimental designs

**Dependencies:** G1,G2.  
**Implementation:** Provide bounded candidate-set design selection with D-optimal criterion, mixed categories and explicit constraints, deterministic tie rules and reproducible candidate coverage. Label heuristic, not global optimum.

**Minimum acceptance:** On small finite candidate set enumerate all combinations and compare achieved log determinant; reject singular candidates; preserve exclusions and local optimality gap if known.

**Evidence:** Enumeration oracle, selected designs, objective trace. State: OPEN.

#### G4 — Adaptive experimental proposals

**Dependencies:** G2,G3.  
**Implementation:** Implement explicit budgeted sequential design, acquisition rule and immutable proposal/observation history. Start with finite candidate pool and bounded surrogate; preserve rejected and failed proposals. Separate exploratory optimization from confirmatory inference.

**Minimum acceptance:** Known convex bowl: compare proposed points and budget to exhaustive finite pool; seed replay and duplicate policy; failed observations do not become favorable values. Do not promise convergence beyond proved conditions.

**Evidence:** Proposal history, surrogate diagnostics, held-out test results. State: OPEN.

#### G5 — Advanced design qualification

**Dependencies:** G1,G2,G3,G4.  
**Implementation:** Build full design comparison, alias-aware results, feasible candidate counts and uncertainty labels; integrate advanced methods into SDK/CLI and UI without silently changing core semantics.

**Minimum acceptance:** Independent design-matrix rank/alias checks, immutable replay and model failure coverage; all advanced designs have guided examples and charts; core regression suite passes.

**Evidence:** G gate evidence ledger, design gallery and replay results. State: OPEN.

### Campaign H — Global sensitivity and uncertainty

#### H1 — Global variance-based sensitivity

**Dependencies:** F5,D5.  
**Implementation:** Implement independent-input pick-freeze Sobol first/total-order estimators with named formula, coupled A/B matrices, base sample count, failure policy, variance-zero handling and uncertainty via independently randomized designs. Use qualified SALib or audited implementation with independent oracle.

**Minimum acceptance:** For additive f=x+2y, x,y IID U(0,1), expected first/total indices .2,.8. Verify sampling matrix coupling and convergence over fixed budgets; do not clamp negative finite-sample estimates. Reject dependent inputs under independent formula.

**Evidence:** Sampling matrices, analytic indices and uncertainty evidence. State: OPEN.

#### H2 — Morris elementary effects screening

**Dependencies:** H1.  
**Implementation:** Implement trajectories with declared grid levels, delta, transformed units, trajectory count and mean/mu-star/sigma. Track invalid steps and unsupported mixed parameters.

**Minimum acceptance:** Linear additive model gives signed elementary effects equal coefficients on normalized domain, mu-star absolute values, sigma zero within tolerance. Check exactly one coordinate changes per step; failure breaks trajectory and is counted.

**Evidence:** Trajectory manifest and linear oracle. State: OPEN.

#### H3 — Correlated input and uncertainty propagation

**Dependencies:** H1,H2.  
**Implementation:** Support declared Gaussian-copula or empirical joint sampling with PSD covariance validation, marginal transforms and joint sample diagnostics. Distinguish dependent sensitivity from independent Sobol indices; only provide scientifically justified dependent summaries.

**Minimum acceptance:** Recover target correlation within predeclared simulation tolerance; singular PSD and invalid matrix handling explicit; no silent projection to nearest PSD. Show nonlinear marginal transform changes Pearson correlation.

**Evidence:** Joint sampling report, matrix fixtures, dependence warnings. State: OPEN.

#### H4 — Bootstrap and replicate-aware uncertainty

**Dependencies:** H1,H3.  
**Implementation:** Implement bounded percentile bootstrap, paired/block resampling and independent scramble-level resampling, with declared experimental unit and RNG namespace. No resampling individual QMC points as IID. Label coverage limitations.

**Minimum acceptance:** Constant sample degenerate, known seeded bootstrap reproducible; paired resampling preserves pair IDs; block retains whole block; test coverage on synthetic normal family with predeclared tolerances and Monte Carlo error.

**Evidence:** Resample indices, interval report, coverage experiment. State: OPEN.

#### H5 — Uncertainty and sensitivity qualification

**Dependencies:** H1,H2,H3,H4.  
**Implementation:** Integrate global indices, screening, joint distributions and bootstrap into analysis ledger and graphics. Clearly separate aleatoric, input, numerical and model discrepancy uncertainty where declared.

**Minimum acceptance:** Additive and interaction oracle families, degenerate variance, failure matrices and correlated-input refusal cases pass; all estimates preserve method/sample-count/interval semantics.

**Evidence:** H evidence ledger and reproducible sensitivity reports. State: OPEN.

### Campaign I — Advanced inference and experimental units

#### I1 — Sequential analysis and stopping

**Dependencies:** F5,C5.  
**Implementation:** Support prespecified bounded interim looks, alpha-spending or conservative union-bound allocation, explicit stop rule and full look history. No ordinary fixed-sample interval after unplanned stopping labeled confirmatory.

**Minimum acceptance:** Simulate null over fixed seeds and compare observed false-positive rate with declared Monte Carlo tolerance; verify cumulative spending <= alpha, stopping never exceeds budget, missing looks visible.

**Evidence:** Stopping policy, null simulation, look ledger. State: OPEN.

#### I2 — Power and sample-size planning

**Dependencies:** I1.  
**Implementation:** Add planning calculations for supported IID/paired mean contrasts under declared effect, variance and assumptions; exact numerical power where supported using noncentral t or simulation, separate planned and observed sample sizes.

**Minimum acceptance:** Compare independent reference formulas and simulated coverage/power with uncertainty. Reject zero effect when finite target power impossible, invalid alpha and unsupported clustered design.

**Evidence:** Power curves, assumption table, simulation results. State: OPEN.

#### I3 — Nested and hierarchical replication

**Dependencies:** I2,H4.  
**Implementation:** Represent experiment units, repeated measurements and nested replicate IDs; aggregate or resample at declared independent unit, support simple balanced variance component estimates with explicit design assumptions.

**Minimum acceptance:** Synthetic nested offsets distinguish within/between variation; duplicated measurements do not inflate independent n. Reject unidentified variance components and missing hierarchy IDs.

**Evidence:** Hierarchy manifest, variance oracle, pseudoreplication counterexample. State: OPEN.

#### I4 — Multiple endpoints and confirmatory families

**Dependencies:** I1,I2,I3.  
**Implementation:** Implement predeclared endpoint families, Holm/Bonferroni procedures for admitted valid p-values, adjusted intervals where justified, explicit exploratory analysis registry and multiplicity warnings.

**Minimum acceptance:** Hand p-value example verifies Holm ordering/monotonicity and rejection; equal p-value ties stable; invalid/missing tests cannot silently shrink confirmatory family. Replay frozen alpha allocation.

**Evidence:** Multiplicity fixture and analysis provenance. State: OPEN.

#### I5 — Advanced inference gate

**Dependencies:** I1,I2,I3,I4.  
**Implementation:** Integrate prespecified stopping, power, nesting and endpoint families; report assumptions, exclusions, exploratory status and empirical qualification separately from theorem claims.

**Minimum acceptance:** Reproduce null/power simulations, block/nested counterexamples and multiple-comparison fixtures; do not claim regulatory/clinical compliance; independent audit of experimental-unit semantics.

**Evidence:** I gate report, reference notebooks/data, negative results. State: OPEN.

### Campaign J — Large-scale execution and recovery

#### J1 — Large campaign planning and lazy manifests

**Dependencies:** F5,C5.  
**Implementation:** Support bounded chunked enumeration and paginated durable manifest for campaigns exceeding core in-memory envelope; identity independent of chunk size. Explicit disk/IO budgets.

**Minimum acceptance:** Compare streamed and eager 10k design digests, test overflow/preflight on infeasible count without allocation; interruption resumes at stable cursor and no duplicate trial IDs.

**Evidence:** Chunk manifests, memory and disk profile. State: OPEN.

#### J2 — Efficient scheduling and storage

**Dependencies:** J1,C3.  
**Implementation:** Optimize dispatch batching for cheap evaluations and indexed ledger queries; adaptive batch size within fixed semantics and budgets, no hidden loss of per-trial failure granularity. Measure total versus worker CPU time.

**Minimum acceptance:** Compare identical results and failures with baseline scheduler; recover a partially processed batch without duplicating accepted results; report throughput/memory at 1/2/4 workers where available.

**Evidence:** Raw benchmark and batch crash tests. State: OPEN.

#### J3 — Deterministic artifact deduplication and cache

**Dependencies:** J1,J2.  
**Implementation:** Add content-addressed reuse only when evaluator declares pure deterministic semantics, full input/seed/code identity matches and output validates. Provenance records reuse rather than new independent observation.

**Minimum acceptance:** Changing seed, code, units or input hash invalidates cache; duplicated planned replicates never inflate independence when reused; corrupted cached artifact refused; concurrent publication safe.

**Evidence:** Cache hit/miss tests, identity rules, resource profile. State: OPEN.

#### J4 — Optional neutral distributed execution interchange

**Dependencies:** J2,J3.  
**Implementation:** Define exportable trial shards and verified result ingestion for separately operated trusted executors. No mandatory AetherGrid or network service; external execution marked origin, shard ownership and duplicate detection explicit.

**Minimum acceptance:** Partition/recombine matches local manifest; reject stale, duplicate/conflicting and wrong-evaluator result; missing shards remain incomplete. Test offline file transfer simulation and retry lineage.

**Evidence:** Shard schema, reconciliation fixtures, no-network test. State: OPEN.

#### J5 — Scale and recovery qualification

**Dependencies:** J1,J2,J3,J4.  
**Implementation:** Evaluate large design planning, scheduling, caching and shard recovery against baseline at same semantics; publish raw environment, overhead, memory and negative results. Cap acceptance workloads to actual measured hardware.

**Minimum acceptance:** Interrupt large campaign and reconcile all planned identities; no count loss, stale overwrite or silent approximation. Check performance regression and bounded memory claims against measured peaks.

**Evidence:** J gate evidence, scale profiles and checkpoint hashes. State: OPEN.

### Campaign K — Neutral interoperability

#### K1 — Neutral evaluator interchange contract

**Dependencies:** F5,F2.  
**Implementation:** Define portable JSON request/result envelope for trusted installed adapters: version, parameter/metric schemas, explicit units, seed, artifacts, resource budgets and structured failure. No automatic import/execute from file.

**Minimum acceptance:** Roundtrip independent reference adapter without Aether repos; mismatch versions/units fail; unregistered code is verify-only. Hash request and result separately.

**Evidence:** Schema, reference implementation, compatibility fixtures. State: OPEN.

#### K2 — Explicit trusted external evaluator adapter

**Dependencies:** K1,J4.  
**Implementation:** Support opt-in local developer registration of approved executable/argument template and version identity, controlled environment, explicit data paths and bounded output/time. No shell, project-provided executable or untrusted code sandbox claim; disclose process-tree containment limits.

**Minimum acceptance:** Registered benign fixture runs with correct typed results; malicious filename treated as data; timeout/oversized output classified; project cannot change executable path or network permissions. Qualify supported Windows/POSIX cleanup.

**Evidence:** Adapter docs, process traces, adversarial fixtures. State: OPEN.

#### K3 — Neutral data and model interchange

**Dependencies:** K1,F2.  
**Implementation:** Provide typed columnar exchange option with schema and provenance for scientific data, statistics and other workstations; artifact schema negotiation, optional dependencies, no internal cross-repo imports. Preserve nulls and identities.

**Minimum acceptance:** Independent consumer reads exported JSON/CSV or qualified Arrow; units, categorical values, seed and failure status exact. Unsupported logical types reject without silent loss.

**Evidence:** Exchange schemas, cross-reader tests, optional dependency inventory. State: OPEN.

#### K4 — Cross-tool experiment handoffs

**Dependencies:** K2,K3.  
**Implementation:** Create portable request/result bundles for workflow and notebook consumers, with explicit manual/approved integration, immutable evidence citations and resume manifest. Distinguish locally executed versus external claims.

**Minimum acceptance:** Simulated independent tool roundtrip; missing adapter yields verify-only; artifact path/content mismatch rejected. No dependency on other Aether repositories even in mandatory integration tests.

**Evidence:** Handoff examples, provenance DAG, failure cases. State: OPEN.

#### K5 — Interoperability and trust gate

**Dependencies:** K1,K2,K3,K4.  
**Implementation:** Publish versioned contract and capability negotiation, external execution trust model, data exchange docs and compatibility suite. No auto-discovery of arbitrary installed executables, remote code or untrusted package downloads.

**Minimum acceptance:** Clean core install works without optional adapters; accepted result contract validated independently; all negative trust cases fail closed. Verify portability and license boundaries.

**Evidence:** K evidence ledger, compatibility matrix and threat model. State: OPEN.

### Campaign L — Advanced workstation and final qualification

#### L1 — Advanced scientific visual analytics

**Dependencies:** G5,H5,I5,J5,K5.  
**Implementation:** Add linked multi-dimensional projections, uncertainty and sensitivity panels, alias-aware effects, adaptive proposal traces and large-campaign downsampling with explicit selection/approximation labels.

**Minimum acceptance:** Plot exact underlying values and declared sampled subset; masks failure points; preserve axis units and interval assumptions; test accessible tables and export parity.

**Evidence:** Actual screenshots, numeric chart data, rendering tests. State: OPEN.

#### L2 — Extensible reports and research narratives

**Dependencies:** L1.  
**Implementation:** Provide editable structured report layouts, evidence-linked figures, results tables and reproducible research narratives with explicit user annotations, no arbitrary code or remote rendering. Include multiple endpoint and replay status.

**Minimum acceptance:** Change layout without altering scientific digest; every numeric claim resolves to artifact or labeled user text; offline regeneration and escaped hostile labels; compare reports semantically.

**Evidence:** Report templates, artifact citations, regeneration tests. State: OPEN.

#### L3 — Native distribution and extension lifecycle

**Dependencies:** L1,L2,K5.  
**Implementation:** Evaluate standalone installers only if requested and justified, otherwise reproducible wheelhouse distribution. Explicit trusted extension registration, version compatibility and uninstall/migration; review native and transitive redistribution terms.

**Minimum acceptance:** Clean Windows/Ubuntu install/uninstall and upgrade preserves project data; incompatible extension fails closed; offline package installation verified, licenses included. No hidden runtime downloads.

**Evidence:** Installer/wheelhouse artifacts, migration fixtures, license review. State: OPEN.

#### L4 — Long-term archive and recovery

**Dependencies:** L2,L3,J5.  
**Implementation:** Implement versioned migration chain, archival manifest, checksummed backup, schema compatibility and verified restore on supported platform. Preserve old evidence and code identity; unavailable evaluator remains verify-only.

**Minimum acceptance:** Restore old/new archives and replay compatible fixtures; corrupt archive rejected; interrupted migration leaves original untouched; independent hash verification and recovery drills.

**Evidence:** Archive fixtures, migration ledger and restore report. State: OPEN.

#### L5 — Advanced full release qualification

**Dependencies:** L1,L2,L3,L4.  
**Implementation:** Audit all 60 requirements at exact candidate revision; complete native matrix, advanced optional capability checks, benchmark parity, independent oracles, migration and offline checks. Preserve all negative results and roadmap after release.

**Minimum acceptance:** All mandatory admitted criteria have exact evidence; optional unavailable capabilities declared not positively qualified; no stale CI, unexecuted tests or invented external certification. Merge/tag only explicit approval.

**Evidence:** Complete ledger, qualified source SHA, full evidence archive, release notes and checkpoint. State: OPEN.

## 7. Built-in evaluator and reference gallery contract

Provide a stable capability entry for each evaluator below. Names can change only with a documented mapping. Every evaluator must validate input domains and return typed metric definitions. Every scientific example must include its own formula/assumptions, expected checks, seed policy, failure policy, and editable project. Expected values here are analytical design targets, not observed implementation results. Use exact equality only for exact discrete/canonical contracts, otherwise specify absolute plus relative tolerance and condition-dependent justification. No blanket epsilon for all science.

| Fixture family | Inputs and independent target | Acceptance emphasis |
|---|---|---|
| Arithmetic | f(a,b)=a+b; 2+3=5 | SDK/CLI/browser parity, strict scalar schema |
| Factorial response | f(x1,x2)=10+2x1-3x2+4x1x2; x_i in {-1,+1}; ordered means 15,1,11,13 | Intercept 10, effects 4,-6,8; permutation and orthogonal least squares |
| Block nuisance | Same response plus block offsets -10,0,+10 | Within-block contrasts invariant to additive block offset |
| Quadratic | f(x)=x² on [0,4], baseline 2, h=.1 | Central derivative 4; forward difference 4.1 |
| Seeded noise | f(x)=x+epsilon, epsilon~N(0,1), explicit support for unbounded output | Independent streams, paired additive CRN difference exactly 1 for x=2 vs x=1 within float tolerance |
| Monte Carlo integration | f(u)=u², u~U(0,1) | True mean 1/3, variance 4/45; no promise of exact sample estimate |
| LHS/Sobol coverage | Three uniform continuous factors, N=32/64 | Unit-cube domain, LHS stratum coverage, Sobol power-of-two and independent scramble groups |
| Damped trajectory | y(t)=a exp(-kt), a>=0,k>=0; explicit ordered t>=0 | y(0)=a, y(t)=a if k=0, endpoint analytic; trajectory schema and units |
| Discrete category | probability levels [.25,.75] for labels A/B, output indicator B | Exact expected mean .75, variance .1875; no category interpolation |
| Failure and delay | Explicit controlled diagnostic exception/oversize/timeout selector; bounded sleep diagnostic | No fake success, retry semantics, process termination and resume; diagnostic fixtures not scientific measurements |

Minimum 18 individual example projects: arithmetic; 2x3 grid; OAT quadratic; 2-level main/interactions; complete blocks; grid with explicit exclusions; seeded IID uniform; categorical sampling; LHS; Sobol single scramble; independent scrambled Sobol replicates; seeded stochastic replication; paired CRN; independent Welch contrast; deterministic trajectory sweep; local sensitivity; failed-outcome comparison; crash/restart checkpoint exercise. A crash example may provide a guided test harness or documented safe fault injection fixture, not a GUI button that kills unrelated processes. Examples may cover more than one evaluator; gallery coverage test enumerates every registered built-in and design. Include at least one invalid plan as an explanatory negative example, counted separately from the 18 runnable examples.

### 7.1 Quantitative reference checks

- Factorial example: ordered by x1 then x2 (-1 before +1), the defining formula governs. Explicit evaluations: (-1,-1)=15, (-1,+1)=1, (+1,-1)=11, (+1,+1)=13. Mean=10. Use sums of coded signs or independent matrix solve to recover effects. Do not copy a transcribed inconsistent result into tests.
- Mean fixture [1,2,3,4,5]: sum=15, squared deviations=10, sample variance=2.5, standard error=sqrt(0.5). 95% Student interval with df=4 is approximately [1.0368,4.9632]. Validate against the chosen SciPy distribution version and independent formula.
- Paired fixture baseline [10,20,30], treatment [11,22,33], differences [1,2,3], mean=2, variance=1, standard error=1/sqrt(3). A missing pair is not an independent extra sample. Independent fixture baseline [1,2,3], treatment [3,4,5]: difference 2, sample variances both 1, SE=sqrt(2/3), Welch df=4.
- OAT grid with baseline (x=2,c=A), x levels [1,2,3], category levels [A,B]: baseline plus x=1, x=3 and c=B at x=2. Four points; category has named contrast, not derivative. Grid with x,y=[0,1,2] and x+y<=2 has 6 admitted, 3 excluded; preserve original ordinals.
- Replication fixture: 6 design points x 3 replicates = 18 logical trials. Suppose 16 succeeded, one failed, one interrupted. A successful retry of failed trial increases successes to 17, leaves planned total 18 and adds one attempt; it never creates a 19th logical observation. An interrupted attempt subsequently retrying with the same seed is not a new experimental replicate.
- Monte Carlo and QMC: E[U²]=1/3, E[U⁴]=1/5, variance=4/45. IID SE sqrt(4/(45N)) is a theoretical reference, not a realized estimate. For QMC estimate each scramble mean separately and compute between-scramble SE using r independent scramble means. Record both points per scramble and number of scrambles. Do not equate discrepancy with integrand error.
- Numerical safety: near-max float values, representability-collapsed grids, overflow in sum/variance and nonfinite evaluator returns must not become successful finite summaries through clipping. Stable mean may succeed when naïve sum overflows; record supported envelope and numerical failure when cannot faithfully compute.

### 7.2 Fault-injection matrix

Use controlled test-only hooks for points below, never production bypasses. On each restart check SQLite integrity, foreign keys, accepted result hash, trial/attempt counts and no orphan pointer. Preserve logs and minimal counterexample.

| Injection | Required behavior |
|---|---|
| Before campaign transaction commits | No partial active campaign; prior HEAD preserved |
| After trial claim, before process start | Running attempt recovered as interrupted; same seed on authorized retry |
| Worker dies before sending result | Structured worker failure; no accepted observation |
| Timeout coincides with valid completion | One transactional terminal transition; late event diagnostic |
| Artifact staged, before atomic replace | Staging file safely identified and excluded from committed result |
| Blob published, before DB commit | Orphan recoverable; no observation reference yet |
| After DB success commit, before UI response | Success visible on reload; never auto-rerun |
| Second scheduler starts | Exclusive ownership refusal, no marking live attempts interrupted |
| DB locked or disk quota exceeded | Bounded diagnostic; existing accepted evidence preserved |
| Corrupt bundle or changed evaluator identity | Refuse publish/replay or verify-only; no automatic code execution |

## 8. Benchmark and release evidence protocol

Benchmark only semantically equivalent workloads after independent correctness checks. Suggested measured workloads (initial targets, not promised throughput): 10,000-point frozen grid with 1 replicate; 1,000 cheap deterministic trials with one worker; 200 CPU-heavy trusted numeric evaluations at 1/2/4 workers where available; 1,000 seeded stochastic evaluations; 1,000 transactional result publications with bounded artifacts; 10,000 scalar observations plus factorial/paired summaries; report and bundle generation/replay for 500 trials. Use fixed seeds and actual evaluator definitions, exclude setup only if clearly labeled. Measure wall time and per-attempt CPU where available; report scheduling/IPC/store overhead separately. Collect at least three repeats with raw results, median/range, failure counts, parity hashes, dependency versions, platform, CPU, memory method and thread settings. Compare serial/parallel scientific results before claiming speedup. Avoid CI speed thresholds tied to unknown runner hardware. Report native allocations/RSS limits; tracemalloc alone measures Python allocations. No SOTA claims without credible current comparison and measured evidence.

Scoped CI: unit and focused scientific/contract tests on Ubuntu during A–E; add targeted native Windows spawn/recovery tests when platform-specific defect is likely. Use full matrix at F5 only (and L5 if advanced scope requested), with exact candidate SHA; repair and rerun affected checks if changes invalidate evidence. Do not add expensive CI fanout for each package. Browser tests may be separate focused jobs during E. Use limited workflow permissions and qualified runtime/action versions. Native full matrix requires Python 3.11 and 3.12 on Windows and Ubuntu, with clean installed wheel import, offline dependency wheelhouse installation, actual process workers, browser smoke, cancellation/recovery and independent fixture rerun. Initial browser/dependency acquisition can use network; runtime tests intercept browser requests and guard Python networking. Do not claim OS-level isolation unless separately proven. Record exact commands and observed statuses in job manifests, plus wheel/manifest/test XML/screenshot/artifact SHA-256. No unexpected skip of a hard requirement. Store evidence permanently in repository where practical; note expiring binary CI artifacts.

### 8.1 Requirement register and checkpoint

`docs/REQUIREMENTS.md` must list every A1–L5 package, dependencies, specific criterion, implementation paths, exact test names, tested SHA, command, runtime environment, observed result, artifact digest and limitation. Permitted package states: OPEN, IMPLEMENTED_UNVERIFIED, VERIFIED, BLOCKED, USER_ACCEPTED_DEVIATION. VERIFIED only if every hard criterion covered by observed evidence; do not mark all packages verified solely because aggregate CI is green. Optional unavailable capability recorded separately; do not call it verified. Explicit user approval required for accepted deviation, main merge, tag/release and G–L start. `CHECKPOINT.md` records repository/branch/base, exact verified source SHA, current head, completed and remaining packages, CI run IDs, known counterexamples, next dependency-ready work and actual blockers. Documentation-only descendants must be compared against tested source; do not claim new exact SHA was executed if not.

`docs/evidence/` contains raw benchmark results, test fixtures and logs/manifests, scientific output data, actual README images and qualification report. `docs/MASTER_HANDOFF_V1.md` retains this complete document including advanced roadmap. Preserve negative results, old manifests, experiment histories and Git ancestry. Do not delete evidence to conceal a failure. License original source with MIT if rights review supports it; document exact third-party versions and notices. No unapproved release publication.

### 8.2 Definition of done

A–F complete means a scientist can create and freeze a valid experimental design, execute actual bounded CPU trials, inspect successes and failures, interrupt and resume without losing valid results, analyze correct experimental units with justified uncertainty, compare compatible baselines, save and replay portable evidence, and operate the browser on both supported platforms. All 30 hard package criteria have observed evidence. No mandatory other Aether repository, GPU, cloud, external API or arbitrary user-code execution. Advanced G–L remain documented and OPEN. A screenshot or passing test without corresponding working feature is not enough. Independent calculations and actual native test results matter more than line count.

## 9. Repository guidance templates

### AGENTS.md (suggested)

- Read this handoff, current checkpoint, requirement ledger and actual repository instructions. Preserve validated source and history. Work only on authorized target branch.
- Implement the scientific core before UI; one typed engine shared by SDK, CLI and browser. Prefer mature pinned numerical libraries; independent mathematical oracles test wrappers and failure behavior.
- Do not use any other Aether project as runtime/test prerequisite. Never execute arbitrary project-supplied code, paths, shell or imports. Registered trusted developer code is not sandboxed.
- Freeze trial identities and RNG streams independent of schedule. Preserve logical trial versus attempt distinction; no automatic rerun of committed successes. Explicit failure, missingness, uncertainty and experimental-unit semantics.
- Keep scoped CI during development; full native qualification only at release gate. Fix actual failures, not acceptance thresholds. Commit verified increments and maintain durable checkpoints. Record actual observed evidence; never invent plugin/tool execution.
- No merge, release or advanced work without explicit approval. Retain all specifications, negative results and dependency notices.

### CLAUDE.md (suggested)

Follow AGENTS.md and the master handoff. Inspect current code/branches before changes. Recover verified checkpoint rather than restarting or blindly trusting old CI. Execute dependency-ready package requirements, use focused tests and independent oracles, and commit coherent increments. Preserve exact scientific semantics and durable identities. If a capability cannot run, document blocker and proceed with safe independent work. Do not replace implementation with tests or claim unobserved qualification. Maintain source/attempt/evidence provenance and user merge boundaries.

## 10. Starting implementation prompt

Execute the attached AetherExperiment Master Implementation Handoff v1.0 end to end.

Activate Trillion Protocol.

Use @UCS-Pro R7, @Trillion Developer++, @Algorithm Foundry, @Cognitive Expansion Operator v2.0, @OmO Controller, @Aether Synthesis, Adversarial Reviewer, Assurance Kernel and any other relevant available skills.

Target repository: https://github.com/SaridakisStamatisChristos/AetherExperiment

Inspect the actual repository, current branch, existing code, instructions and CI. Implement Campaigns A–F in full, covering all 30 subcampaigns A1–F5 in their specified dependency order. Follow our core-code-first philosophy. Reuse mature computational libraries, particularly NumPy, SciPy, Pydantic and SQLite.

Deliver a genuinely functional local-first, offline, CPU-capable experimental design and reproducible research workstation with native Windows and Ubuntu compatibility, Python SDK, CLI, editable experimental plans, factorial and stochastic designs, Latin hypercube and Sobol sampling, bounded parallel CPU execution, deterministic seed derivation, persistent checkpoints, failure-aware statistical analysis, scientific visualizations and portable research bundles.

Preserve experimental-unit identity, logical trial versus attempt distinction, immutable frozen designs, paired/independent seed semantics, valid uncertainty, units, numerical stability, explicit failure states, safe resource bounds and reproducibility. Never silently discard failed trials, count retries as replicates, or present deterministic/QMC observations as IID. No arbitrary project-supplied executable code. AetherExperiment must remain independently installable, without mandatory dependencies on any other Aether repository, GPU, cloud or remote service.

Work autonomously. Implement missing functionality, not merely tests. Execute scoped CI during development, repair real failures, commit verified increments and maintain durable checkpoints. Execute full native release qualification at F5. Verify all 30 mandatory subcampaigns individually and provide complete requirement/evidence register. Include a graphical README using actual scientific outputs and interface screenshots, architecture diagrams, a suitable license, third-party notices, reproducible examples and benchmark evidence. Preserve this complete master specification and all 30 advanced G–L subcampaigns in the repository. Do not start G–L, merge to main or create a release tag without explicit approval. Do not return prematurely while executable work remains. Never claim unavailable plugin execution or unobserved evidence.

## 11. Specification status and decisions

This is an independently authored Wave IV developer handoff following the AetherMesh and AetherData document structure. The technology stack, supported core experiment types, process model, defaults, quotas and advanced boundaries are proposed design decisions, not measured performance or user-approved deviations. Official numerical-library documentation was consulted for sampler and random-stream choices. No repository inspection, code changes, installation, benchmark or CI execution is claimed. Analytic fixtures and package dependency ordering are specification checks, not implementation qualification. Any repository conflict with this proposed design must be evaluated against actual instructions and scientific correctness, documented and resolved without silent loss of prior behavior.
