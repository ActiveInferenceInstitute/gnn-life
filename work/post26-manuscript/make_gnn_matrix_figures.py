"""Generate GNN state-space matrix and GNN record-corpus figures from local source models."""
from pathlib import Path
import re, collections
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, Circle, FancyArrowPatch, Rectangle
from matplotlib.colors import LinearSegmentedColormap

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
WORK = ROOT / "work"
FIG = HERE / "figures"
FIG.mkdir(exist_ok=True)

NAVY = "#1f3a5f"; DARK = "#0a1f33"; TEAL = "#2a8a73"; AMBER = "#c7832b"
RED = "#a84a4a"; GRAY = "#7a8b88"; LIGHT = "#e6f2ed"; INK = "#1c2e2b"
plt.rcParams.update({
    "font.family": "DejaVu Sans", "font.size": 7.0, "axes.titlesize": 7.8,
    "axes.labelsize": 6.4, "xtick.labelsize": 5.6, "ytick.labelsize": 5.6,
    "legend.fontsize": 5.6, "axes.spines.top": False, "axes.spines.right": False,
    "axes.edgecolor": "#516661", "pdf.fonttype": 42,
    "savefig.bbox": "tight", "savefig.pad_inches": 0.04,
})

def box(ax, x, y, w, h, fc="#ffffff", ec="#b9d6ce", lw=1.0, rad=0.014, z=2, alpha=1.0, ls="-"):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle=f"round,pad=0.004,rounding_size={rad}",
                                linewidth=lw, edgecolor=ec, facecolor=fc, alpha=alpha, zorder=z, linestyle=ls))

def parse_vec(txt, name):
    m = re.search(rf"^\s*{re.escape(name)}\s*=\s*\{{([^}}]+)\}}", txt, re.M)
    if not m:
        raise KeyError(name)
    return np.array([float(x) for x in m.group(1).split(",")])

def parse_mat(txt, name):
    m = re.search(rf"^\s*{re.escape(name)}\s*=\s*\{{(.*?)\}}\s*$", txt, re.M | re.S)
    if not m:
        raise KeyError(name)
    row_strs = re.findall(r"\{([^}]+)\}", m.group(1))
    return np.array([[float(x) for x in r.split(",")] for r in row_strs])

rec_txt = (WORK / "gnn-domain-life-healthcare-record/models/record.longitudinal.gnn.md").read_text()
coop_txt = (WORK / "cooperation/longitudinal.gnn.md").read_text()
rec_A, rec_B, rec_D = parse_mat(rec_txt, "A"), parse_mat(rec_txt, "B"), parse_vec(rec_txt, "D")
co_A, co_B, co_K, co_L, co_D = (parse_mat(coop_txt, "A"), parse_mat(coop_txt, "B"),
                                parse_mat(coop_txt, "K"), parse_mat(coop_txt, "L_exam"), parse_vec(coop_txt, "D"))

phen = {}
for name in ["human", "drosophila", "ant", "bee"]:
    t = (WORK / f"gnn-domain-life-phenotype/studies/{name}.gnn.md").read_text()
    phen[name] = (parse_mat(t, "A"), parse_vec(t, "D"))

# =============================================================== FIGURE: STATE-SPACE ANATOMY
fig = plt.figure(figsize=(7.1, 3.35), dpi=220)

# Panel A: record anatomy
ax = fig.add_axes([0.012, 0.04, 0.335, 0.90]); ax.set_xlim(0, 1); ax.set_ylim(0, 1); ax.axis("off")
ax.add_patch(Rectangle((0, 0), 1, 1, facecolor="#f7fbf9", edgecolor="none", zorder=0))
ax.text(0.0, 0.985, "A · GNN model record", fontsize=7.6, fontweight="bold", color=NAVY, va="top")
ax.text(0.0, 0.925, "record.longitudinal.gnn.md", fontsize=5.5, color="#3d5b55", family="DejaVu Sans Mono", va="top")
box(ax, .012, .08, .976, .80, fc="white", ec="#b9d6ce", lw=.9, z=2)
lines = [
    ("## GNNSection  ActInfPOMDP", "#5f6f85", False),
    ("## StateSpaceBlock", NAVY, True),
    ("   s[2]  o[2]", INK, False),
    ("   A[2,2]  B[2,2]  D[2]", INK, False),
    ("## Connections", NAVY, True),
    ("   D>s  s>o  A>o  B>s", INK, False),
    ("## Equations", NAVY, True),
    ("   P(o_t | s_t) = A", INK, False),
    ("   P(s_t | s_{t-1}) = B", INK, False),
    ("   P(s_0) = D", INK, False),
    ("## Time  Dynamic · Horizon 3", NAVY, True),
]
yy = .84
for txt, col, bold in lines:
    ax.text(.032, yy, txt, fontsize=5.2, color=col, family="DejaVu Sans Mono",
            fontweight="bold" if bold else "normal", va="center", zorder=4)
    yy -= .058
ax.text(.032, .105, "sections → executable GNN renderer → receipt", fontsize=5.0, color="#3d5b55", zorder=4)

# Panel B: actual matrix heatmaps
cmap = LinearSegmentedColormap.from_list("m", ["#f6fbf9", "#9ed7c6", "#2a8a73", "#1f3a5f"])
fig.text(.352, 0.985, "B · State-space matrices", fontsize=7.6, fontweight="bold", color=NAVY, va="top")
hms = [("record A", rec_A), ("record B", rec_B), ("coop. A", co_A), ("coop. B", co_B)]
for k, (title, M) in enumerate(hms):
    cx = k % 2; cy = k // 2
    left = .368 + cx * .145; bottom = .50 - cy * .345
    a = fig.add_axes([left, bottom, .078, .18])
    a.imshow(M, cmap=cmap, vmin=0, vmax=1, origin="upper")
    a.set_xticks([0, 1]); a.set_yticks([0, 1])
    a.set_xticklabels(["0", "1"], fontsize=4.7); a.set_yticklabels(["0", "1"], fontsize=4.7)
    a.tick_params(length=0, pad=1)
    for sp in a.spines.values(): sp.set_visible(False)
    for i in range(2):
        for j in range(2):
            a.text(j, i, f"{M[i, j]:.2f}", ha="center", va="center", fontsize=5.2,
                   color="white" if M[i, j] > .62 else INK)
    fig.text(left + .039, bottom + .225, title, ha="center", fontsize=5.2, color=NAVY, fontweight="bold")
    fig.text(left + .039, bottom - .055, "columns sum to 1", ha="center", fontsize=4.5, color="#3d5b55")
fig.text(.503, 0.035, "rows: child outcome 0/1   ·   columns: parent state 0/1", ha="center",
         fontsize=4.8, color="#3d5b55")

# Panel C: unrolled factor graph
ax = fig.add_axes([0.655, 0.04, 0.335, 0.90]); ax.set_xlim(0, 1); ax.set_ylim(0, 1); ax.axis("off")
ax.add_patch(Rectangle((0, 0), 1, 1, facecolor="#f7fbf9", edgecolor="none", zorder=0))
ax.text(0.0, 0.985, "C · Unrolled state space", fontsize=7.6, fontweight="bold", color=NAVY, va="top")
# latent chain
sx = [.18, .50, .82]; sy = .77
for i, x in enumerate(sx):
    ax.add_patch(Circle((x, sy), .042, color=NAVY, zorder=4))
    ax.text(x, sy, f"s{i}", color="white", fontsize=6.2, fontweight="bold", ha="center", va="center", zorder=5)
for i in range(2):
    ax.annotate("", xy=(sx[i+1]-.045, sy), xytext=(sx[i]+.045, sy),
                arrowprops=dict(arrowstyle="-|>", color=TEAL, lw=1.2, shrinkA=0, shrinkB=0), zorder=3)
    ax.text((sx[i]+sx[i+1])/2, sy+.055, "B", color=TEAL, fontsize=5.6, fontweight="bold", ha="center")
# prior D
ax.annotate("", xy=(sx[0]-.045, sy), xytext=(.01, sy), arrowprops=dict(arrowstyle="-|>", color=AMBER, lw=1.2), zorder=3)
ax.text(.025, sy+.055, "D", color=AMBER, fontsize=5.8, fontweight="bold")
# observations
oy = .53
for i, x in enumerate(sx):
    ax.add_patch(Circle((x, oy), .038, color="#e6f2ed", ec=TEAL, lw=1.0, zorder=4))
    ax.text(x, oy, f"o{i}", color=NAVY, fontsize=6.0, fontweight="bold", ha="center", va="center", zorder=5)
    ax.annotate("", xy=(x, oy+.040), xytext=(x, sy-.044), arrowprops=dict(arrowstyle="-|>", color="#7fb5a5", lw=1.0), zorder=2)
    ax.text(x+.025, (oy+sy)/2, "A", color="#4f8f7c", fontsize=5.4, fontweight="bold")
# preference C dashed
ax.add_patch(Circle((.935, oy), .032, color=AMBER, zorder=5))
ax.text(.935, oy, "C", color="white", fontsize=5.6, fontweight="bold", ha="center", va="center", zorder=6)
ax.annotate("", xy=(.868, oy), xytext=(.902, oy), arrowprops=dict(arrowstyle="-|>", color=AMBER, lw=1.0, ls=(0, (3, 2))), zorder=3)
ax.text(.935, oy-.078, "preference", color="#3d5b55", fontsize=4.7, ha="center")
# recursion box
box(ax, .01, .08, .97, .30, fc="white", ec="#c5dcd5", lw=.8, z=2)
ax.text(.03, .335, "Filtering recursion", fontsize=5.8, fontweight="bold", color=NAVY, zorder=4)
ax.text(.03, .275, r"$q(s_t\mid o_{1:t}) \;\propto\; A_{o_t,s_t}\sum_{s_{t-1}} B_{s_t,s_{t-1}}\,q(s_{t-1})$",
        fontsize=5.8, color=INK, zorder=4)
ax.text(.03, .195, r"$q(s_{t+1}) \;=\; \sum_{s_t} B_{s_{t+1},s_t}\,q(s_t)$",
        fontsize=5.8, color=INK, zorder=4)
ax.text(.03, .115, "column-stochastic A, B, D  →  exact simplex messages", fontsize=4.9, color="#3d5b55", zorder=4)

fig.savefig(FIG / "fig_gnn_statespace.pdf"); fig.savefig(FIG / "fig_gnn_statespace.png", dpi=220); plt.close(fig)

# =============================================================== CORPUS STATS
files = list(WORK.rglob("*.gnn.md"))
sec = collections.Counter(); ranks = collections.Counter(); canonical = collections.Counter()
for p in files:
    t = p.read_text(errors="replace")
    for m in re.finditer(r"^##\s+(\S.*)$", t, re.M):
        sec[m.group(1).strip()] += 1
    m = re.search(r"^## StateSpaceBlock\s*\n(.*?)(?=^## |\Z)", t, re.M | re.S)
    if m:
        for line in m.group(1).splitlines():
            mm = re.match(r"([A-Za-z_]\w*)\[([^\]]+)\]", line.strip())
            if mm:
                dims = [d.strip() for d in mm.group(2).split(",") if d.strip() and not d.strip().startswith("type=")]
                ranks[len(dims)] += 1
                if mm.group(1) in {"A", "B", "C", "D"}:
                    canonical[mm.group(1)] += 1

n_records = len(files)
sec_items = [
    ("StateSpaceBlock", sec["StateSpaceBlock"]), ("Connections", sec["Connections"]),
    ("ModelName / Annotation", sec["ModelName"]), ("InitialParameterization", sec["InitialParameterization"]),
    ("Time / Footer", sec["Time"]), ("OntologyAnnotation", sec["ActInfOntologyAnnotation"]),
    ("Equations", sec["Equations"]), ("JointFactors", sec["JointFactors"]),
    ("ProbabilisticFields", sec["ProbabilisticFields"]),
][::-1]
fig = plt.figure(figsize=(7.1, 2.65), dpi=220)

ax = fig.add_axes([0.175, 0.19, 0.235, 0.69])
labels = [k for k, v in sec_items]; vals = [v for k, v in sec_items]
cols = [TEAL if v > 2000 else (AMBER if v > 500 else "#8fa8cc") for v in vals]
y = np.arange(len(vals))
ax.barh(y, vals, color=cols, height=.68, edgecolor="none")
ax.set_yticks(y); ax.set_yticklabels(labels, fontsize=5.3)
ax.set_xscale("log"); ax.set_xlim(1, 7000)
for yi, v in zip(y, vals):
    ax.text(v * 1.28, yi, f"{v:,}", va="center", fontsize=4.8, color="#2a3d3a")
ax.set_xlabel("Records containing section (log)", fontsize=5.8)
ax.set_title(f"A · Section coverage ({n_records:,} records)", loc="left", fontsize=7.2, color=NAVY, fontweight="bold")
ax.grid(axis="x", color=LIGHT, lw=.5); ax.set_axisbelow(True)

# Panel B ranks + canonical matrix tally
ax = fig.add_axes([0.50, 0.19, 0.19, 0.69])
rank_labels = ["1-D vector\n(state/obs)", "2-D matrix\n(likelihood/etc.)"]
rank_vals = [ranks[1], ranks[2]]
bars = ax.bar([0, 1], rank_vals, color=[NAVY, AMBER], width=.62)
ax.set_yscale("log"); ax.set_ylim(100, 4e6)
ax.set_xticks([0, 1]); ax.set_xticklabels(rank_labels, fontsize=5.1)
for i, v in enumerate(rank_vals):
    ax.text(i, v * 1.35, f"{v:,}", ha="center", fontsize=5.0, color="#2a3d3a")
ax.set_ylabel("Declarations (log)", fontsize=5.8)
ax.set_title("B · Declared tensor rank", loc="left", fontsize=7.2, color=NAVY, fontweight="bold")
ax.grid(axis="y", color=LIGHT, lw=.5); ax.set_axisbelow(True)
ax.text(0.0, -0.30, f"Explicit canonical blocks: A={canonical['A']} · B={canonical['B']} · C={canonical['C']} · D={canonical['D']}",
        transform=ax.transAxes, fontsize=4.8, color="#3d5b55")

# Panel C D initial priors
ax = fig.add_axes([0.765, 0.19, 0.225, 0.69])
pri_names = ["Human", "Drosophila", "Ant", "Bee", "Record long.", "Cooperation"]
pri_vecs = [phen["human"][1], phen["drosophila"][1], phen["ant"][1], phen["bee"][1], rec_D, co_D]
y = np.arange(len(pri_names))[::-1]
left = np.zeros(len(pri_names))
for state_i, col in ((0, TEAL), (1, AMBER)):
    vals_s = np.array([v[state_i] for v in pri_vecs])
    ax.barh(y, vals_s, left=left, color=col, height=.62, edgecolor="white", lw=.4)
    for yi, l, v in zip(y, left, vals_s):
        if v > .12:
            ax.text(l + v/2, yi, f"{v:.2f}", ha="center", va="center", fontsize=4.5,
                    color="white" if col == TEAL or state_i == 1 else INK)
    left += vals_s
ax.set_yticks(y); ax.set_yticklabels(pri_names, fontsize=5.2)
ax.set_xlim(0, 1); ax.set_xlabel("Prior probability", fontsize=5.8)
ax.set_title("C · Initial-state priors $D$", loc="left", fontsize=7.2, color=NAVY, fontweight="bold")
ax.grid(axis="x", color=LIGHT, lw=.5); ax.set_axisbelow(True)
ax.text(0.0, -0.32, "teal: state index 0   amber: state index 1 (axis labels model-specific)", transform=ax.transAxes,
        fontsize=4.7, color="#3d5b55")
fig.savefig(FIG / "fig_gnn_record_corpus.pdf"); fig.savefig(FIG / "fig_gnn_record_corpus.png", dpi=220); plt.close(fig)

print(f"corpus: {n_records} GNN records; sections={dict(sec)}; ranks={dict(ranks)}; canonical={dict(canonical)}")

# =============================================================== COOPERATION MATRIX ATLAS (SUPPLEMENT)
fig = plt.figure(figsize=(7.1, 2.35), dpi=220)
fig.text(0.012, 0.975, "Cooperation state-space matrix atlas (work/cooperation/longitudinal.gnn.md)",
         fontsize=8.0, fontweight="bold", color=NAVY, va="top")
cmaps = [("A · record likelihood", co_A, "P(o|s)"), ("B · transition", co_B, "P(s'|s)"),
         ("K · phenotype transition", co_K, "P(h|s)"), ("L_exam · exam likelihood", co_L, "P(rep|h)")]
for k, (title, M, lab) in enumerate(cmaps):
    left = 0.045 + k * 0.238
    a = fig.add_axes([left, 0.37, 0.135, 0.38])
    a.imshow(M, cmap=cmap, vmin=0, vmax=1, origin="upper")
    a.set_xticks([0, 1]); a.set_yticks([0, 1])
    a.set_xticklabels(["0", "1"], fontsize=5.2); a.set_yticklabels(["0", "1"], fontsize=5.2)
    a.tick_params(length=0, pad=1)
    for sp in a.spines.values(): sp.set_visible(False)
    for i in range(2):
        for j in range(2):
            a.text(j, i, f"{M[i, j]:.2f}", ha="center", va="center", fontsize=5.8,
                   color="white" if M[i, j] > .62 else INK)
    fig.text(left + .0675, .865, title, ha="center", fontsize=5.8, color=NAVY, fontweight="bold")
    fig.text(left + .0675, .812, lab + "  ·  col. sums = 1", ha="center", fontsize=4.7, color="#3d5b55")

# D and query-cost bars
ax = fig.add_axes([0.055, 0.05, 0.43, 0.15])
ax.barh([0, 1], co_D[::-1], color=[AMBER, TEAL], height=.55)
ax.set_yticks([0, 1]); ax.set_yticklabels(["state 1", "state 0"], fontsize=5.0)
ax.set_xlim(0, 1); ax.set_xticks([0, .5, 1]); ax.tick_params(axis="x", labelsize=4.8, length=2)
for i, v in enumerate(co_D[::-1]):
    ax.text(v + .02, i, f"{v:.2f}", va="center", fontsize=5.0, color=INK)
ax.set_title("D · initial-state prior", loc="left", fontsize=5.8, color=NAVY, fontweight="bold")
for sp in ["top", "right", "left"]: ax.spines[sp].set_visible(False)

ax = fig.add_axes([0.58, 0.05, 0.39, 0.15])
cost = np.array([0.28, 0.06])
ax.barh([1, 0], cost, color=[BLUE if False else "#4a6fa5", "#8fa8cc"], height=.55)
ax.set_xlim(0, .35)
ax.set_yticks([0, 1]); ax.set_yticklabels(["phenotype exam", "record exam"], fontsize=5.0)
for i, v in enumerate(cost[::-1]):
    ax.text(v + .008, i, f"{v:.2f}", va="center", fontsize=5.0, color=INK)
ax.set_title("query_cost · policy input (argmax info − cost)", loc="left", fontsize=5.8, color=NAVY, fontweight="bold")
ax.tick_params(axis="x", labelsize=4.8, length=2)
for sp in ["top", "right", "left"]: ax.spines[sp].set_visible(False)

fig.savefig(FIG / "fig_gnn_matrix_atlas.pdf"); fig.savefig(FIG / "fig_gnn_matrix_atlas.png", dpi=220); plt.close(fig)
