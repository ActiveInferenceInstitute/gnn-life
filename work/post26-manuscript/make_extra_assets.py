"""Generate cover, graphical abstract, conceptual diagrams and additional analysis figures/tables."""

from collections import defaultdict
from hashlib import sha256
import json
from pathlib import Path
import random

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch, Rectangle, Circle, Polygon, RegularPolygon
from matplotlib.lines import Line2D
import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
OUTPUTS = ROOT / "outputs"
WORK = ROOT / "work"
FIG = HERE / "figures"
TAB = HERE / "tables"
FIG.mkdir(exist_ok=True)
TAB.mkdir(exist_ok=True)

NAVY = "#1f3a5f"
DARK = "#0a1f33"
TEAL = "#2a8a73"
MINT = "#9ed7c6"
AMBER = "#c7832b"
GOLD = "#e4b363"
RED = "#a84a4a"
GRAY = "#7a8b88"
LIGHT = "#e6f2ed"
INK = "#1c2e2b"

plt.rcParams.update({
    "font.family": "DejaVu Sans",
    "font.size": 7.6,
    "axes.titlesize": 8.6,
    "axes.labelsize": 7.6,
    "xtick.labelsize": 6.8,
    "ytick.labelsize": 6.8,
    "legend.fontsize": 6.8,
    "axes.spines.top": False,
    "axes.spines.right": False,
    "axes.edgecolor": "#516661",
    "pdf.fonttype": 42,
    "savefig.bbox": "tight",
    "savefig.pad_inches": 0.03,
})


def read(p):
    return json.loads(Path(p).read_bytes())

def fnum(x):
    return f"{x:,}" if isinstance(x, int) else f"{x:,.0f}"


q = read(OUTPUTS / "gnn-life-qualification-post29.json")
v = read(OUTPUTS / "gnn-life-verification-post29.json")
h = read(OUTPUTS / "gnn-life-handoff-post29.json")
kid = read(WORK / "post26/public/clinical/summary.json")
slp = read(WORK / "post26/public/phenotype/summary.json")
kid_var = read(WORK / "post26/public/clinical/variable-status.json")
slp_var = read(WORK / "post26/public/phenotype/variable-status.json")


def box(ax, x, y, w, h, fc="#ffffff", ec="#b9d6ce", lw=1.0, rad=0.018, alpha=1.0, z=2, ls="-"):
    p = FancyBboxPatch((x, y), w, h, boxstyle=f"round,pad=0.004,rounding_size={rad}",
                       linewidth=lw, edgecolor=ec, facecolor=fc, alpha=alpha, zorder=z, linestyle=ls)
    ax.add_patch(p)
    return p


def arrow(ax, x1, y1, x2, y2, color=TEAL, lw=1.4, style="-|>", rad=0.0, z=3, alpha=1.0, ls="-"):
    arr = FancyArrowPatch((x1, y1), (x2, y2), arrowstyle=style, mutation_scale=9,
                          linewidth=lw, color=color, connectionstyle=f"arc3,rad={rad}",
                          zorder=z, alpha=alpha, linestyle=ls)
    ax.add_patch(arr)


# ===================================================================== COVER
fig = plt.figure(figsize=(8.5, 11.0), dpi=200)
ax = fig.add_axes([0, 0, 1, 1])
ax.set_xlim(0, 1)
ax.set_ylim(0, 1)
ax.axis("off")

# vertical gradient background
grad = np.linspace(0, 1, 512).reshape(-1, 1)
from matplotlib.colors import LinearSegmentedColormap
cmap = LinearSegmentedColormap.from_list("coverbg", ["#061522", "#0b2438", "#10394f"])
ax.imshow(grad, extent=[0, 1, 0, 1], aspect="auto", cmap=cmap, origin="lower", zorder=0)

# subtle constellation background
rng = random.Random(2612)
pts = [(rng.uniform(0.02, 0.98), rng.uniform(0.52, 0.98)) for _ in range(46)]
for i, (x, y) in enumerate(pts):
    ax.add_patch(Circle((x, y), rng.uniform(0.0012, 0.0030), color="#7fc7b5",
                        alpha=rng.uniform(0.10, 0.32), lw=0, zorder=1))
for i in range(0, len(pts) - 1, 3):
    if abs(pts[i][0] - pts[i+1][0]) < 0.22:
        ax.plot([pts[i][0], pts[i+1][0]], [pts[i][1], pts[i+1][1]], color="#7fc7b5",
                alpha=0.10, lw=0.5, zorder=1)

# motif cards
card_y, card_h = 0.565, 0.315
# left FHIR card
box(ax, 0.055, card_y, 0.285, card_h, fc="#0d2b40", ec="#2a8a73", lw=1.4, alpha=0.96, z=3)
ax.text(0.072, card_y + card_h - 0.035, "FHIR record graph", color="#9ed7c6", fontsize=12.5, fontweight="bold", zorder=5)
ax.text(0.072, card_y + card_h - 0.066, "R4 4.0.1  ·  12,927 elements     R5 5.0.0  ·  15,312 elements",
        color="#c8e3db", fontsize=6.6, zorder=5)
# draw a small occurrence tree
nodes = {
    "Observation": (0.095, 0.735),
    "status": (0.195, 0.795), "code": (0.195, 0.735), "value[x]": (0.195, 0.675),
    "LOINC": (0.282, 0.735), "Quantity": (0.282, 0.675),
}
for a, b in [("Observation", "status"), ("Observation", "code"), ("Observation", "value[x]"), ("code", "LOINC"), ("value[x]", "Quantity")]:
    ax.plot([nodes[a][0], nodes[b][0]], [nodes[a][1], nodes[b][1]], color="#2a8a73", lw=1.1, zorder=4)
for label, (x, y) in nodes.items():
    ax.add_patch(Circle((x, y), 0.0075, color="#9ed7c6", zorder=5, ec="#0b2438", lw=0.8))
    ax.text(x, y - 0.020, label, color="#dbeee8", fontsize=6.1, ha="center", zorder=6)
ax.text(0.072, card_y + 0.028, "\"valueQuantity\": {\"value\": 215.0, \"unit\": \"mg/dL\"}",
        color="#9ed7c6", fontsize=6.5, family="DejaVu Sans Mono", zorder=5)
ax.text(0.072, card_y + 0.010, "reversible pointers  ·  numeric lexemes preserved  ·  SHA-256",
        color="#a9cfc4", fontsize=6.2, zorder=5)

# center GNN document card
box(ax, 0.375, card_y + 0.005, 0.25, card_h - 0.01, fc="#f6fbf9", ec="#ffffff", lw=1.2, alpha=0.98, z=4)
ax.text(0.395, card_y + card_h - 0.036, "GNN model record", color=DARK, fontsize=12.2, fontweight="bold", zorder=6)
ax.plot([0.395, 0.605], [card_y + card_h - 0.047, card_y + card_h - 0.047], color="#2a8a73", lw=0.9, zorder=6)
doc_lines = [
    ("StateSpaceBlock", "#1f3a5f", 6.4, "bold"),
    ("  A, D, θ, x", "#1c2e2b", 6.6, "normal"),
    ("Equations", "#1f3a5f", 6.4, "bold"),
    ("  dD : Dirichlet(α)", "#1c2e2b", 6.3, "normal"),
    ("  dA : Normal(μ, σ²)", "#1c2e2b", 6.3, "normal"),
    ("Footer", "#1f3a5f", 6.4, "bold"),
    ("  provenance · hashes", "#1c2e2b", 6.2, "normal"),
]
yline = card_y + card_h - 0.073
for text, color, size, weight in doc_lines:
    ax.text(0.397, yline, text, color=color, fontsize=size, fontweight=weight,
            family="DejaVu Sans Mono" if text.startswith("  ") else "DejaVu Sans", zorder=6)
    yline -= 0.0255
ax.text(0.395, card_y + 0.032, "render → Julia 1.13.4", color="#1c5b4d", fontsize=6.9, fontweight="bold", zorder=6)
ax.text(0.395, card_y + 0.013, "RxInfer.jl 6.1.0 · verified receipt", color="#46655e", fontsize=6.4, zorder=6)

# right phenotype ontology card
box(ax, 0.655, card_y, 0.29, card_h, fc="#0d2b40", ec="#c7832b", lw=1.4, alpha=0.96, z=3)
ax.text(0.672, card_y + card_h - 0.035, "Phenotype ontology graph", color="#e4b363", fontsize=12.2, fontweight="bold", zorder=5)
ax.text(0.672, card_y + card_h - 0.064, "HPO 20,606  ·  DPO 257  ·  HAO 2,596  ·  PATO 2,847  ·  uPheno 54,198",
        color="#f1dcb6", fontsize=5.9, zorder=5)
onto = {
    "HPO": (0.715, 0.785), "DPO": (0.705, 0.705), "HAO": (0.775, 0.648),
    "uPheno": (0.845, 0.742), "Phenopacket": (0.892, 0.665), "PATO": (0.862, 0.812),
}
edges = [("HPO", "uPheno"), ("DPO", "uPheno"), ("HAO", "uPheno"), ("PATO", "uPheno"),
         ("uPheno", "Phenopacket"), ("PATO", "Phenopacket")]
for a, b in edges:
    ax.plot([onto[a][0], onto[b][0]], [onto[a][1], onto[b][1]], color="#c7832b", lw=1.0, alpha=0.85, zorder=4)
for label, (x, y) in onto.items():
    color = "#f3c987" if label != "Phenopacket" else "#9ed7c6"
    ax.add_patch(Circle((x, y), 0.014 if label != "Phenopacket" else 0.018, color=color, zorder=5,
                        ec="#0b2438", lw=0.8))
    ax.text(x, y - 0.042, label, color="#f3e5cc", fontsize=6.0, ha="center", zorder=6)
ax.text(0.672, card_y + 0.030, "OBO · OBO Graphs JSON · OWL RDF/XML · Phenopackets v2",
        color="#f1dcb6", fontsize=6.1, zorder=5)
ax.text(0.672, card_y + 0.011, "evidence reconciliation  ·  taxon-scoped trait models",
        color="#c5dcd5", fontsize=6.1, zorder=5)

# connecting arrows
arrow(ax, 0.343, 0.72, 0.372, 0.72, color="#9ed7c6", lw=2.0, rad=0.08, z=5)
arrow(ax, 0.628, 0.72, 0.652, 0.72, color="#e4b363", lw=2.0, rad=0.08, z=5)

# title block
ax.text(0.5, 0.455, "GNN LIFE", color="#f3faf7", fontsize=47, fontweight="bold", ha="center", va="center", zorder=5)
ax.plot([0.24, 0.76], [0.407, 0.407], color="#2a8a73", lw=1.1, zorder=5)
ax.text(0.5, 0.368, "Verified Dual-Domain Models for Healthcare Records and Phenotypes", color="#d9ece5",
        fontsize=14.3, ha="center", va="center", zorder=5)
ax.text(0.5, 0.332, "Cumulative Post21–Post26 qualification  ·  native Julia / RxInfer replay  ·  exact FHIR frontier",
        color="#9ed7c6", fontsize=8.3, ha="center", va="center", zorder=5)
ax.text(0.5, 0.292, "Daniel Ari Friedman", color="#ffffff", fontsize=12.0, ha="center", fontweight="bold", zorder=5)
ax.text(0.5, 0.264, "Active Inference Institute  ·  ORCID 0000-0001-6232-9096  ·  daniel@activeinference.institute",
        color="#bcd8cf", fontsize=7.6, ha="center", zorder=5)
ax.text(0.5, 0.231, "Release 2026.12.17.post26  ·  22 December 2026", color="#e4b363", fontsize=8.2,
        ha="center", fontweight="bold", zorder=5)

# metric strip
metrics = [
    ("7,885", "held-out outcome\ncontexts"),
    ("2,216", "cumulative strict\nGNN programs"),
    ("34,422", "replayed native\nconjugate models"),
    ("924 / 933", "exact FHIR targets\n+ 4 official 5.4.1"),
]
for i, (val, lab) in enumerate(metrics):
    x = 0.095 + i * 0.205
    box(ax, x - 0.08, 0.085, 0.16, 0.095, fc="#0d2b40", ec="#2a7a68", lw=1.0, alpha=0.92, z=4)
    ax.text(x, 0.139, val, color="#9ed7c6", fontsize=13.0, fontweight="bold", ha="center", va="center", zorder=5)
    ax.text(x, 0.107, lab, color="#c5dcd5", fontsize=5.8, ha="center", va="center", zorder=5)
ax.text(0.5, 0.048, "Local-only verified archive  ·  all examples synthetic or aggregate  ·  no participant-level records",
        color="#8eb8aa", fontsize=6.6, ha="center", zorder=5)

fig.savefig(FIG / "cover.pdf")
fig.savefig(FIG / "cover.png", dpi=200)
plt.close(fig)

# ===================================================================== GRAPHICAL ABSTRACT
fig = plt.figure(figsize=(7.0, 4.55), dpi=300)
ax = fig.add_axes([0, 0, 1, 1])
ax.set_xlim(0, 1)
ax.set_ylim(0, 1)
ax.axis("off")
ax.add_patch(Rectangle((0, 0), 1, 1, facecolor="#f7fbf9", edgecolor="none", zorder=0))
ax.add_patch(Rectangle((0.0, 0.89), 1.0, 0.11, facecolor=NAVY, edgecolor="none", zorder=1))
ax.text(0.025, 0.957, "GNN Life: verified dual-domain qualification", color="white", fontsize=13.5,
        fontweight="bold", va="center", zorder=3)
ax.text(0.04, 0.918, "Generalized Notation Notation (GNN) models spanning healthcare records and phenotypes",
        color="#bcd8cf", fontsize=7.4, va="center", zorder=3)
box(ax, 0.77, 0.905, 0.205, 0.07, fc="#14466a", ec="#2a8a73", lw=0.8, z=3)
ax.text(0.8725, 0.940, "Release 2026.12.17.post26", color="#9ed7c6", fontsize=7.2, ha="center", va="center", fontweight="bold", zorder=4)

card_x = [0.022, 0.267, 0.512, 0.757]
card_w = 0.221
card_y2, card_h2 = 0.49, 0.36
titles = ["1 · Dual-domain standards", "2 · Reversible field graphs", "3 · Exact Bayesian exchange", "4 · Native replay & archive"]
for x, title in zip(card_x, titles):
    box(ax, x, card_y2, card_w, card_h2, fc="white", ec="#b9d6ce", lw=1.0, z=2)
    ax.add_patch(Rectangle((x, card_y2 + card_h2 - 0.055), card_w, 0.055, facecolor="#e6f2ed", edgecolor="none", zorder=3))
    ax.text(x + card_w/2, card_y2 + card_h2 - 0.028, title, color=NAVY, fontsize=8.4, fontweight="bold", ha="center", va="center", zorder=4)

# card 1
x = card_x[0] + 0.012
chips = [("FHIR R4/R5 · LOINC · UCUM", TEAL, "white"), ("openEHR RM 1.1.0 · OMOP 5.4", "#8fa8cc", "#12211f"),
         ("HPO · DPO · HAO · PATO", AMBER, "white"), ("uPheno · Phenopackets v2", "#7fb5a5", "#12211f")]
yy = card_y2 + card_h2 - 0.088
for text, col, tc in chips:
    box(ax, x, yy, card_w - 0.024, 0.043, fc=col, ec="none", rad=0.012, z=4)
    ax.text(x + (card_w-0.024)/2, yy + 0.0215, text, color=tc, fontsize=6.8, ha="center", va="center", fontweight="bold", zorder=5)
    yy -= 0.058
ax.text(x, card_y2 + 0.025, "Standards + ontologies targeted\nas explicit domain interfaces.", fontsize=6.3, color="#3d5b55", zorder=5)

# card 2 small tree
x0 = card_x[1] + 0.02
cy2 = card_y2 + card_h2 - 0.112
nodes = {"root": (x0+0.018, cy2), "a": (x0+0.105, cy2+0.045), "b": (x0+0.105, cy2-0.002), "c": (x0+0.17, cy2+0.045), "d": (x0+0.17, cy2-0.002)}
for a,b in [("root","a"),("root","b"),("a","c"),("b","d")]:
    ax.plot([nodes[a][0],nodes[b][0]],[nodes[a][1],nodes[b][1]], color=TEAL, lw=1.0, zorder=4)
for k,(px,py) in nodes.items():
    ax.add_patch(Circle((px,py),0.0065,color=TEAL,zorder=5))
ax.text(card_x[1]+0.110, card_y2+0.195, "byte-token nodes · parent edges", fontsize=6.5, ha="center", color="#1c2e2b", zorder=5)
ax.text(card_x[1]+0.110, card_y2+0.165, "RFC 6901 pointers · SHA-256", fontsize=6.5, ha="center", color="#1c2e2b", zorder=5)
ax.text(card_x[1]+0.110, card_y2+0.075, "Reconstruct → verify exact JSON\nand numeric lexemes offline.", fontsize=6.3, ha="center", color="#3d5b55", zorder=5)

# card 3 distributions
bx = card_x[2] + 0.02
ax3 = fig.add_axes([bx, card_y2 + 0.18, 0.075, 0.095])
xs = np.linspace(-3, 3, 80)
ax3.plot(xs, np.exp(-xs*xs/2), color=NAVY, lw=1.2)
ax3.fill_between(xs, np.exp(-xs*xs/2), color=NAVY, alpha=0.15)
ax3.set_xticks([]); ax3.set_yticks([]); [s.set_visible(False) for s in ax3.spines.values()]
ax4 = fig.add_axes([bx + 0.09, card_y2 + 0.18, 0.075, 0.095])
ax4.bar(range(4), [0.16, 0.27, 0.36, 0.21], color=TEAL)
ax4.set_xticks([]); ax4.set_yticks([]); [s.set_visible(False) for s in ax4.spines.values()]
ax.text(card_x[2]+0.11, card_y2+0.158, "Normal–Normal · Dirichlet–Multinomial", fontsize=6.4, ha="center", color="#1c2e2b", zorder=5)
ax.text(card_x[2]+0.11, card_y2+0.125, "donor-prior hierarchy · exact enumeration", fontsize=6.4, ha="center", color="#1c2e2b", zorder=5)
ax.text(card_x[2]+0.11, card_y2+0.068, "Sender → separator → receiver\nreproduces centralized queries.", fontsize=6.3, ha="center", color="#3d5b55", zorder=5)

# card 4 checklist
items = ["Julia 1.13.4 · RxInfer.jl 6.1.0", "278 native programs · 39 studies", "byte-identical clean extraction", "FHIR R4 · HPO · DPO wheel replay"]
yy = card_y2 + card_h2 - 0.088
for text in items:
    ax.add_patch(Circle((x + card_x[3] + 0.014, yy + 0.018), 0.008, color=TEAL, zorder=4))
    ax.text(x + card_x[3] + 0.014, yy + 0.0165, "✓", color="white", fontsize=4.5, ha="center", va="center", zorder=5)
    ax.text(x + card_x[3] + 0.030, yy + 0.0165, text, color="#1c2e2b", fontsize=6.4, va="center", zorder=5)
    yy -= 0.058
ax.text(x + card_x[3] + 0.012, card_y2 + 0.025, "Cumulative archives preserve every\nprior release input byte-for-byte.", fontsize=6.3, color="#3d5b55", zorder=5)

# arrows between cards
for x in card_x[:-1]:
    arrow(ax, x + card_w + 0.004, card_y2 + card_h2/2, x + card_w + 0.020, card_y2 + card_h2/2, color=AMBER, lw=1.4)

# bottom panels
# calibration panel
ax_cal = fig.add_axes([0.065, 0.085, 0.255, 0.30])
cov_kid = [e["scores"]["L"]["coverage90"] for e in kid["endpoints"].values() if e["status"] == "evaluated" and "coverage90" in e.get("scores", {}).get("L", {})]
cov_slp = [e["scores"]["L"]["coverage90"] for e in slp["endpoints"].values() if e["status"] == "evaluated" and "coverage90" in e.get("scores", {}).get("L", {})]
rr = random.Random(7)
for i, (vals, col) in enumerate(((cov_kid, NAVY), (cov_slp, TEAL))):
    jit = [i + rr.uniform(-0.15, 0.15) for _ in vals]
    ax_cal.scatter(jit, vals, s=11, color=col, alpha=0.8, lw=0.3, ec="white", zorder=3)
    med = sorted(vals)[len(vals)//2]
    ax_cal.plot([i-0.25, i+0.25], [med, med], color="#1c2e2b", lw=1.2)
ax_cal.axhline(0.90, color=AMBER, ls=(0, (3, 2)), lw=0.9)
ax_cal.set_xticks([0, 1]); ax_cal.set_xticklabels(["Kidney", "Sleep"], fontsize=6.2)
ax_cal.set_ylim(0.84, 1.0); ax_cal.set_ylabel("90% interval coverage", fontsize=6.4)
ax_cal.set_title("Post26 numeric calibration", loc="left", fontsize=7.8, color=NAVY, fontweight="bold")
ax_cal.grid(axis="y", color=LIGHT, lw=0.5); ax_cal.set_axisbelow(True)
ax_cal.tick_params(axis="y", labelsize=5.8)

# growth panel
ax_g = fig.add_axes([0.385, 0.085, 0.255, 0.30])
posts = [21, 22, 23, 24, 25, 26]
ctxs = [read(OUTPUTS / f"gnn-life-qualification-post{n}.json")["registry"]["statuses"]["held_out_outcome_context"] for n in posts]
progs = [read(OUTPUTS / f"gnn-life-qualification-post{n}.json")["cumulative_gnn_programs"] for n in posts]
ax_g.plot(posts, ctxs, color=NAVY, marker="o", ms=2.8, lw=1.4)
ax_g.set_ylabel("Held-out contexts", color=NAVY, fontsize=6.2)
ax_g.tick_params(axis="y", labelsize=5.8)
ax_g.set_xticks(posts); ax_g.set_xticklabels([f"P{n}" for n in posts], fontsize=5.8)
ax_g.set_ylim(7590, 7925)
ax_g2 = ax_g.twinx()
ax_g2.plot(posts, progs, color=AMBER, marker="s", ms=2.5, lw=1.3)
ax_g2.set_ylabel("GNN programs", color="#8b5c17", fontsize=6.2)
ax_g2.tick_params(axis="y", colors="#8b5c17", labelsize=5.8)
ax_g2.spines["right"].set_visible(True); ax_g2.spines["right"].set_color("#8b5c17")
ax_g.set_title("Verified cumulative growth", loc="left", fontsize=7.8, color=NAVY, fontweight="bold")
ax_g.grid(axis="y", color=LIGHT, lw=0.5)

# metric tiles bottom right
tiles = [("7,885", "held-out\noutcome contexts"), ("2,216", "cumulative\nGNN programs"),
         ("34,422", "native conjugate\nmodels replayed"), ("924 / 933", "exact FHIR targets\n+ 4 official 5.4.1")]
for i, (val, lab) in enumerate(tiles):
    x = 0.665 + (i % 2) * 0.158
    y = 0.255 - (i // 2) * 0.135
    box(ax, x, y, 0.148, 0.118, fc="#0d2b40", ec="#2a7a68", lw=0.8, z=3)
    ax.text(x + 0.074, y + 0.072, val, color="#9ed7c6", fontsize=11.5, fontweight="bold", ha="center", va="center", zorder=4)
    ax.text(x + 0.074, y + 0.032, lab, color="#c5dcd5", fontsize=6.0, ha="center", va="center", zorder=4)

fig.savefig(FIG / "fig_graphical_abstract.pdf")
fig.savefig(FIG / "fig_graphical_abstract.png", dpi=220)
plt.close(fig)

# ===================================================================== EHR OVERVIEW
fig, ax = plt.subplots(figsize=(7.1, 4.25))
ax.set_xlim(0, 1); ax.set_ylim(0, 1); ax.axis("off")
ax.add_patch(Rectangle((0, 0), 1, 1, facecolor="#f7fbf9", edgecolor="none", zorder=0))
ax.text(0.012, 0.968, "Overview of the healthcare-record (EHR) format pipeline", fontsize=10.2, fontweight="bold", color=NAVY, va="top")

# panel A
box(ax, 0.012, 0.47, 0.305, 0.455, fc="white", ec="#b9d6ce", lw=1.0, z=2)
ax.text(0.025, 0.893, "A · FHIR R4 / R5 JSON source", color=NAVY, fontsize=8.0, fontweight="bold", zorder=4)
json_lines = [
    ("Observation", "#1f3a5f", True),
    ("  id: \"example\"", "#1c2e2b", False),
    ("  status: \"final\"", "#1c2e2b", False),
    ("  code.coding[0]:", "#1c2e2b", False),
    ("    system: http://loinc.org", "#46655e", False),
    ("    code: \"2093-3\"", "#46655e", False),
    ("  value[x]:", "#1f3a5f", True),
    ("    valueQuantity:", "#1f3a5f", True),
    ("      value: 215.0", "#1c2e2b", False),
    ("      unit: \"mg/dL\"", "#1c2e2b", False),
    ("  component[0].value[x]: ...", "#46655e", False),
]
yy = 0.855
for text, col, bold in json_lines:
    ax.text(0.026, yy, text, color=col, fontsize=6.15, family="DejaVu Sans Mono",
            fontweight="bold" if bold else "normal", zorder=4)
    yy -= 0.0255
ax.text(0.026, 0.505, "R4: 649 definitions · 12,927 elements\nR5: 295 definitions · 15,312 elements\nOpen catalog with base bindings",
        fontsize=5.9, color="#3d5b55", zorder=4)
# pointer labels
for y, label in [(0.785, "/status"), (0.715, "/code/coding/0/code"), (0.642, "/valueQuantity/value"), (0.592, "/valueQuantity/unit")]:
    ax.text(0.315, y, label, fontsize=5.2, color=TEAL, ha="right", family="DejaVu Sans Mono", zorder=5)

# panel B
box(ax, 0.335, 0.47, 0.295, 0.455, fc="white", ec="#b9d6ce", lw=1.0, z=2)
ax.text(0.348, 0.893, "B · Reversible GNN field graph", color=NAVY, fontsize=8.0, fontweight="bold", zorder=4)
# tree nodes
bnodes = {
    "root": (0.385, 0.79), "id": (0.47, 0.835), "status": (0.47, 0.79),
    "code": (0.47, 0.735), "value": (0.47, 0.675), "loinc": (0.565, 0.735),
    "val": (0.565, 0.675), "unit": (0.565, 0.615),
}
for a, b in [("root","id"),("root","status"),("root","code"),("root","value"),("code","loinc"),("value","val"),("value","unit")]:
    ax.plot([bnodes[a][0], bnodes[b][0]], [bnodes[a][1], bnodes[b][1]], color=TEAL, lw=1.1, zorder=3)
for name, (x, y) in bnodes.items():
    ax.add_patch(Circle((x, y), 0.010, color="#d9eee7", ec=TEAL, lw=1.0, zorder=4))
    ax.text(x, y, "01", color=TEAL, fontsize=4.5, ha="center", va="center", zorder=5)
    ax.text(x, y - 0.030, name, color="#1c2e2b", fontsize=5.4, ha="center", zorder=5)
ax.text(0.348, 0.565, "node state x_v : ASCII JSON token bytes\nedge v → π(v) : parent occurrence\npointer ptr(v) : RFC 6901 path",
        fontsize=5.9, color="#1c2e2b", family="DejaVu Sans Mono", zorder=4)
ax.text(0.348, 0.492, "Reconstruction R(x, π) → SHA-256 = source digest\nnumeric lexemes preserved · unknown fields retained",
        fontsize=5.8, color="#3d5b55", zorder=4)

# panel C
box(ax, 0.645, 0.47, 0.343, 0.455, fc="white", ec="#b9d6ce", lw=1.0, z=2)
ax.text(0.658, 0.893, "C · Typed projection and protocol admission", color=NAVY, fontsize=8.0, fontweight="bold", zorder=4)
box(ax, 0.662, 0.745, 0.14, 0.095, fc="#e6f2ed", ec=TEAL, lw=0.8, z=3)
ax.text(0.732, 0.803, "Observation.value[x]", fontsize=6.0, ha="center", color=NAVY, fontweight="bold", zorder=4)
ax.text(0.732, 0.772, "choice element", fontsize=5.5, ha="center", color="#3d5b55", zorder=4)
box(ax, 0.662, 0.625, 0.14, 0.095, fc="#f7fbf9", ec="#8fa8cc", lw=0.8, z=3)
ax.text(0.732, 0.683, "Quantity", fontsize=6.0, ha="center", color=NAVY, fontweight="bold", zorder=4)
ax.text(0.732, 0.652, "value + unit (UCUM)", fontsize=5.4, ha="center", color="#3d5b55", zorder=4)
box(ax, 0.822, 0.625, 0.15, 0.095, fc="#f7fbf9", ec="#8fa8cc", lw=0.8, z=3)
ax.text(0.897, 0.683, "CodeableConcept", fontsize=6.0, ha="center", color=NAVY, fontweight="bold", zorder=4)
ax.text(0.897, 0.652, "coded text / system", fontsize=5.4, ha="center", color="#3d5b55", zorder=4)
arrow(ax, 0.732, 0.742, 0.732, 0.723, color=GRAY, lw=0.9)
arrow(ax, 0.732, 0.622, 0.85, 0.59, color=GRAY, lw=0.9, rad=-0.15)
ax.text(0.662, 0.575, "Base R4/R5 binding: exact datatype + lexical value\nchecked; official profile admission tracked separately.",
        fontsize=5.8, color="#1c2e2b", zorder=4)
box(ax, 0.662, 0.482, 0.305, 0.075, fc="#fbf3e6", ec=AMBER, lw=0.8, z=3)
ax.text(0.8145, 0.537, "Official HL7 Validator 7.0.10 trials", fontsize=6.1, ha="center", fontweight="bold", color="#7a4e12", zorder=4)
ax.text(0.8145, 0.503, "924 / 933 exact  ·  4 official 5.4.1 successors  ·  9 upstream blockers",
        fontsize=5.4, ha="center", color="#7a4e12", zorder=4)

# arrows between panels
arrow(ax, 0.318, 0.70, 0.333, 0.70, color=AMBER, lw=1.5)
arrow(ax, 0.631, 0.70, 0.643, 0.70, color=AMBER, lw=1.5)

# bottom strip secondary formats & interactions
box(ax, 0.012, 0.32, 0.305, 0.125, fc="#eef4f2", ec="#b9d6ce", lw=0.9, z=2)
ax.text(0.025, 0.415, "Secondary record formats", fontsize=6.8, fontweight="bold", color=NAVY, zorder=4)
ax.text(0.025, 0.385, "openEHR RM 1.1.0 typed JSON index (paths, version, audit)", fontsize=5.7, color="#1c2e2b", zorder=4)
ax.text(0.025, 0.358, "OMOP CDM 5.4 PERSON projection with explicit gender mapping", fontsize=5.7, color="#1c2e2b", zorder=4)
ax.text(0.025, 0.332, "Scope-limited adapters; base JSON preserved verbatim", fontsize=5.4, color="#3d5b55", zorder=4)
box(ax, 0.335, 0.32, 0.295, 0.125, fc="#eef4f2", ec="#b9d6ce", lw=0.9, z=2)
ax.text(0.348, 0.415, "Probabilistic field compiler", fontsize=6.8, fontweight="bold", color=NAVY, zorder=4)
ax.text(0.348, 0.385, "catalog element + cardinalities + bindings", fontsize=5.7, color="#1c2e2b", zorder=4)
ax.text(0.348, 0.358, "→ synthetic element-local likelihoods", fontsize=5.7, color="#1c2e2b", zorder=4)
ax.text(0.348, 0.332, "separate from deterministic occurrence reconstruction", fontsize=5.4, color="#3d5b55", zorder=4)
box(ax, 0.645, 0.32, 0.343, 0.125, fc="#eef4f2", ec="#b9d6ce", lw=0.9, z=2)
ax.text(0.658, 0.415, "Cohort evidence layer (Post21–Post26)", fontsize=6.8, fontweight="bold", color=NAVY, zorder=4)
ax.text(0.658, 0.385, "NHANES waves → conjugate fits → native RxInfer receipts", fontsize=5.7, color="#1c2e2b", zorder=4)
ax.text(0.658, 0.358, "7885 held-out context bindings in cumulative registry", fontsize=5.7, color="#1c2e2b", zorder=4)
ax.text(0.658, 0.332, "typed projections reconstructed from exact held-out values", fontsize=5.4, color="#3d5b55", zorder=4)

# bottom qualification tape
ax.add_patch(Rectangle((0.012, 0.07), 0.976, 0.205, facecolor="#0d2b40", edgecolor="none", zorder=1))
ax.text(0.03, 0.225, "FHIR exact qualification and protocol separation", color="#9ed7c6", fontsize=7.4, fontweight="bold", zorder=4)
labels = [("924", "verified exact", TEAL), ("9", "upstream blocked", RED), ("4", "official 5.4.1\nsuccessors", AMBER),
          ("12", "molar LDL\ndiagnostic pairs", "#8fa8cc"), ("0", "synthetic\nwrappers", "#7fb5a5")]
for i, (num, lab, col) in enumerate(labels):
    x = 0.045 + i * 0.19
    ax.add_patch(Rectangle((x, 0.09), 0.17, 0.11, facecolor=col, edgecolor="none", alpha=0.92, zorder=3))
    ax.text(x + 0.085, 0.156, num, color="white", fontsize=10.5, fontweight="bold", ha="center", va="center", zorder=4)
    ax.text(x + 0.085, 0.112, lab, color="white", fontsize=5.3, ha="center", va="center", zorder=4)

fig.savefig(FIG / "fig_ehr_overview.pdf")
plt.close(fig)

# ===================================================================== STANDARDS & PHENOTYPE LANDSCAPE
fig, ax = plt.subplots(figsize=(7.1, 3.05))
ax.set_xlim(0, 1); ax.set_ylim(0, 1); ax.axis("off")
ax.add_patch(Rectangle((0, 0), 1, 1, facecolor="#f7fbf9", edgecolor="none", zorder=0))
ax.text(0.012, 0.955, "Dual-domain standards and ontology landscape targeted by GNN Life", fontsize=9.0, fontweight="bold", color=NAVY, va="top")

# left region
box(ax, 0.012, 0.08, 0.42, 0.81, fc="white", ec="#b9d6ce", lw=1.0, z=1)
ax.text(0.026, 0.845, "Healthcare record stack", fontsize=7.6, fontweight="bold", color=NAVY, zorder=3)
record_nodes = [
    ("FHIR R4 4.0.1", "649 definitions · 12,927 elements", 0.70, TEAL),
    ("FHIR R5 5.0.0", "295 definitions · 15,312 elements", 0.585, TEAL),
    ("LOINC + UCUM", "observation codes · units", 0.47, "#4a6fa5"),
    ("openEHR RM 1.1.0", "typed JSON index · version/audit", 0.355, "#4a6fa5"),
    ("OMOP CDM 5.4", "PERSON projection · explicit mapping", 0.24, "#4a6fa5"),
]
for name, desc, y, col in record_nodes:
    box(ax, 0.03, y, 0.385, 0.085, fc="#eef6f3", ec=col, lw=0.9, z=2)
    ax.text(0.042, y + 0.052, name, fontsize=6.6, fontweight="bold", color=NAVY, zorder=3)
    ax.text(0.042, y + 0.024, desc, fontsize=5.6, color="#3d5b55", zorder=3)
ax.text(0.03, 0.12, "FHIR catalogs, reversible field graphs, typed projections;\nopenEHR/OMOP adapters scoped and base-JSON preserving.", fontsize=5.6, color="#3d5b55", zorder=3)

# right region
box(ax, 0.45, 0.08, 0.538, 0.81, fc="white", ec="#b9d6ce", lw=1.0, z=1)
ax.text(0.464, 0.845, "Phenotype knowledge and exchange stack", fontsize=7.6, fontweight="bold", color=NAVY, zorder=3)
ontology = [
    ("HPO", "20,606 own terms", 0.72, 0.56, 0.09, TEAL),
    ("DPO", "257 own terms", 0.67, 0.73, 0.075, TEAL),
    ("HAO", "2,596 own terms", 0.60, 0.47, 0.076, "#4a6fa5"),
    ("PATO", "2,847 own terms", 0.76, 0.40, 0.072, "#4a6fa5"),
    ("uPheno", "54,198 own terms\n16,833 explicit links", 0.55, 0.84, 0.10, AMBER),
    ("Phenopackets v2", "75 messages · 302 fields", 0.40, 0.66, 0.095, "#8b6d3f"),
]
pos = {}
for name, desc, x, y, r, col in ontology:
    pos[name] = (x, y)
for a, b in [("HPO", "uPheno"), ("DPO", "uPheno"), ("HAO", "uPheno"), ("PATO", "uPheno"), ("uPheno", "Phenopackets v2"), ("PATO", "Phenopackets v2"), ("HPO", "Phenopackets v2")]:
    x1, y1 = pos[a]; x2, y2 = pos[b]
    ax.plot([x1, x2], [y1, y2], color="#c7a46a", lw=0.9, alpha=0.75, zorder=2)
for name, desc, x, y, r, col in ontology:
    ax.add_patch(Circle((x, y), r*0.32, color=col, alpha=0.93, zorder=3, ec="white", lw=0.8))
    ax.text(x, y, name.split()[0], color="white", fontsize=5.2 if len(name) > 5 else 6.0,
            fontweight="bold", ha="center", va="center", zorder=4)
    ax.text(x, y - 0.072, name, color=NAVY, fontsize=5.8, ha="center", fontweight="bold", zorder=4)
    ax.text(x, y - 0.098, desc, color="#3d5b55", fontsize=5.0, ha="center", zorder=4)
ax.text(0.464, 0.125, "OBO · OBO Graphs JSON · OWL RDF/XML · explicit relationship index;\nPhenopackets v2 projection and four taxon-scoped trait models.", fontsize=5.6, color="#3d5b55", zorder=3)

# center bridge
box(ax, 0.44, 0.27, 0.035, 0.45, fc=NAVY, ec="none", z=3)
ax.text(0.4575, 0.55, "GNN notation\n· shared provenance\n· factor graphs\n· RxInfer receipts", color="white",
        fontsize=5.2, ha="center", va="center", rotation=90, zorder=4)

fig.tight_layout()
fig.savefig(FIG / "fig_standards.pdf")
plt.close(fig)

# ===================================================================== STUDY DESIGN / WAVES
fig, ax = plt.subplots(figsize=(7.1, 3.15))
ax.set_xlim(0, 1); ax.set_ylim(0, 1); ax.axis("off")
ax.add_patch(Rectangle((0, 0), 1, 1, facecolor="#f7fbf9", edgecolor="none", zorder=0))
ax.text(0.012, 0.965, "Held-out NGEN design: NHANES wave lattice, PSU roles and evaluation controls", fontsize=9.0,
        fontweight="bold", color=NAVY, va="top")

# timeline x positions mapped 2001-2024
def tx(year):
    return 0.045 + (year - 2000) / 24.0 * 0.91
waves = [
    ("B/C", 2001, 2004, "2001–04", "CV fitness", "#4a6fa5"),
    ("F/G", 2009, 2012, "2009–12", "Spirometry", TEAL),
    ("H/I", 2013, 2016, "2013–16", "Metals, assays", "#7fb5a5"),
    ("P", 2017, 2020.2, "2017–20", "Pre-pandemic", AMBER),
    ("L", 2021.6, 2023.6, "2021–23", "Holdout", "#c7832b"),
]
y0 = 0.72
for code, start, end, label, desc, col in waves:
    x1, x2 = tx(start), tx(end)
    ax.add_patch(Rectangle((x1, y0), x2-x1, 0.13, facecolor=col, edgecolor="none", alpha=0.92, zorder=2))
    ax.text((x1+x2)/2, y0 + 0.086, code, color="white", fontsize=7.6, fontweight="bold", ha="center", zorder=4)
    ax.text((x1+x2)/2, y0 + 0.043, label, color="white", fontsize=5.5, ha="center", zorder=4)
    ax.text((x1+x2)/2, y0 - 0.035, desc, color="#1c2e2b", fontsize=5.5, ha="center", zorder=4)

# study arrows
studies = [
    ("CV fitness", 2003, 2003.8, 0.65, "#4a6fa5"),
    ("Spirometry", 2010, 2011.4, 0.60, TEAL),
    ("Trace metals", 2014, 2018, 0.55, "#7fb5a5"),
    ("Smoking · weight · sleep", 2018.5, 2022.5, 0.50, AMBER),
    ("Conditions · kidney", 2019, 2022.7, 0.45, "#b06b4a"),
]
for label, a, b, y, col in studies:
    arrow(ax, tx(a), y, tx(b), y, color=col, lw=1.25, rad=-0.18)
    ax.text((tx(a)+tx(b))/2, y - 0.018, label, fontsize=5.5, ha="center", color=col, zorder=4)

# PSU split inset
box(ax, 0.02, 0.055, 0.47, 0.315, fc="white", ec="#b9d6ce", lw=0.9, z=2)
ax.text(0.033, 0.335, "Development wave PSU partition (hashed order)", fontsize=6.8, fontweight="bold", color=NAVY, zorder=4)
psu_labels = [("fit", 0.06, TEAL), ("prior donor", 0.185, "#4a6fa5"), ("tuning", 0.32, "#8fa8cc"),
              ("held-out wave", 0.40, AMBER)]
for label, x, col in psu_labels:
    box(ax, x, 0.205, 0.105 if label != "held-out wave" else 0.075, 0.085,
        fc=col, ec="none", z=3)
    ax.text(x + (0.105 if label != "held-out wave" else 0.075)/2, 0.2475,
            "L" if label == "held-out wave" else ("D+ / P" if label == "prior donor" else label),
            fontsize=5.5, ha="center", va="center", color="white", fontweight="bold", zorder=4)
    ax.text(x + (0.105 if label != "held-out wave" else 0.075)/2, 0.185, label,
            fontsize=5.0, ha="center", color="#1c2e2b", zorder=4)
ax.text(0.033, 0.135, "Fit ≥ 30 rows / 7 PSUs; tuning ≥ 30 / 7; held-out ≥ 45 / 10;\nmasked-target re-fit invariance; disjoint cycles; survey-weight scoring.",
        fontsize=5.5, color="#3d5b55", zorder=4)

# right: support gates / controls
box(ax, 0.51, 0.055, 0.475, 0.315, fc="white", ec="#b9d6ce", lw=0.9, z=2)
ax.text(0.523, 0.335, "Qualification gates and controls", fontsize=6.8, fontweight="bold", color=NAVY, zorder=4)
checks = [
    "Published codebook + exact XPT column subset",
    "Disjoint survey waves & masked development PSUs",
    "Multiplicity / detect-floor dispositions preserved",
    "pseudo-exact oracle error ≤ 1e-10 per conjugate model",
    "Held-out target mutation leaves fit & qualification unchanged",
    "Exact base R4/R5 typed projection or Phenopacket round-trip",
]
for i, txt in enumerate(checks):
    ax.add_patch(Circle((0.527, 0.292 - i*0.038), 0.006, color=TEAL, zorder=4))
    ax.text(0.538, 0.292 - i*0.038, txt, fontsize=5.4, va="center", color="#1c2e2b", zorder=4)
ax.text(0.523, 0.075, "Post21–26: 665 evaluated contexts · 908,454 held-out endpoint rows · 2,607 native models",
        fontsize=5.3, color="#3d5b55", zorder=4)

fig.tight_layout()
fig.savefig(FIG / "fig_study_design.pdf")
plt.close(fig)

# ===================================================================== EXCHANGE DIAGRAM
fig, ax = plt.subplots(figsize=(7.1, 2.65))
ax.set_xlim(0, 1); ax.set_ylim(0, 1); ax.axis("off")
ax.add_patch(Rectangle((0, 0), 1, 1, facecolor="#f7fbf9", edgecolor="none", zorder=0))
ax.text(0.012, 0.965, "Bidirectional record ↔ phenotype exchange as a two-scope factor graph", fontsize=9.0,
        fontweight="bold", color=NAVY, va="top")

# sender box
box(ax, 0.02, 0.43, 0.25, 0.40, fc="white", ec=TEAL, lw=1.0, z=2)
ax.text(0.032, 0.80, "Sender · record scope M", fontsize=6.7, fontweight="bold", color=NAVY, zorder=4)
ax.text(0.032, 0.73, "local factors: p(x_M)", fontsize=5.7, color="#1c2e2b", zorder=4)
ax.text(0.032, 0.665, "observed evidence E ⊂ M\nmask factors 1{x_i ∈ E_i}", fontsize=5.6, color="#1c2e2b", zorder=4)
box(ax, 0.04, 0.47, 0.21, 0.13, fc="#e6f2ed", ec=TEAL, lw=0.8, z=3)
ax.text(0.145, 0.555, "μ_E(x_M) ∝ p(x_M) 1[x_M ∈ E]", fontsize=6.5, ha="center", color=NAVY, fontweight="bold", zorder=4)
ax.text(0.145, 0.507, "normalized exact separator message", fontsize=5.4, ha="center", color="#3d5b55", zorder=4)

# middle separator / message arrow
arrow(ax, 0.28, 0.63, 0.42, 0.63, color=TEAL, lw=1.9)
ax.text(0.35, 0.675, "message over M\n(for reverse: over P)", fontsize=5.2, ha="center", color=TEAL, zorder=4)

# receiver box
box(ax, 0.43, 0.43, 0.26, 0.40, fc="white", ec=AMBER, lw=1.0, z=2)
ax.text(0.442, 0.80, "Receiver · phenotype scope P", fontsize=6.7, fontweight="bold", color=NAVY, zorder=4)
ax.text(0.442, 0.73, "local conditional: p(x_P | x_M)", fontsize=5.7, color="#1c2e2b", zorder=4)
ax.text(0.442, 0.665, "combine local conditional with\nreceived separator message", fontsize=5.6, color="#1c2e2b", zorder=4)
box(ax, 0.45, 0.47, 0.22, 0.13, fc="#fbf3e6", ec=AMBER, lw=0.8, z=3)
ax.text(0.56, 0.555, "q_E(x_P) ∝ Σ_{x_M} μ_E(x_M) p(x_P | x_M)", fontsize=6.1, ha="center", color="#7a4e12", fontweight="bold", zorder=4)
ax.text(0.56, 0.507, "exact query equals centralized conditional", fontsize=5.4, ha="center", color="#7a4e12", zorder=4)

# right panel graph schematics
box(ax, 0.715, 0.43, 0.265, 0.40, fc="white", ec="#b9d6ce", lw=1.0, z=2)
ax.text(0.727, 0.80, "Two directions verified", fontsize=6.7, fontweight="bold", color=NAVY, zorder=4)
dirs = [("record → phenotype", "measured features → report", TEAL),
        ("phenotype → record", "report → measured state", AMBER)]
for i, (name, desc, col) in enumerate(dirs):
    y = 0.665 - i*0.15
    ax.add_patch(Circle((0.735, y), 0.012, color=col, zorder=4))
    ax.text(0.755, y + 0.015, name, fontsize=6.1, color=NAVY, fontweight="bold", zorder=4)
    ax.text(0.755, y - 0.025, desc, fontsize=5.4, color="#3d5b55", zorder=4)
ax.text(0.727, 0.49, "central agreement ≤ 2.2×10⁻¹⁶\nenumeration error ≤ 1.7×10⁻¹⁶\nabsent evidence → fitted marginal",
        fontsize=5.3, color="#3d5b55", zorder=4)

# bottom verification strip
ax.add_patch(Rectangle((0.02, 0.06), 0.96, 0.25, facecolor="#0d2b40", edgecolor="none", zorder=1))
ax.text(0.035, 0.255, "Controls enforced for every cooperation benchmark", color="#9ed7c6", fontsize=6.6, fontweight="bold", zorder=4)
texts = [("72–78", "strict GNN programs"), ("24–26", "message checks"), ("4", "neutral controls"),
         ("33k+", "masked-target checks"), ("R4 / R5", "HL7 Bundle admission")]
for i, (num, lab) in enumerate(texts):
    x = 0.045 + i*0.19
    ax.text(x, 0.165, num, color="#f3c987", fontsize=10.4, fontweight="bold", zorder=4)
    ax.text(x, 0.115, lab, color="#c5dcd5", fontsize=5.4, zorder=4)
ax.text(0.035, 0.075, "Proposition 2: routed–centralized equivalence; Proposition 3: withheld-target invariance; Proposition 4: mutual-information identity.",
        color="#bcd8cf", fontsize=5.2, zorder=4)

fig.tight_layout()
fig.savefig(FIG / "fig_exchange.pdf")
plt.close(fig)

# ===================================================================== PIT CALIBRATION
def pit_stats(summary):
    rows = []
    for key, e in summary["endpoints"].items():
        if e["status"] != "evaluated":
            continue
        sc = e.get("scores", {}).get("L", {})
        if "predictive_pit_weighted_deciles" in sc:
            qb = np.asarray(sc["predictive_pit_weighted_deciles"], dtype=float)
            rows.append((e["label"], e["population"], sc["rows"], qb, sc.get("coverage90")))
    return rows

pit_k = pit_stats(kid)
pit_s = pit_stats(slp)
fig, axes = plt.subplots(1, 2, figsize=(7.0, 2.55))
ax = axes[0]
width = 0.38
bins = np.arange(10)
def pooled_pit(rows):
    w = np.array([r[2] for r in rows], dtype=float)
    q = np.array([r[3] for r in rows])
    return (q * w[:, None]).sum(axis=0) / w.sum()
qk, qs = pooled_pit(pit_k), pooled_pit(pit_s)
ax.bar(bins - width/2, qk, width=width, color=NAVY, label="Kidney (12 numeric)")
ax.bar(bins + width/2, qs, width=width, color=TEAL, label="Sleep (28 numeric)")
ax.axhline(0.1, color=AMBER, ls=(0, (4, 2)), lw=1.0)
ax.set_xticks(bins)
ax.set_xticklabels([f"{i/10:.1f}–{(i+1)/10:.1f}" for i in range(10)], rotation=35, ha="right", fontsize=5.9)
ax.set_ylabel("Weighted share of held-out rows")
ax.set_title("A · Pooled PIT deciles vs. uniformity", loc="left", color=NAVY, fontweight="bold")
ax.legend(frameon=False, loc="upper right")
ax.grid(axis="y", color=LIGHT, lw=0.6); ax.set_axisbelow(True)
ax = axes[1]
for rows, col, marker, label in ((pit_k, NAVY, "o", "Kidney"), (pit_s, TEAL, "s", "Sleep")):
    dev = [0.5 * np.abs(r[3] - 0.1).sum() for r in rows]
    cov = [r[4] for r in rows]
    ax.scatter(dev, cov, s=26, color=col, marker=marker, alpha=0.85, edgecolor="white", lw=0.4, label=label)
ax.set_xlabel("PIT deviation  $\\frac{1}{2}\\sum_b |q_b - 0.1|$")
ax.set_ylabel("Empirical 90% interval coverage")
ax.set_title("B · Per-context calibration", loc="left", color=NAVY, fontweight="bold")
ax.legend(frameon=False, loc="upper right")
ax.grid(color=LIGHT, lw=0.6); ax.set_axisbelow(True)
fig.tight_layout()
fig.savefig(FIG / "fig_pit.pdf")
plt.close(fig)

# ===================================================================== HIERARCHICAL BORROWING
def hierarchy_rows(summary):
    rows = []
    for key, e in summary["endpoints"].items():
        if e["status"] != "evaluated":
            continue
        for band, bd in e.get("bands", {}).items():
            for cy, ev in bd.get("evaluations", {}).items():
                st = ev["paired_hierarchy_minus_direct_log_loss"]
                rows.append((st["estimate"], st["low95"], st["high95"], bd["selected_prior_mass"]))
    return rows

hk = hierarchy_rows(kid)
hs = hierarchy_rows(slp)
fig, axes = plt.subplots(1, 2, figsize=(7.0, 2.55))
ax = axes[0]
cats = ["Sig. better\n(CI < 0)", "No difference\n(CI spans 0)", "Sig. worse\n(CI > 0)"]
def cat_counts(rows):
    better = sum(1 for r in rows if r[2] < 0)
    worse = sum(1 for r in rows if r[1] > 0)
    ns = len(rows) - better - worse
    return [better, ns, worse]
ck, cs = cat_counts(hk), cat_counts(hs)
x = np.arange(3)
ax.bar(x - 0.18, ck, width=0.34, color=NAVY, label=f"Kidney (n={len(hk)})")
ax.bar(x + 0.18, cs, width=0.34, color=TEAL, label=f"Sleep (n={len(hs)})")
for i, (a, b) in enumerate(zip(ck, cs)):
    ax.text(i - 0.18, a + 1.2, str(a), ha="center", fontsize=6.5, color=NAVY)
    ax.text(i + 0.18, b + 1.2, str(b), ha="center", fontsize=6.5, color=TEAL)
ax.set_xticks(x); ax.set_xticklabels(cats, fontsize=6.3)
ax.set_ylabel("Band-level paired comparisons")
ax.set_title("A · Hierarchical vs. direct evidence", loc="left", color=NAVY, fontweight="bold")
ax.legend(frameon=False, loc="upper right")
ax.grid(axis="y", color=LIGHT, lw=0.6); ax.set_axisbelow(True)
ax = axes[1]
masses = sorted({r[3] for r in hk} | {r[3] for r in hs})
data_k = [[r[0] for r in hk if r[3] == m] for m in masses]
data_s = [[r[0] for r in hs if r[3] == m] for m in masses]
positions = np.arange(len(masses))
bp1 = ax.boxplot(data_k, positions=positions - 0.16, widths=0.24, patch_artist=True,
                 showfliers=False, boxprops=dict(facecolor=NAVY, alpha=0.55, edgecolor=NAVY),
                 medianprops=dict(color="black", lw=1.1), whiskerprops=dict(color=NAVY),
                 capprops=dict(color=NAVY))
bp2 = ax.boxplot(data_s, positions=positions + 0.16, widths=0.24, patch_artist=True,
                 showfliers=False, boxprops=dict(facecolor=TEAL, alpha=0.55, edgecolor=TEAL),
                 medianprops=dict(color="black", lw=1.1), whiskerprops=dict(color=TEAL),
                 capprops=dict(color=TEAL))
ax.axhline(0, color=AMBER, ls=(0, (4, 2)), lw=1.0)
ax.set_xticks(positions); ax.set_xticklabels([str(m) for m in masses])
ax.set_xlabel("Selected donor prior mass $m_b^\\star$")
ax.set_ylabel("Paired log-loss difference\n(hierarchical − direct)")
ax.set_title("B · Borrowing effect by selected mass", loc="left", color=NAVY, fontweight="bold")
ax.legend([bp1["boxes"][0], bp2["boxes"][0]], ["Kidney", "Sleep"], frameon=False, loc="upper right")
ax.grid(axis="y", color=LIGHT, lw=0.6); ax.set_axisbelow(True)
fig.tight_layout()
fig.savefig(FIG / "fig_hierarchy.pdf")
plt.close(fig)

# ===================================================================== REPLAY GROWTH
rel = list(range(21, 30))
members, programs, models, studies = [], [], [], []
for n in rel:
    vv = read(OUTPUTS / f"gnn-life-verification-post{n}.json")
    members.append(vv["verified_archive_members"])
    programs.append(vv["native_conjugate_replay"]["programs"])
    studies.append(len(vv["native_conjugate_replay"]["studies"]))
    models.append(sum(x["models"] for x in vv["native_conjugate_replay"]["studies"].values()))
fig, axes = plt.subplots(1, 3, figsize=(7.0, 2.3))
ax = axes[0]
ax.plot(rel, members, color=NAVY, marker="o", ms=3.6, lw=1.5)
for x, y in zip(rel, members):
    ax.annotate(f"{y:,.0f}", (x, y), textcoords="offset points", xytext=(0, 6), ha="center", fontsize=5.8, color=NAVY)
ax.set_xticks(rel); ax.set_xticklabels([f"P{n}" for n in rel])
ax.set_ylim(6300, 7120)
ax.set_ylabel("Verified archive members")
ax.set_title("A · Cumulative archive integrity", loc="left", color=NAVY, fontweight="bold")
ax.grid(axis="y", color=LIGHT, lw=0.6); ax.set_axisbelow(True)
ax = axes[1]
ax.plot(rel, programs, color=TEAL, marker="o", ms=3.6, lw=1.5, label="Programs")
ax.set_ylabel("Native replay programs", color=TEAL)
ax.tick_params(axis="y", colors=TEAL)
ax.set_xticks(rel); ax.set_xticklabels([f"P{n}" for n in rel])
ax.set_ylim(258, 295)
ax2 = ax.twinx()
ax2.plot(rel, models, color=AMBER, marker="s", ms=3.4, lw=1.4, label="Models")
ax2.set_ylabel("Native conjugate models", color="#8b5c17")
ax2.tick_params(axis="y", colors="#8b5c17")
ax2.spines["right"].set_visible(True); ax2.spines["right"].set_color("#8b5c17")
ax.set_title("B · Native replay coverage", loc="left", color=NAVY, fontweight="bold")
ax.grid(axis="y", color=LIGHT, lw=0.6); ax.set_axisbelow(True)
ax.legend(ax.lines[:1] + ax2.lines[:1], ["Programs", "Models"], frameon=False, loc="upper left")
ax = axes[2]
ax.plot(rel, studies, color=PURPLE if False else "#6b5b95", marker="D", ms=3.4, lw=1.5)
for x, y in zip(rel, studies):
    ax.annotate(str(y), (x, y), textcoords="offset points", xytext=(0, 6), ha="center", fontsize=5.8, color="#4b3f6e")
ax.set_xticks(rel); ax.set_xticklabels([f"P{n}" for n in rel])
ax.set_ylim(29, 47)
ax.set_ylabel("Native studies replayed")
ax.set_title("C · Study roster growth", loc="left", color=NAVY, fontweight="bold")
ax.grid(axis="y", color=LIGHT, lw=0.6); ax.set_axisbelow(True)
fig.tight_layout()
fig.savefig(FIG / "fig_replay_growth.pdf")
plt.close(fig)

# ===================================================================== EXTRA TABLES
def esc(s):
    return str(s).replace("_", r"\_").replace("%", r"\%").replace("&", r"\&").replace("#", r"\#")

def ttbreak(s):
    out = esc(s).replace("-", r"-\allowbreak{}").replace(":", r":\allowbreak{}")
    return r"\texttt{" + out + "}"

# full Post26 endpoint table (all 60 candidate contexts)
rows = []
for lane, vars_, summary, cycle in (("C", kid_var, kid, "L"), ("P", slp_var, slp, "L")):
    for r in vars_:
        ep = r["endpoint"]
        s = summary["endpoints"][ep]
        sc = s.get("scores", {}).get(cycle, {})
        cov = sc.get("coverage90")
        hier = sum(x.get("hierarchical", {}).get("rows", 0) for b in s.get("bands", {}).values() for x in b.get("evaluations", {}).values())
        rows.append((lane, ep, r["label"], r["study_role"].replace("_", " "), r["status"].replace("_", " "),
                     fnum(sc["rows"]) if sc.get("rows") is not None else "---",
                     f"{cov:.3f}" if isinstance(cov, (int, float)) else "---",
                     fnum(hier) if hier else "---"))
lines = [r"{\footnotesize\setlength{\tabcolsep}{3pt}", r"\begin{longtable}{@{}>{\raggedright\arraybackslash}p{0.4cm}>{\raggedright\arraybackslash}p{2.4cm}>{\raggedright\arraybackslash}p{3.3cm}>{\raggedright\arraybackslash}p{2.0cm}>{\raggedright\arraybackslash}p{2.3cm}rr@{}}",
         r"\caption{Complete Post26 candidate endpoint ledger: lane (C clinical, P phenotype), endpoint key, label, study family, disposition, held-out rows and empirical 90\% coverage where applicable.}\label{tab:post26full}\\",
         r"\toprule",
         r"L & Endpoint & Label & Family & Status & Rows & Cov. 90\% \\", r"\midrule", r"\endfirsthead",
         r"\toprule L & Endpoint & Label & Family & Status & Rows & Cov. 90\% \\ \midrule \endhead",
         r"\bottomrule \endfoot"]
for r in rows:
    lines.append((" & ".join(
        [esc(r[0]), ttbreak(r[1]), esc(r[2]), esc(r[3]),
         esc(r[4]), r[5], r[6]]) + r" \\"))
lines.append(r"\end{longtable}}")
(TAB / "tab_post26_full.tex").write_text("\n".join(lines) + "\n")

# native replay roster
native = v["native_conjugate_replay"]["studies"]
lines = [r"{\footnotesize", r"\begin{longtable}{@{}>{\raggedright\arraybackslash}p{0.80\linewidth}rr@{}}",
         fr"\caption{{All {len(native)} native conjugate studies replayed from the Post29 archive with model and native-call counts.}}\label{{tab:nativeroster}}\\",
         r"\toprule", r"Native study receipt & Models & Calls \\", r"\midrule",
         r"\endfirsthead", r"\toprule Native study receipt & Models & Calls \\ \midrule \endhead", r"\bottomrule \endfoot"]
for name, meta in sorted(native.items()):
    lines.append(f"{ttbreak(name)} & {meta['models']:,} & {meta['native_calls']:,} \\\\")
lines.append(r"\end{longtable}}")
(TAB / "tab_native_roster.tex").write_text("\n".join(lines) + "\n")

# notation table (static)
notation = r"""\begin{tabular}{@{}lp{0.78\linewidth}@{}}
\toprule
Symbol & Meaning \\
\midrule
$J$ & JSON document; $V(J)$ its occurrence set and $r$ its root \\
$b(v)$, $\pi(v)$, $\kappa(v)$ & ASCII token bytes, parent occurrence and key/index of occurrence $v$ \\
$\mathrm{ptr}(v)$ & RFC 6901 JSON pointer from parent links \\
$h(J)$ & SHA-256 digest of canonical reconstructed JSON \\
$\Phi_R$ & base FHIR $R$ catalog binding from pointer to element and type \\
$y_i$, $\theta$, $\sigma^2$ & observation, latent mean and observation variance \\
$A_{o,s}$ & GNN observation likelihood matrix; column $s$ is $P(o\mid s)$ \\
$B_{s',s,u}$ & GNN transition tensor; column $(s,u)$ is $P(s'\mid s,u)$ \\
$C_o$, $D_s$ & outcome-preference vector and initial-state prior; $D\in\Delta(\mathcal{S})$ \\
$q(s_t)$, $q^-(s_t)$ & filtering belief and one-step predicted belief over latent state $s_t$ \\
$\mu_0,\tau_0^2$ & Normal prior mean and variance (possibly donor-derived) \\
$\mu_n,\tau_n^2$ & Normal posterior mean and variance after $n$ observations \\
$\mathbf{n},\boldsymbol{\alpha}$ & category count vector and Dirichlet prior/posterior parameter \\
$m$, $m_b^\star$ & donor prior mass and tuned band-specific mass \\
$w_i$ & survey design weight of held-out participant $i$ \\
$\ell(\cdot)$ & log loss, coverage indicator or Brier score \\
$x_M$, $x_P$ & measured record-scope and reported phenotype-scope variables \\
$\mu_E(x_S)$ & exact separator message from evidence $E$ over separator scope $S$ \\
$q_E(x_P)$ & receiver posterior query after combining message and local conditional \\
$\mathcal{I}(X;Y)$ & mutual information between record and report scopes \\
$\mathcal{Q}(\mathcal{P})$ & profile qualification tuple (witnesses, validator, package, disposition) \\
\bottomrule
\end{tabular}"""
(TAB / "tab_notation.tex").write_text(notation + "\n")

print("Extra figures and tables generated.")
