# AetherExperiment

Local-first experimental design and reproducible research workstation. CPU-only, no mandatory service, account, GPU or other Aether repository.

**A–F implementation complete — 30/30 gates verified.** All four native targets passed the exact-candidate clean-wheel release qualification (95 tests plus 15 critical reruns per target). No release tag or merge has been made. [Native matrix evidence](docs/evidence/final/native-matrix.json).

## Actual workstation and scientific output

Actual native Chromium screenshot and scientific plot from [browser run 48079777095](https://github.com/SaridakisStamatisChristos/AetherExperiment/actions/runs/48079777095) and [final-source evidence run 48080598640](https://github.com/SaridakisStamatisChristos/AetherExperiment/actions/runs/48080598640). The runtime source is identical; only evidence workflow and checkpoint changed.

![Native Chromium workstation](docs/evidence/final/workbench.jpg)

![Actual seeded IID response plot](docs/evidence/final/response.svg)

[Numeric chart data](docs/evidence/final/scientific-data.json) · [Raw benchmark samples and environment](docs/evidence/final/benchmark.json) · [Evidence hashes](docs/evidence/final/manifest.json)

## Architecture

```mermaid
flowchart LR
  P[Typed research plan] --> F[Immutable frozen design]
  F --> L[SQLite logical-trial ledger]
  L --> S[Bounded spawn scheduler]
  S --> W[Trusted local evaluators]
  W --> V[Validated atomic artifacts]
  V --> L
  L --> A[Design-aware analysis]
  A --> R[Plots and reports]
  L --> B[Portable research bundle]
  B --> Q[Verify / explicit replay]
  UI[Loopback browser / CLI / SDK] --> P
  UI --> L
```

## Install and reproduce

Python 3.11 or 3.12 on Windows or Ubuntu. From this development branch:

```sh
python -m pip install .
aetherexperiment doctor
aetherexperiment evaluators
aetherexperiment serve ./research
```

Open the loopback address printed by the server, choose a gallery example, preview and freeze it, then run. Use the analysis and response-chart controls to inspect accepted and missing trials. Run `aetherexperiment --help` for CLI operations. Offline installation uses a previously acquired local wheelhouse; no network is needed for runtime.

Grid/OAT, factorial/blocked, independent sampling and randomized LHS/Sobol are admitted. Failure outcomes stay in the ledger. Attempts are not replicates. IID confidence intervals are not attached to deterministic grids or individual QMC observations. Trusted evaluator registration is developer code, not an arbitrary project code-execution feature.

MIT for original source; see [third-party notices](THIRD_PARTY_NOTICES.md).

## Research lifecycle

- Use `aetherexperiment plan PLAN --out frozen.json`, `aetherexperiment run PROJECT frozen.json --workers 2`, and `aetherexperiment results PROJECT CAMPAIGN` for a reproducible CLI workflow.
- `export` produces canonical JSON, typed CSV with schema, display CSV, scientific figures, self-contained HTML and a SHA-256 file manifest.
- `bundle`, `verify`, and `replay` distinguish structural verification, trusted evaluator compatibility, and actual fresh replay. Replay provenance is recorded in the destination project. Hashes alone do not authenticate the author.
- `backup` and `restore` write fresh verified project directories. Never overwrite an existing destination.
- Grid heatmaps mask incomplete cells; paired and independent intervals are conditional on declared analysis eligibility. Comparison between separate campaigns is descriptive unless a valid matched design is defined within a campaign.

[All 19 CLI examples — actual register](docs/evidence/final/gallery-cli.json) · [License inventory](docs/evidence/final/license-inventory.json) · [Source audit](docs/evidence/final/source-audit.json)

### Qualification boundaries
- Tested on native Windows Server 2022 and Ubuntu 24.04, Python 3.11 and 3.12. Offline validation uses Python socket/DNS guard and browser request routing, not OS-level isolation.
- Browser downloads are bounded to 64 MiB; use CLI for larger reports. SDK evaluators are trusted local code, not sandboxed. The project is distributed under MIT; the wheel contains the license, though the editable package metadata did not declare a license field in the recorded inventory.
- Benchmarks are measured on the recorded hosted runner, not guaranteed performance on every machine. G–L enhancements remain outside this release.
