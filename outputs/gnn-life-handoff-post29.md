# GNN Life continuation for Post30

Verified source archive [gnn-life-rxinfer-2026.12.17.post29.zip](gnn-life-rxinfer-2026.12.17.post29.zip)

    SHA-256 1dacc2625d0850c7c05755f1f6006572e956f89d36f8d58f608f4e7b7f0324bd

[Machine-readable handoff](gnn-life-handoff-post29.json) · [Qualification](gnn-life-qualification-post29.json) · [Verification receipt](gnn-life-verification-post29.json)

Exact FHIR remains **924 of 933** (`4.0.1` / `5.0.0`), with **4 unaltered official `5.4.1` successor edition qualifications** (`hl7.fhir.uv.extensions.r4#5.4.1` + `hl7.fhir.uv.extensions.r5#5.4.1`, zero synthetic wrappers) and both mass/direct-LDL and molar/calculated-LDL lipid diagnostic branches preserved from Post21. Post29 adds a held-out NHANES serum-lipid and lipoprotein clinical study (**60** evaluated contexts, **122,090** held-out rows) and an alcohol-use and heavy-drinking interview phenotype study (**36** evaluated contexts, **65,628** held-out rows), both 2017–March 2020 -> August 2021–August 2023. The registry holds **8,137** held-out outcome contexts. The clean extraction verified **7,042** payload members and **35,718** native conjugate fit–prediction pairs.

Start from the verified Post29 release and accompanying machine-readable handoff. Post29 preserves the verified Post28/Post27/Post26/Post25/Post24/Post23/Post22/Post21 basis: historical exact FHIR remains **924 of 933** (`4.0.1` / `5.0.0`), with **4 unaltered official `5.4.1` successor edition qualifications** across R4 and R5 (zero synthetic wrappers) and complete R4/R5 diagnostic branches for both mass/direct-LDL and molar/calculated-LDL lipid panels. Post29 adds the held-out NHANES serum-lipid/lipoprotein clinical study (**60 of 60** evaluated contexts across **17** fields) and the alcohol-use/heavy-drinking interview phenotype study (**36 of 36** evaluated contexts across **11** `ALQ` fields), both 2017–March 2020 -> August 2021–August 2023. Use a new numbered layer (`Post30`) and preserve Post29 release inputs.

## Key references

- [Post29 lipid clinical study](../work/post29/clinical_lipids.md)
- [Post29 alcohol phenotype study](../work/post29/phenotype_alcohol.md)
- [Cumulative registry summary](../work/post29/public/registry/summary.json)
- [Post28 blood-pressure study](../work/post28/clinical_blood_pressure.md)
- [Post28 depression phenotype study](../work/post28/phenotype_depression.md)
- [Post27 body-measures study](../work/post27/clinical_body_measures.md)
- [Post26 kidney albuminuria study](../work/post26/clinical_kidney_albuminuria.md)
- [Post21 profile evidence](../work/profiles/post21-evidence/README.md) · [Per-target notes](../work/profiles/post21-evidence/NEXT.md)

All nine remaining historical exact FHIR blockers still require upstream publisher or terminology releases (`4.0.1` errata/ValueSet, `cqf-cdsHooksEndpoint` context update, published lipid displays, R5 `batch-bundle` literal, R5 `history-bundle` PATCH discriminator, R5 `subscription-notification-bundle` slice path).

## Replay sequence

```sh
shasum -a 256 -c SHA256SUMS
export JULIA_PKG_OFFLINE=true JULIA_LOAD_PATH=@:@stdlib OPENBLAS_NUM_THREADS=1 JULIA_NUM_THREADS=1
python3.14 -B post29/verify.py --scratch "$LIFE_SCRATCH"
python3.14 -B post29/native_smoke.py --scratch "$LIFE_SCRATCH"
sh post29/smoke_wheels.sh "$LIFE_SCRATCH" "$PWD"
```
