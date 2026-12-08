# Observed scoped CI
- 4c33c4aa838d2654e7e3d7f0178438dd6ac8fc5c, Ubuntu Python 3.12.16, run [48028212232](https://github.com/SaridakisStamatisChristos/AetherExperiment/actions/runs/48028212232), job 147346179524: wheel build/install, 13 passed in 0.24s, doctor and registry commands success. Dependency versions match direct pins. No native Windows qualification.
- be89a9ee2c8769a8f6eab3d95155fbb0c26ad74d, run [48028646952](https://github.com/SaridakisStamatisChristos/AetherExperiment/actions/runs/48028646952), job 147347660658: wheel build/install and 17 passed in 0.76s, doctor/registry success. Aggregate green does not close package gates.
- Review identified schedule randomization in scientific identity; repaired by separating design and order digests, added regression. New revision not yet observed.
- Handoff blob 3fea3028a0475164d03e90e7b1162ba9df0f0395 matches uploaded original via git hash-object.

- 43bcf4c3845ec547b4c172cc50f3a8019095de63, run [48029045967](https://github.com/SaridakisStamatisChristos/AetherExperiment/actions/runs/48029045967), job 147349012079: 20 passed in 0.68s; identity, constraints and backup tests passed. No full matrix.

- f651100e4a4a143c99ff7a0435a55d7799813c63, run [48029286589](https://github.com/SaridakisStamatisChristos/AetherExperiment/actions/runs/48029286589), job 147349818847: 24 passed in 4.08s, actual spawn, timeout and retry fixtures. Subsequent scheduler changes need requalification.

- b09cb12338188e07a93e3f32bb0edb00f55bed52, run [48029732598](https://github.com/SaridakisStamatisChristos/AetherExperiment/actions/runs/48029732598), job 147351350516: 32 passed in 6.15s, analytic factorial/block, paired, Sobol and missing-outcome tests. No full matrix.

- a90f833220c4784b6c2a7d1e706a09ba7ad2224b, run [48030153595](https://github.com/SaridakisStamatisChristos/AetherExperiment/actions/runs/48030153595), job 147352786900: 33 passed in 6.06s, atomic worker envelope and trajectory suite.
- f46104ae471da2708c2c4e3567ceb37cf40f873a, run [48030701144](https://github.com/SaridakisStamatisChristos/AetherExperiment/actions/runs/48030701144), job 147354653410: 35 passed in 9.31s; gallery and HTTP security tests, not native browser qualification.

- c67783a23734b861748aa2941932ef26934d8966, run [48031198859](https://github.com/SaridakisStamatisChristos/AetherExperiment/actions/runs/48031198859), job 147356348498: 40 passed, 15 warnings in 12.69s; report, replay and hostile ZIP fixtures. No full matrix.

- `d19775423507371816cde678fc24728d5b1ebeec` — [48032145354](https://github.com/SaridakisStamatisChristos/AetherExperiment/actions/runs/48032145354), job 147359602889, Ubuntu Python 3.12: 43 passed, 15 warnings in 16.27s.

- `d7c5459cbfcb14d82c7e9d5bbd646f6ea304f547`: [48032729244](https://github.com/SaridakisStamatisChristos/AetherExperiment/actions/runs/48032729244) 44 passed.
- `e7e0a6e70cba4fe8304b9eeec6c7e75fdfe1ef37`: [48033018745](https://github.com/SaridakisStamatisChristos/AetherExperiment/actions/runs/48033018745) 44 passed; separate browser acquisition failed on Ubuntu 26.04.
- `e170ebee20be8d55ce890a04cc30891d6fa7701f`: [48033214907](https://github.com/SaridakisStamatisChristos/AetherExperiment/actions/runs/48033214907) 44 passed; separate browser acquisition failed on Ubuntu 26.04.
- `03bcaa4e4372e39eeb5e03478a81b6a869b4b157`: [48033398713](https://github.com/SaridakisStamatisChristos/AetherExperiment/actions/runs/48033398713) 44 passed on Ubuntu 24.04; [48033398737](https://github.com/SaridakisStamatisChristos/AetherExperiment/actions/runs/48033398737) native browser step passed, benchmark pending as of recording.
- `4d952fee4908c1cbd6eefc7ba150a469cb24d9ba`: [48033651168](https://github.com/SaridakisStamatisChristos/AetherExperiment/actions/runs/48033651168) 50 passed, 15 warnings, 15.26s.

- `f9f81aa52771e2a76a5cfbc17608b8f133d02a04` — [48037541307](https://github.com/SaridakisStamatisChristos/AetherExperiment/actions/runs/48037541307): 62 passed, 15 warnings, 14.69s; native [48037541284](https://github.com/SaridakisStamatisChristos/AetherExperiment/actions/runs/48037541284): four browser failures, 62 non-browser tests passed per target.

- d5381bc2e199076889e6c49727e16c55d140d22c — run 48046481546, 70 passed, 15 warnings, 34.04s; A3–A5 exact evidence retained.
- 0e9fdd89ac403b308eaa9e44af84c7b9eab92c24 — run 48046853855, 75 passed, 15 warnings, 48.40s; B1–B5 exact evidence retained.

- f55564b49aa37b5e234a89476f0835d2f7fc3d8d — 48047566223, 80 passed; native execution and stress 48047566438 passed.
- f919cbd67831a3720de6d494e43ac30229cbd7ae — 48048122265, 85 passed, 15 warnings, 71.80s; C4 corrected oversize evidence, D1–D5 numerical oracles.
