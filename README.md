# AetherExperiment

Local-first experimental design and reproducible research workstation. CPU-only, no mandatory service, account, GPU or other Aether repository.

**Development branch — qualification in progress.** See [requirements](docs/REQUIREMENTS.md), [checkpoint](CHECKPOINT.md), and [master specification](docs/MASTER_HANDOFF_V1.md).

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
