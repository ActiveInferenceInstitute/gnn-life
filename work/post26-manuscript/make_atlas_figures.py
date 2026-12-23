"""Generate scholarship and verification figures from the Post26 hypertext evidence atlas."""
from pathlib import Path
import json, re
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, Circle, Rectangle, FancyArrowPatch
from matplotlib.lines import Line2D

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
OUT = ROOT / "outputs"
FIG = HERE / "figures"
TAB = HERE / "tables"
FIG.mkdir(exist_ok=True); TAB.mkdir(exist_ok=True)

html = (OUT / "gnn-life-coverage-post29.html").read_text(errors="replace")
m = re.search(r"<script>const D = (\{.*?\});\s*</script>", html, re.S)
assert m, "evidence atlas JSON not found"
D = json.loads(m.group(1))
R = D["report"]

NAVY="#1f3a5f"; TEAL="#2a8a73"; AMBER="#c7832b"; RED="#a84a4a"; GRAY="#7a8b88"; LIGHT="#e6f2ed"
BLUE="#4a6fa5"; MINT="#7fb5a5"; GOLD="#e4b363"; INK="#1c2e2b"
plt.rcParams.update({
    "font.family": "DejaVu Sans", "font.size": 7.2, "axes.titlesize": 8.0,
    "axes.labelsize": 6.8, "xtick.labelsize": 6.0, "ytick.labelsize": 6.0,
    "legend.fontsize": 6.0, "axes.spines.top": False, "axes.spines.right": False,
    "axes.edgecolor": "#516661", "pdf.fonttype": 42,
    "savefig.bbox": "tight", "savefig.pad_inches": 0.04,
})

def box(ax, x, y, w, h, fc="#ffffff", ec="#b9d6ce", lw=1.0, rad=0.014, z=2, alpha=1.0):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle=f"round,pad=0.004,rounding_size={rad}",
                                linewidth=lw, edgecolor=ec, facecolor=fc, alpha=alpha, zorder=z))

# =============================================================== FIELD REPLAY & ERROR FRONTIER
fr = R["field_replay"]
fam = fr["families"]
fam_items = sorted(fam.items(), key=lambda kv: kv[1])
short_fam = {
    "categorical": "Categorical", "deterministic": "Deterministic", "gamma_poisson": "Gamma–Poisson",
    "beta_bernoulli": "Beta–Bernoulli", "dirichlet_categorical": "Dirichlet–cat.",
    "gaussian": "Gaussian", "lognormal": "Log-normal",
}
roles = fr["roles"]
role_items = sorted(roles.items(), key=lambda kv: kv[1], reverse=True)[:10][::-1]
short_role = {
    "comparison_annotation": "comparison annot.", "trait_presence": "trait presence",
    "obsolete_term": "obsolete term", "sourced_comparative_link": "comparative link",
    "structured_value": "structured value", "occurrence": "occurrence",
    "multiplicity": "multiplicity", "observed_length": "observed length",
    "fixed_cardinality": "fixed cardinality", "anatomy_assigned": "anatomy assigned",
}

fig = plt.figure(figsize=(7.1, 2.7), dpi=200)
ax = fig.add_axes([0.125, 0.205, 0.225, 0.625])
labels = [short_fam.get(k, k) for k, v in fam_items]
vals = [v for k, v in fam_items]
colors = [{"Deterministic": "#5f6f85", "Categorical": TEAL, "Gamma–Poisson": BLUE,
           "Beta–Bernoulli": NAVY, "Dirichlet–cat.": AMBER,
           "Gaussian": "#5f9c8c", "Log-normal": RED}.get(l, TEAL) for l in labels]
y = np.arange(len(vals))
ax.barh(y, vals, color=colors, height=0.68, edgecolor="none")
ax.set_yticks(y); ax.set_yticklabels(labels, fontsize=5.6)
ax.set_xscale("log"); ax.set_xlim(1, 1.3e6)
for yi, v in zip(y, vals):
    ax.text(v * 1.28, yi, f"{v:,}", va="center", fontsize=5.2, color="#2a3d3a")
ax.set_xlabel("Replay cases (log scale)", fontsize=6.0)
ax.set_title("A · Field families (158,614 cases)", loc="left", fontsize=7.4, color=NAVY, fontweight="bold")
ax.grid(axis="x", color=LIGHT, lw=.5); ax.set_axisbelow(True)

ax = fig.add_axes([0.545, 0.205, 0.165, 0.625])
labels = [short_role.get(k, k) for k, v in role_items]
vals = [v for k, v in role_items]
y = np.arange(len(vals))
ax.hlines(y, 0, vals, color="#c9dcd5", lw=1.0)
ax.scatter(vals, y, s=15, color=AMBER, zorder=3, edgecolor="white", linewidth=.35)
for yi, v in zip(y, vals):
    ax.text(v + 900, yi, f"{v:,}", va="center", fontsize=4.9, color="#2a3d3a")
ax.set_yticks(y); ax.set_yticklabels(labels, fontsize=5.3)
ax.set_xlim(0, 52000)
ax.set_xlabel("Field count", fontsize=6.0)
ax.set_title("B · Semantic roles", loc="left", fontsize=7.4, color=NAVY, fontweight="bold")
ax.grid(axis="x", color=LIGHT, lw=.5); ax.set_axisbelow(True)

le = R["local_ehr"]["native"]; tp = R["temporal"]; ck = R["clinical"]["native"]; sl = R["phenotype"]["native"]
rows = [
    ("R4/R5 parity", 0.0, "0.0", TEAL),
    ("Field replay", fr["maximum_absolute_error"], f"{fr['maximum_absolute_error']:.1e}", AMBER),
    ("MIMIC enum.", le["numerical"]["max_enumeration_error"], "2.61e-15", NAVY),
    ("Temporal ctr.", tp["numerical"]["max_central_error"], "1.78e-15", NAVY),
    ("Temporal enum.", tp["numerical"]["max_enumeration_error"], "2.50e-15", NAVY),
    ("Kidney oracle", ck["maximum_oracle_error"], "8.88e-16", BLUE),
    ("Sleep oracle", sl["maximum_oracle_error"], "3.55e-15", BLUE),
]
ax = fig.add_axes([0.825, 0.205, 0.165, 0.625])
ys = np.arange(len(rows))[::-1]
errs = [max(v, 8e-18) for _, v, _, _ in rows]
cols = [c for _, _, _, c in rows]
ax.axvline(1e-10, color=RED, ls=(0, (3, 2)), lw=.9)
ax.text(1.7e-10, 6.35, "gate $10^{-10}$", color=RED, fontsize=5.2, rotation=90, va="top")
ax.scatter(errs, ys, s=26, color=cols, zorder=4, edgecolor="white", linewidth=.4)
for y, (name, v, lab, c) in zip(ys, rows):
    xpos = max(v, 8e-18)
    if v > 1e-13:
        ax.text(xpos * 0.48, y, lab, va="center", ha="right", fontsize=4.8, color="#2a3d3a")
    else:
        ax.text(xpos * 2.2, y, lab, va="center", ha="left", fontsize=4.8, color="#2a3d3a")
ax.set_xscale("log"); ax.set_xlim(5e-18, 2.5e-9)
ax.set_yticks(ys); ax.set_yticklabels([n for n, _, _, _ in rows], fontsize=5.4)
ax.set_xlabel("Max absolute error (log)", fontsize=6.0)
ax.set_title("C · Error frontier", loc="left", fontsize=7.4, color=NAVY, fontweight="bold")
ax.grid(axis="x", color=LIGHT, lw=.5); ax.set_axisbelow(True)

fig.text(0.125, 0.035, f"{fr['field_count']:,} fields · {fr['batches']} batches · max error {fr['maximum_absolute_error']:.1e}",
         fontsize=5.4, color="#3d5b55")
fig.text(0.545, 0.035, f"{fr['status']['native_verified']:,} native-verified · {fr['status']['constraint_checked']:,} constraints",
         fontsize=5.4, color="#3d5b55")
fig.savefig(FIG / "fig_field_replay.pdf"); fig.savefig(FIG / "fig_field_replay.png", dpi=220); plt.close(fig)

# =============================================================== LOCAL + TEMPORAL REPLAY
le = R["local_ehr"]; ln = le["native"]; tp = R["temporal"]
sc = D["ehr"]["scenarios"]
fig = plt.figure(figsize=(7.1, 2.6), dpi=200)

# Panel A infographic
ax = fig.add_axes([0.012, 0.07, 0.385, 0.85]); ax.set_xlim(0, 1); ax.set_ylim(0, 1); ax.axis("off")
ax.add_patch(Rectangle((0, 0), 1, 1, facecolor="#f7fbf9", edgecolor="none", zorder=0))
ax.text(0.0, 0.985, "A · MIMIC-IV FHIR demo local replay", fontsize=7.2, fontweight="bold", color=NAVY, va="top")
box(ax, .015, .565, .30, .285, fc="#eef6f3", ec=TEAL, lw=.9, z=2)
ax.text(.165, .800, "Local encounter", fontsize=5.4, fontweight="bold", ha="center", color=NAVY, zorder=4)
ax.text(.165, .715, "6 snapshots", fontsize=6.8, fontweight="bold", ha="center", color=TEAL, zorder=4)
ax.text(.165, .630, "6 selected assays\n16 lab observations", fontsize=4.9, ha="center", color="#1c2e2b", zorder=4)
box(ax, .35, .565, .30, .285, fc="#fbf3e6", ec=AMBER, lw=.9, z=2)
ax.text(.50, .800, "Strict GNN programs", fontsize=5.4, fontweight="bold", ha="center", color=NAVY, zorder=4)
ax.text(.50, .715, "6 programs", fontsize=6.8, fontweight="bold", ha="center", color=AMBER, zorder=4)
ax.text(.50, .630, "historical state\nlikelihoods", fontsize=4.9, ha="center", color="#1c2e2b", zorder=4)
box(ax, .685, .565, .30, .285, fc="#eef4f2", ec=BLUE, lw=.9, z=2)
ax.text(.835, .800, "Exact queries", fontsize=5.4, fontweight="bold", ha="center", color=NAVY, zorder=4)
ax.text(.835, .715, "42 queries", fontsize=6.8, fontweight="bold", ha="center", color=BLUE, zorder=4)
ax.text(.835, .630, "enumeration\nperformed", fontsize=4.9, ha="center", color="#1c2e2b", zorder=4)
for x0, x1 in ((.318, .346), (.652, .680)):
    ax.annotate("", xy=(x1, .707), xytext=(x0, .707), arrowprops=dict(arrowstyle="-|>", color=AMBER, lw=1.1))
box(ax, .015, .335, .97, .18, fc="white", ec="#b9d6ce", lw=.8, z=2)
ax.text(.03, .460, "Bundle|4.0.1 · HL7 Validator 7.0.10: conformant", fontsize=5.2, fontweight="bold", color="#1c2e2b", zorder=4)
ax.text(.03, .385, "central error 0.0 · enumeration error 2.61e-15 · ODbL-1.0 R4 demo", fontsize=4.9, color="#3d5b55", zorder=4)
ax.text(0.0, .205, "One eligible subject-disjoint encounter; raw identities and shifted origin omitted.",
        fontsize=4.7, color="#3d5b55")
ax.text(0.0, .095, "Source: PhysioNet MIMIC-IV Clinical Database Demo on FHIR 2.1.0 (R4).", fontsize=4.7, color=TEAL)

# Panel B temporal metrics
ax = fig.add_axes([0.42, 0.07, 0.235, 0.85]); ax.set_xlim(0, 1); ax.set_ylim(0, 1); ax.axis("off")
ax.add_patch(Rectangle((0, 0), 1, 1, facecolor="#f7fbf9", edgecolor="none", zorder=0))
ax.text(0.0, 0.985, "B · Temporal replay", fontsize=7.2, fontweight="bold", color=NAVY, va="top")
tiles = [("10", "snapshots", TEAL), ("50", "strict programs", NAVY), ("492", "exact queries", BLUE),
         ("20", "message checks", AMBER), ("1.78e-15", "max central error", "#5f9c8c"), ("0.0", "max R4/R5 error", "#5f6f85")]
for i, (val, lab, col) in enumerate(tiles):
    cx = i % 2; cy = i // 2
    x = .01 + cx * .50; y = .64 - cy * .215
    box(ax, x, y, .47, .185, fc="white", ec="#c5dcd5", lw=.8, z=2)
    ax.text(x + .235, y + .123, val, fontsize=8.7, fontweight="bold", ha="center", va="center", color=col, zorder=4)
    ax.text(x + .235, y + .046, lab, fontsize=4.8, ha="center", va="center", color="#3d5b55", zorder=4)
ax.text(.01, .115, "Max enum. error 2.50e-15 · releases R4 and R5.", fontsize=4.8, color="#3d5b55")
ax.text(.01, .035, "10 snapshots; linked cooperative message checks.", fontsize=4.6, color="#3d5b55")

# Panel C synthetic scenario
ax = fig.add_axes([0.760, 0.175, 0.220, 0.72])
snaps = sc[0]["snapshots"]; snaps5 = sc[1]["snapshots"]
x = np.arange(len(snaps))
active_r4 = [s["active_claims"] for s in snaps]
active_r5 = [s["active_claims"] for s in snaps5]
ax.plot(x, active_r4, color=NAVY, lw=2.1, marker="o", ms=3.8, zorder=3, label="R4")
ax.plot(x, active_r5, color=AMBER, lw=1.2, ls=(0, (2, 1.5)), marker="s", ms=4.6, mfc="none", mew=1.1, zorder=4, label="R5")
for xi, yi in zip(x, active_r4):
    ax.annotate(str(yi), (xi, yi), textcoords="offset points", xytext=(0, 7), ha="center", fontsize=5.3, color=NAVY)
arrivals = [len(s["arrivals"]) for s in snaps]
ax.set_xticks(x); ax.set_xticklabels([f"S{i+1}" for i in x], fontsize=5.6)
ax.set_ylim(0, 20)
ax.set_ylabel("Active claims", fontsize=5.8, labelpad=2)
ax.set_title("C · Synthetic R4/R5 scenario", loc="left", fontsize=7.1, color=NAVY, fontweight="bold")
ax.grid(axis="y", color=LIGHT, lw=.5); ax.set_axisbelow(True)
ax.legend(frameon=False, loc="upper left", handlelength=1.5, fontsize=5.0, ncol=2, columnspacing=.7)
fig.text(0.760, 0.035, f"Arrivals: {', '.join(map(str, arrivals))}; R4/R5 coincide exactly.",
         fontsize=4.6, color="#3d5b55")
fig.savefig(FIG / "fig_local_temporal.pdf"); fig.savefig(FIG / "fig_local_temporal.png", dpi=220); plt.close(fig)

# =============================================================== SOURCE / EVIDENCE TABLE
def esc(s):
    return str(s).replace("_", r"\_").replace("%", r"\%").replace("&", r"\&").replace("#", r"\#")

fhir = R["fhir"]; local = R["local_ehr"]; coop = R["cooperation"]; fr = R["field_replay"]
rows = [
    (r"FHIR R4 4.0.1 / R5 5.0.0 \citep{hl7fhirr4,hl7fhirr5}",
     "649 + 295 definitions; 12,927 + 15,312 elements",
     r"Base catalogs; reversible field graphs; typed projections",
     r"924/933 exact targets; base typed round-trips"),
    (r"HL7 FHIR Validator 7.0.10 \citep{hl7validator}",
     "official Java validator; pinned packages",
     r"Profile admission; positive/fault witness pairs",
     r"924 exact + 4 official 5.4.1 successor editions"),
    (r"LOINC \citep{loinc}; UCUM \citep{ucum}",
     "observation codes; units",
     r"Observation code and unit semantics; typed values",
     r"118,200 kidney + 392,430 condition reconstructions"),
    (r"openEHR RM 1.1.0 \citep{openehr}; OMOP CDM 5.4 \citep{omop}",
     "typed JSON index; PERSON projection",
     r"Bounded secondary record adapters",
     r"Base JSON preserved verbatim; scope-limited"),
    (r"HPO \citep{robinson2010hpo}; DPO \citep{dpo}; HAO \citep{hao}; PATO \citep{pato}; uPheno \citep{upheno}",
     "20,606; 257; 2,596; 2,847; 54,198 terms",
     r"Phenotype ontology imports; explicit relationship index",
     r"OBO, OBO Graphs JSON, OWL RDF/XML source bytes"),
    (r"GA4GH Phenopackets v2 \citep{phenopackets}",
     "75 messages; 302 fields",
     r"Patient-level phenotype exchange and evidence",
     r"99,964 sleep + 87,464 weight value round-trips"),
    (r"NHANES 2001--2023 waves \citep{nhanes,nhanesanalytic}",
     "participant-disjoint development/held-out cycles",
     r"Survey-weighted cohort evidence and calibration",
     r"665 evaluated contexts; 908,454 held-out rows"),
    (r"MIMIC-IV FHIR demo 2.1.0 \citep{mimicfhir2025,bennett2023mimicfhir}",
     "open R4 de-identified encounter; 6 snapshots",
     r"Local EHR timeline with separate state likelihoods",
     r"16 labs; 6 programs; 42 queries; Bundle conformant"),
    (r"Julia 1.13.4 \citep{bezanson2017julia}; RxInfer.jl 6.1.0 \citep{rxinfer}",
     "pinned offline manifest",
     r"Native conjugate and factor-graph execution",
     r"34,422 models; 28,239 fields; max error $2\times10^{-12}$"),
]
lines = [r"\begin{tabular}{@{}>{\raggedright\arraybackslash}p{0.235\linewidth}>{\raggedright\arraybackslash}p{0.205\linewidth}>{\raggedright\arraybackslash}p{0.22\linewidth}>{\raggedright\arraybackslash}p{0.255\linewidth}@{}}",
         r"\toprule", r"Resource & Pinned scope & Role in GNN Life & Verified evidence \\", r"\midrule"]
for r in rows:
    lines.append(" & ".join(r) + r" \\")
lines += [r"\bottomrule", r"\end{tabular}"]
(TAB / "tab_sources.tex").write_text("\n".join(lines) + "\n")
print("atlas figures and source table generated")

# =============================================================== ALL-BENCHMARK COOPERATION ATLAS
coops = [
    ("Adiposity / self-report", 5647, R["cooperation_weight"]["heldout_results"]["measure"]["contrasts"]["both_minus_absent"],
     R["cooperation_weight"]["heldout_results"]["report"]["contrasts"]["report_minus_absent"]),
    ("Cotinine / smoking", 5513, R["cooperation_cotinine"]["heldout_results"]["measure"]["contrasts"]["both_minus_absent"],
     R["cooperation_cotinine"]["heldout_results"]["report"]["contrasts"]["report_minus_absent"]),
    ("Glycohemoglobin / diabetes report", 5767, R["cooperation_glycemia"]["paired_results"]["record-to-phenotype"]["conditioned_minus_marginal"],
     R["cooperation_glycemia"]["paired_results"]["phenotype-to-record"]["conditioned_minus_marginal"]),
    ("Bilateral hearing / report", 2672, R["cooperation_hearing"]["heldout_results"]["record-to-phenotype"]["contrasts"]["bilateral_minus_absent"],
     R["cooperation_hearing"]["heldout_results"]["phenotype-to-record"]["contrasts"]["interview_minus_absent"]),
    ("Dentition / oral health report", 7039, R["cooperation_dental"]["heldout_results"]["record-to-phenotype"]["exact_minus_absent"],
     R["cooperation_dental"]["heldout_results"]["phenotype-to-record"]["exact_minus_absent"]),
    ("Systolic BP / reported history", 5853, R["cooperation"]["paired_results"]["record-to-phenotype"]["conditioned_minus_marginal"],
     R["cooperation"]["paired_results"]["phenotype-to-record"]["conditioned_minus_marginal"]),
    ("Lipids / reported cholesterol", 5465, R["cooperation_lipids"]["heldout_results"]["measure"]["contrasts"]["both_minus_absent"],
     R["cooperation_lipids"]["heldout_results"]["report"]["contrasts"]["report_minus_absent"]),
    ("Urine ACR / kidney report", 5901, R["cooperation_renal"]["heldout_results"]["measure"]["contrasts"]["both_minus_absent"],
     R["cooperation_renal"]["heldout_results"]["report"]["contrasts"]["report_minus_absent"]),
    ("Spirometry / asthma history", 3709, R["cooperation_spirometry"]["heldout_results"]["measure"]["contrasts"]["both_minus_absent"],
     R["cooperation_spirometry"]["heldout_results"]["report"]["contrasts"]["report_minus_absent"]),
]
max_dir_diff = max(abs(a["estimate"] - b["estimate"]) for _, _, a, b in coops)
max_ci_diff = max(max(abs(a["low95"] - b["low95"]), abs(a["high95"] - b["high95"])) for _, _, a, b in coops)

fig = plt.figure(figsize=(7.1, 3.05), dpi=220)
ax = fig.add_axes([0.265, 0.17, 0.455, 0.72])
ys = np.arange(len(coops))[::-1]
for y, (name, n, a, b) in zip(ys, coops):
    ax.plot([a["low95"], a["high95"]], [y, y], color=TEAL, lw=2.0, solid_capstyle="round", zorder=2)
    ax.plot([b["low95"], b["high95"]], [y, y], color=AMBER, lw=1.0, ls=(0, (2, 1.5)), zorder=3)
    ax.scatter([a["estimate"]], [y], s=24, color=TEAL, zorder=4, edgecolor="white", linewidth=.35)
    ax.scatter([b["estimate"]], [y], s=42, facecolors="none", edgecolors=AMBER, marker="D", linewidth=.9, zorder=5)
ax.axvline(0, color="#516661", lw=.7, ls=":")
ax.set_yticks(ys); ax.set_yticklabels([f"{name}  (n={n:,})" for name, n, _, _ in coops], fontsize=5.7)
ax.set_xlim(-0.445, 0.035)
ax.set_xlabel("Paired log-loss difference (full evidence − absent; negative favors evidence)", fontsize=6.2)
ax.set_title("A · Full-evidence gain across nine exchange benchmarks", loc="left", fontsize=7.6, color=NAVY, fontweight="bold")
ax.grid(axis="x", color=LIGHT, lw=.5); ax.set_axisbelow(True)
ax.legend([Line2D([0],[0], color=TEAL, lw=2.0, marker="o", ms=3.5, mfc=TEAL, mec="white"),
           Line2D([0],[0], color=AMBER, lw=1.0, ls=(0,(2,1.5)), marker="D", ms=4.0, mfc="none", mec=AMBER)],
          ["record → phenotype", "phenotype → record"], frameon=False, loc="lower left", fontsize=5.2,
          handlelength=1.6, borderaxespad=.2)
ax.text(0.985, 0.975, f"directions coincide: max |Δ| = {max_dir_diff:.1e}", transform=ax.transAxes,
        ha="right", va="top", fontsize=5.1, color="#3d5b55")

ax = fig.add_axes([0.79, 0.17, 0.20, 0.72])
ns = np.array([n for _, n, _, _ in coops]); es = np.array([abs(a["estimate"]) for _, _, a, _ in coops])
short = ["Adiposity", "Cotinine", "Glycemia", "Hearing", "Dental", "BP", "Lipids", "Renal", "Spirometry"]
cols = [AMBER if e > .1 else (TEAL if e > .02 else "#8fa8cc") for e in es]
ax.scatter(ns, es, s=36, color=cols, edgecolor="white", linewidth=.5, zorder=4)
for name, x, y in zip(short, ns, es):
    off = (5, 5) if name not in ("Glycemia", "Dental") else (5, -9)
    ax.annotate(name, (x, y), textcoords="offset points", xytext=off, fontsize=4.9, color="#1c2e2b")
ax.set_yscale("log"); ax.set_ylim(0.0025, 0.9); ax.set_xlim(2000, 8600)
ax.set_xlabel("Held-out participants", fontsize=5.9)
ax.set_ylabel("|Paired log-loss difference| (log)", fontsize=5.5)
ax.set_title("B · Effect vs. sample size", loc="left", fontsize=7.2, color=NAVY, fontweight="bold")
ax.grid(axis="y", color=LIGHT, lw=.5); ax.set_axisbelow(True)
ax.tick_params(axis="both", labelsize=5.1)
fig.savefig(FIG / "fig_cooperation.pdf"); fig.savefig(FIG / "fig_cooperation.png", dpi=220); plt.close(fig)
print(f"cooperation atlas: {len(coops)} benchmarks; max directional diff {max_dir_diff:.2e}; max CI diff {max_ci_diff:.2e}")
