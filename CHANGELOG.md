# Changelog

## 2026.12.17.post29 — 2026-12-23 — Public preprint release (v2026.12.23)

First public GitHub and Zenodo release of GNN Life, covering the cumulative Post21–Post29 evidence base and the 47-page Post29 manuscript.

- **Post27–Post29 studies.** Adds measured body measures (40/40 contexts; 112,460 rows; 220 models), urinary leakage/kidney interview (29/32; 63,492; 117), oscillometric blood pressure (40/40; 116,840; 210), depressive symptoms (47/48; 127,727; 305), serum lipids (60/60; 122,090; 264) and alcohol use (36/36; 65,628; 180).
- **Cumulative registry.** 8,137 held-out outcome contexts across 141,189 variables, 2,229 strict GNN programs and 35,718 native Julia/RxInfer models (71,436 calls; 291 programs across 45 studies replayed). Post21–Post28 archives and qualifications are preserved byte-for-byte inside the Post29 archive.
- **Manuscript scholarship and visualizations.** Adds 11 primary-source references (PHQ-9, 2017 ACC/AHA blood-pressure guideline, Friedewald/Martin-Hopkins/NIH LDL equations, six NHANES codebooks; 58 bibliography entries total), formal results on donor shrinkage, evidence-ledger conservation, bounded-shift risk/ranking stability and a reporting-obligation corollary, a new Post27–Post29 synthesis figure, a new studies table, an 8-study hierarchical-borrowing supplement, and an updated 47-page PDF with cover and graphical abstract.
- **Verification.** Post29 archive `gnn-life-rxinfer-2026.12.17.post29.zip` has 7,042 members and SHA-256 `1dacc2625d0850c7c05755f1f6006572e956f89d36f8d58f608f4e7b7f0324bd`; clean-extraction `SHA256SUMS` and `post29/verify.py` reproduce the qualification byte-identically; native replay and standalone wheels pass. Manuscript build has 0 overfull, 0 underfull and 0 undefined warnings; vector PDFs are pinned with `SOURCE_DATE_EPOCH=1797984000`.
- **Publication.** Public repositories for the main project and two domain packages; Zenodo DOI [10.5281/zenodo.25578807](https://doi.org/10.5281/zenodo.25578807); verified archive attached to GitHub release `v2026.12.23` and the Zenodo record.
- **Scope preserved.** No raw participant-level records are published. Negative results remain explicit: 8 of 28 kidney, 6 of 88 medical-condition, 3 of 32 urinary-leakage and 1 of 48 depression contexts retain insufficient-support dispositions; 9 of 933 FHIR targets remain upstream-blocked.
