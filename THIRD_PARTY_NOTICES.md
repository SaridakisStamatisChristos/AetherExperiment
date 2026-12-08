# Third-party notices
Runtime dependencies, installed independently from their publishers:
- NumPy 2.2.6 — BSD-3-Clause; https://github.com/numpy/numpy
- SciPy 1.15.3 — BSD-3-Clause; https://github.com/scipy/scipy
- Pydantic 2.11.7 — MIT; https://github.com/pydantic/pydantic
- Matplotlib 3.10.3 — Matplotlib license (PSF-derived); https://github.com/matplotlib/matplotlib
- Python standard library (including SQLite) — Python and component notices.
Test tools: pytest 8.4.1 (MIT), build 1.2.2.post1 (MIT), Playwright 1.52.0 (Apache-2.0) and Chromium (component licenses). Transitive dependencies and native wheel components retain their own licenses. No third-party source is vendored; wheelhouse redistribution requires retaining each wheel's notices. CI environment manifests record resolved packages. The MIT file applies to original project source only; no independent legal ownership audit is claimed.

## Redistribution boundary
The project wheel includes original Python, HTML/CSS/JS and gallery JSON, not the acquired dependency wheels or Chromium binaries. Runtime and build/test packages are acquired independently. If distributing an offline wheelhouse, redistribute original wheel archives intact with their embedded license files and accompanying notices; audit exact resolved wheel metadata before any separate redistribution. Chromium remains a separately acquired test dependency, not part of this package. This is a technical inventory and redistribution review, not legal clearance.
