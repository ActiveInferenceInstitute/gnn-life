# GNN Life: Generalized Notation Notation Models for Healthcare Records and Phenotypes

[Read the paper](work/post26-manuscript/gnn-life-manuscript.pdf) · [Manuscript source](work/post26-manuscript/gnn-life-manuscript.tex) · [Post29 archive](https://github.com/ActiveInferenceInstitute/gnn-life/releases/tag/v2026.12.23) · [Verification summary](outputs/gnn-life-handoff-post29.md) · [Hypertext evidence atlas](outputs/gnn-life-coverage-post29.html)

Daniel Ari Friedman · Active Inference Institute · [daniel@activeinference.institute](mailto:daniel@activeinference.institute) · ORCID [0000-0001-6232-9096](https://orcid.org/0000-0001-6232-9096)

**Preprint** · [DOI 10.5281/zenodo.25578807](https://doi.org/10.5281/zenodo.25578807) · [Zenodo record](https://zenodo.org/records/25578807) · [alphaXiv AI Track discussion](https://www.alphaxiv.org/abs/2612.gnn-life-healthcare-records-phenotypes) · Release basis `2026.12.17.post29` · Source release `v2026.12.23` · [Domain package: healthcare record](https://github.com/ActiveInferenceInstitute/gnn-domain-life-healthcare-record) · [Domain package: phenotype](https://github.com/ActiveInferenceInstitute/gnn-domain-life-phenotype)

## What this is

GNN Life is a dual-domain Generalized Notation Notation (GNN) architecture for healthcare-record standards and phenotype ontologies. GNN here means *Generalized Notation Notation*, the machine-parsable Markdown language for probabilistic state-space models, not graph neural networks.

The cumulative evidence base spans nine releases (Post21–Post29) on participant-disjoint NHANES waves. The registry holds **8,137** held-out outcome contexts across **141,189** variables, **2,229** strict GNN programs and **35,718** native Julia/RxInfer models replayed with identical receipts.

Post21–Post26 establish trace-metal, fitness, smoking, weight, spirometry, medical-condition, kidney and sleep calibration. Post27–Post29 add six independent studies:

| Release | Study | Evaluated/candidate contexts | Held-out rows | Native models |
| --- | --- | ---: | ---: | ---: |
| Post27 | Measured body measures and anthropometry | 40/40 | 112,460 | 220 |
| Post27 | Urinary leakage and kidney-condition interview | 29/32 | 63,492 | 117 |
| Post28 | Oscillometric blood pressure and pulse | 40/40 | 116,840 | 210 |
| Post28 | Depressive symptoms and functional impact | 47/48 | 127,727 | 305 |
| Post29 | Serum lipids and lipoprotein panel | 60/60 | 122,090 | 264 |
| Post29 | Alcohol use and heavy drinking | 36/36 | 65,628 | 180 |

Exact FHIR qualification remains **924 of 933** targets for R4 4.0.1 / R5 5.0.0, plus four official 5.4.1 successors and twelve molar LDL diagnostic pairs; nine targets are upstream-blocked. Field-compiler replay covers 28,239 fields (158,614 cases; maximum error 2.0 × 10⁻¹²); MIMIC-IV and temporal replays add a conformant `Bundle|4.0.1` timeline, 42 encounter queries and 492 temporal queries. No raw participant-level records are included.

## What is in this repository

| Path | Contents |
| --- | --- |
| `work/post26-manuscript/` | 47-page manuscript source, bibliography, vector figures, generated tables, figure scripts, built PDF, cover and build receipt |
| `work/gnn-domain-life-healthcare-record/` | FHIR R4/R5 field catalogs, reversible record indexing, reference audit, longitudinal inference, openEHR RM JSON index and OMOP PERSON projection |
| `work/gnn-domain-life-phenotype/` | Human, fly, ant and bee GNN models, OBO/OBO Graphs JSON/OWL RDF/XML indexes, Phenopackets v2 replay and shared-quality comparison |
| `outputs/` | Post21–Post29 qualification and verification JSON, Post29 handoff, hypertext evidence atlas, manuscript copies and build receipt |
| `work/post26/`–`work/post29/` | Public aggregate study summaries used by the figure and table scripts |
| `scripts/` | Helpers to populate manuscript inputs from the verified archive and regenerate the paper |

The 164 MB verified archive `gnn-life-rxinfer-2026.12.17.post29.zip` (7,042 members; SHA-256 `1dacc2625d0850c7c05755f1f6006572e956f89d36f8d58f608f4e7b7f0324bd`) is attached to the [v2026.12.23 GitHub release](https://github.com/ActiveInferenceInstitute/gnn-life/releases/tag/v2026.12.23) and the [Zenodo record](https://doi.org/10.5281/zenodo.25578807), not committed to Git.

## Verify the archive

From a clean extraction of the Post29 archive:

```sh
shasum -a 256 -c SHA256SUMS
export JULIA_PKG_OFFLINE=true JULIA_LOAD_PATH=@:@stdlib \
       OPENBLAS_NUM_THREADS=1 JULIA_NUM_THREADS=1
python3.14 -B post29/verify.py --scratch "$LIFE_SCRATCH"
python3.14 -B post29/native_smoke.py --scratch "$LIFE_SCRATCH"
sh post29/smoke_wheels.sh "$LIFE_SCRATCH" "$PWD"
```

The archive's `post29/verify.py` reproduces the qualification JSON byte-identically and replays native conjugate programs and standalone wheels. Native replay requires Julia 1.13.4 with RxInfer.jl 6.1.0 in an offline depot; `LIFE_SCRATCH` is a scratch directory outside the extracted archive.

## Reproduce the manuscript

Install Python 3.14 with `matplotlib` and `numpy`, and TeX Live 2026 with `pdflatex` and `bibtex`. From the repository root:

```sh
python3.14 scripts/prepare_manuscript_inputs.py \
  --archive /path/to/gnn-life-rxinfer-2026.12.17.post29.zip
sh scripts/regenerate_manuscript.sh --skip-prepare
```

The prepare step extracts the 2,230 archive-only `.gnn.md` records into `work/_archive_gnn/` (the remaining 19 model records are tracked here), so the corpus census and matrix figures regenerate from the same 2,249 records. The regeneration step sets `SOURCE_DATE_EPOCH=1797984000` for deterministic vector PDFs and runs, in order:

```sh
python3.14 make_assets.py
python3.14 make_extra_assets.py
python3.14 make_front_figures.py
python3.14 make_gnn_matrix_figures.py
python3.14 make_post29_figures.py
python3.14 make_atlas_figures.py
python3.14 refresh_appendix_hashes.py
pdflatex gnn-life-manuscript && bibtex gnn-life-manuscript
pdflatex gnn-life-manuscript && pdflatex gnn-life-manuscript
python3.14 make_build_receipt.py
```

The build receipt `work/post26-manuscript/build-receipt.json` records the expected PDF digest, figure/table/script digests and warning counts (0 overfull, 0 underfull, 0 undefined).

## Domain package checks

```sh
cd work/gnn-domain-life-healthcare-record && PYTHON=python3.14 sh run.sh check
cd ../gnn-domain-life-phenotype && PYTHON=python3.14 sh run.sh check
```

The healthcare-record package passes 31 tests and the phenotype package passes 24 tests under Python 3.14.

## Data, privacy and responsible use

All published files are public-use aggregate or synthetic. No raw participant-level NHANES or MIMIC-IV rows are included in the repository, archive, figures or tables. Survey data remain in local scratch; only aggregate sufficient statistics, model parameters, receipts and synthetic examples are published. Empirical estimates are conditional predictive associations on observational waves, not causal effects or clinical decision rules. PHQ-9 items are a screening instrument rather than a diagnosis; alcohol and urinary outcomes are self-report; blood-pressure endpoints require complete three-reading oscillometric triplets; lipid endpoints use either MEC or fasting-subsample weights. See the manuscript's limitations section for full caveats.

## Citation

```bibtex
@misc{friedman2026gnnlife,
  author       = {Friedman, Daniel Ari},
  title        = {GNN Life: Generalized Notation Notation Models for Healthcare Records and Phenotypes},
  year         = {2026},
  version      = {2026.12.17.post29},
  publisher    = {Zenodo},
  doi          = {10.5281/zenodo.25578807},
  url          = {https://doi.org/10.5281/zenodo.25578807}
}
```

See [`CITATION.cff`](CITATION.cff) for the machine-readable record.

## License

Code in the domain packages and repository scripts is licensed under the Apache License 2.0. The manuscript, figures, aggregate evidence and documentation are licensed under Creative Commons Attribution 4.0 International (CC BY 4.0). FHIR catalog notices and third-party source attributions are retained in `NOTICE` and the domain package notices.
