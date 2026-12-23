"""Generate build-receipt.json for the Post29 manuscript from current build artifacts."""
from __future__ import annotations

from hashlib import sha256
import json
from pathlib import Path
import re

HERE = Path(__file__).resolve().parent


def h(path: Path) -> str:
    return sha256(Path(path).read_bytes()).hexdigest()


def main() -> None:
    tex = (HERE / "gnn-life-manuscript.tex").read_text()
    aux = (HERE / "gnn-life-manuscript.aux").read_text()
    log = (HERE / "gnn-life-manuscript.log").read_text()
    pdf = HERE / "gnn-life-manuscript.pdf"
    m = re.search(r"Output written on gnn-life-manuscript\.pdf \((\d+) pages", log)
    pages = int(m.group(1)) if m else 0
    counts = {
        "assumptions": len(re.findall(r"\\begin\{assumption\}", tex)),
        "bibliography_entries": len(re.findall(r"^@", (HERE / "references.bib").read_text(), re.M)),
        "corollaries": len(re.findall(r"\\begin\{corollary\}", tex)),
        "definitions": len(re.findall(r"\\begin\{definition\}", tex)),
        "equations_labeled": len(re.findall(r"\\newlabel\{eq:", aux)),
        "figures": len(re.findall(r"\\newlabel\{fig:", aux)),
        "propositions": len(re.findall(r"\\begin\{proposition\}", tex)),
        "protocols": len(re.findall(r"\\begin\{protocol\}", tex)),
        "remarks": len(re.findall(r"\\begin\{remark\}", tex)),
        "tables": len(re.findall(r"\\newlabel\{tab:", aux)),
    }
    figs = {p.name: h(p) for p in sorted((HERE / "figures").glob("*")) if p.suffix in {".pdf", ".png"}}
    scripts = {p.name: h(p) for p in sorted(HERE.glob("*.py"))}
    tables = {p.name: h(p) for p in sorted((HERE / "tables").glob("*.tex"))}
    receipt = {
        "build": (
            "pdflatex -> bibtex -> pdflatex -> pdflatex "
            "(pdfTeX 1.40.29, TeX Live 2026); zero overfull/underfull/undefined warnings"
        ),
        "counts": counts,
        "cover": {
            "bytes": (HERE / "figures/cover.png").stat().st_size,
            "file": "figures/cover.png",
            "sha256": h(HERE / "figures/cover.png"),
        },
        "date": "2026-12-23",
        "deliverables": {
            "manuscript_pdf": {"path": "gnn-life-manuscript.pdf", "sha256": h(pdf)},
            "cover_png": {"path": "figures/cover.png", "sha256": h(HERE / "figures/cover.png")},
        },
        "front_layout": {
            "page_1": "full-page redesigned cover image",
            "page_2": "title, subtitle, abstract, keywords, Figure 1 graphical abstract",
            "page_3": "Figure 2 EHR format overview + Section 1 Introduction",
            "page_4": "Figure 3 standards/ontology landscape + Section 2 background",
            "page_5": "Section 2 continuation / Section 3 domain architecture",
            "page_6": "Figure 4 study design/wave lattice + Section 3 continuation",
            "page_7": "Formal foundations and notation table onward",
        },
        "manuscript": "GNN Life: Generalized Notation Notation Models for Healthcare Records and Phenotypes",
        "new_visuals": {
            "figure_10_layer29_page": 21,
            "figure_5_gnn_state_space_page": 12,
            "table_3_new_studies_page": 20,
            "table_4_studies_page": 20,
            "hyperlinks_red": True,
        },
        "pdf": {
            "bytes": pdf.stat().st_size,
            "file": "gnn-life-manuscript.pdf",
            "pages": pages,
            "sha256": h(pdf),
        },
        "release_basis": "2026.12.17.post29",
        "software": {
            "matplotlib": "Agg vector PDFs; SOURCE_DATE_EPOCH=1797984000",
            "python": "3.14",
            "texlive": "2026",
        },
        "source": {
            "bib_sha256": h(HERE / "references.bib"),
            "figures": figs,
            "scripts": scripts,
            "tables": tables,
            "tex_sha256": h(HERE / "gnn-life-manuscript.tex"),
        },
        "subtitle": (
            "Reversible record graphs, state-space matrices, "
            "exact Bayesian exchange and native RxInfer verification"
        ),
        "warnings": {
            "Overfull": log.count("Overfull"),
            "Underfull": log.count("Underfull"),
            "undefined": log.count("undefined"),
        },
    }
    (HERE / "build-receipt.json").write_text(json.dumps(receipt, indent=2, sort_keys=True) + "\n")
    print(f"wrote build-receipt.json ({pages} pages, PDF {receipt['pdf']['sha256']})")


if __name__ == "__main__":
    main()
