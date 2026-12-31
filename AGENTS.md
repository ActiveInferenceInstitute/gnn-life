# gnn-life

Use `main` for integration. This repository holds the GNN Life manuscript, its aggregate evidence
and a copy of the two domain packages. Open a focused branch for changes and run the package checks
on Python 3.14 and 3.15 (they need only the standard library):

```sh
(cd work/gnn-domain-life-healthcare-record && PYTHON=python3.14 sh run.sh check)
(cd work/gnn-domain-life-phenotype && PYTHON=python3.14 sh run.sh check)
```

Tests that need Julia are skipped when it is not on `PATH`, so say so when you report a result.
After changing a manuscript or repository script, check that every script still parses:

```sh
python3.14 -c 'import ast, pathlib; [ast.parse(p.read_text(encoding="utf-8"), str(p)) for d in ("work/post26-manuscript", "scripts") for p in pathlib.Path(d).glob("*.py")]'
```

Commit no participant-level NHANES or MIMIC-IV rows, only public aggregates, receipts and synthetic
examples. Preserve the Post21–Post29 qualification and verification files in `outputs/`; new
evidence starts a new numbered layer. The manuscript PDF, figures, tables and
`work/post26-manuscript/build-receipt.json` belong together: rebuild them with the steps in
[`README.md`](README.md#reproduce-the-manuscript), which need the archive attached to the GitHub
release, and never edit them by hand. The packages are also published as
`gnn-domain-life-healthcare-record` and `gnn-domain-life-phenotype`, so name any change that has to
be made in both places. The next steps recorded for the study are in
[`outputs/gnn-life-handoff-post29.md`](outputs/gnn-life-handoff-post29.md).
