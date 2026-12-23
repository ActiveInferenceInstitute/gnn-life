#!/bin/sh
# Regenerate all manuscript figures, tables, appendix hashes and the PDF.
# Usage:
#   sh scripts/regenerate_manuscript.sh [--archive /path/to/post29.zip] [--skip-prepare]
set -eu
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
PY="${PYTHON:-python3.14}"
ARCHIVE=""
SKIP_PREPARE=0
while [ $# -gt 0 ]; do
  case "$1" in
    --archive) ARCHIVE="$2"; shift 2 ;;
    --skip-prepare) SKIP_PREPARE=1; shift ;;
    *) printf '%s\n' "unknown argument: $1" >&2; exit 2 ;;
  esac
done
if [ "$SKIP_PREPARE" -eq 0 ]; then
  if [ -n "$ARCHIVE" ]; then
    "$PY" "$ROOT/scripts/prepare_manuscript_inputs.py" --archive "$ARCHIVE"
  else
    "$PY" "$ROOT/scripts/prepare_manuscript_inputs.py"
  fi
fi
export SOURCE_DATE_EPOCH="${SOURCE_DATE_EPOCH:-1797984000}"
cd "$ROOT/work/post26-manuscript"
"$PY" make_assets.py
"$PY" make_extra_assets.py
"$PY" make_front_figures.py
"$PY" make_gnn_matrix_figures.py
"$PY" make_post29_figures.py
"$PY" make_atlas_figures.py
"$PY" refresh_appendix_hashes.py
PATH="/Library/TeX/texbin:$PATH"
export PATH
pdflatex -interaction=nonstopmode -halt-on-error gnn-life-manuscript.tex
bibtex gnn-life-manuscript
pdflatex -interaction=nonstopmode -halt-on-error gnn-life-manuscript.tex
pdflatex -interaction=nonstopmode -halt-on-error gnn-life-manuscript.tex
"$PY" make_build_receipt.py
printf '%s\n' "regenerated: $ROOT/work/post26-manuscript/gnn-life-manuscript.pdf"
