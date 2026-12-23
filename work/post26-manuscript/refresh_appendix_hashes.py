"""Regenerate tables/appendix_hashes.tex from current artifacts and figures."""
from pathlib import Path
from hashlib import sha256
import json

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
OUT = ROOT / "outputs"
FIG = HERE / "figures"

def h(p):
    return sha256(Path(p).read_bytes()).hexdigest()

lines = ["Post29 release artifacts (SHA-256)", ""]
v = json.loads((OUT / "gnn-life-verification-post29.json").read_bytes())
for name, hx in sorted(v["exact_artifacts"].items()):
    lines.append(hx)
    lines.append("  " + name)
for name in ["gnn-life-verification-post29.json", "gnn-life-handoff-post29.json", "gnn-life-handoff-post29.md"]:
    lines.append(h(OUT / name))
    lines.append("  " + name)

lines += ["", "Cumulative lineage (Post21-Post29 archives)", ""]
for n in range(21, 30):
    vv = json.loads((OUT / f"gnn-life-verification-post{n}.json").read_bytes())
    zipn = f"gnn-life-rxinfer-2026.12.17.post{n}.zip"
    lines.append(vv["exact_artifacts"][zipn])
    lines.append("  " + zipn)
    lines.append(h(OUT / f"gnn-life-qualification-post{n}.json"))
    lines.append(f"  gnn-life-qualification-post{n}.json")

lines += ["", "Manuscript sources and generated tables", ""]
for p in sorted([HERE / "gnn-life-manuscript.tex", HERE / "references.bib",
                 *(HERE.glob("*.py")), *(HERE / "tables").glob("*.tex")]):
    if p.is_file() and p.name != "appendix_hashes.tex":
        lines.append(h(p)); lines.append("  " + p.name)

lines += ["", "Manuscript figures", ""]
for p in sorted(FIG.glob("*")):
    if p.suffix in {".pdf", ".png"}:
        lines.append(h(p))
        lines.append("  figures/" + p.name)

(HERE / "tables" / "appendix_hashes.tex").write_text(
    "{\\footnotesize\n\\begin{verbatim}\n" + "\n".join(lines) + "\n\\end{verbatim}\n}\n"
)
print(f"wrote appendix_hashes.tex with {len(lines)} lines")
