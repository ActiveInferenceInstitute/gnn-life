"""Generate publication figures and LaTeX tables for the GNN Life Post29 manuscript."""

from collections import Counter, defaultdict
from hashlib import sha256
import json
from pathlib import Path
import math

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Patch

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
OUTPUTS = ROOT / "outputs"
WORK = ROOT / "work"
FIG = HERE / "figures"
TAB = HERE / "tables"
FIG.mkdir(exist_ok=True)
TAB.mkdir(exist_ok=True)

NAVY = "#1f3a5f"
TEAL = "#2a8a73"
AMBER = "#c7832b"
RED = "#a84a4a"
GRAY = "#7a8b88"
LIGHT = "#dfece8"
PURPLE = "#6b5b95"

plt.rcParams.update({
    "font.family": "DejaVu Sans",
    "font.size": 8.3,
    "axes.titlesize": 9.3,
    "axes.labelsize": 8.2,
    "xtick.labelsize": 7.4,
    "ytick.labelsize": 7.4,
    "legend.fontsize": 7.2,
    "axes.spines.top": False,
    "axes.spines.right": False,
    "axes.edgecolor": "#516661",
    "axes.labelcolor": "#1c2e2b",
    "xtick.color": "#314b46",
    "ytick.color": "#314b46",
    "pdf.fonttype": 42,
    "savefig.bbox": "tight",
    "savefig.pad_inches": 0.05,
})


def read(path):
    return json.loads(Path(path).read_bytes())


q = read(OUTPUTS / "gnn-life-qualification-post29.json")
v = read(OUTPUTS / "gnn-life-verification-post29.json")
h = read(OUTPUTS / "gnn-life-handoff-post29.json")
kid = read(WORK / "post26/public/clinical/summary.json")
slp = read(WORK / "post26/public/phenotype/summary.json")
kid_var = read(WORK / "post26/public/clinical/variable-status.json")
slp_var = read(WORK / "post26/public/phenotype/variable-status.json")

# ------------------------------------------------------------------ figure 1
posts = list(range(21, 30))
contexts, new_programs, cumulative_programs = [], [], []
for n in posts:
    p = read(OUTPUTS / f"gnn-life-qualification-post{n}.json")
    contexts.append(p["registry"]["statuses"]["held_out_outcome_context"])
    cumulative_programs.append(p["cumulative_gnn_programs"])
    new_programs.append(p["new_gnn_programs"])
fig, axes = plt.subplots(1, 2, figsize=(6.9, 2.5))
ax = axes[0]
ax.plot(posts, contexts, color=NAVY, lw=1.8, marker="o", ms=4.6, mfc="white", mew=1.6)
ax.fill_between(posts, contexts, 7600, color=NAVY, alpha=0.07)
for x, y in zip(posts, contexts):
    ax.annotate(f"{y:,}", (x, y), textcoords="offset points", xytext=(0, 7), ha="center", fontsize=6.8, color="#223b36")
ax.set_xticks(posts)
ax.set_xticklabels([f"P{n}" for n in posts])
ax.set_ylim(7590, 8250)
ax.set_ylabel("Cumulative held-out outcome contexts")
ax.set_title("A · Verified coverage ledger", loc="left", color=NAVY, fontweight="bold")
ax.grid(axis="y", color=LIGHT, lw=0.7)
ax.set_axisbelow(True)
ax = axes[1]
bars = ax.bar([f"P{n}" for n in posts], new_programs, color=TEAL, width=0.62, label="New strict GNN programs")
ax.set_ylabel("New programs added per release")
ax.set_ylim(0, 105)
for b, y in zip(bars, new_programs):
    ax.text(b.get_x() + b.get_width()/2, y + 2.2, str(y), ha="center", fontsize=7, color="#1b4c40")
ax.set_title("B · Strict GNN program growth", loc="left", color=NAVY, fontweight="bold")
ax2 = ax.twinx()
ax2.plot(range(len(posts)), cumulative_programs, color=AMBER, lw=1.6, marker="s", ms=3.8, label="Cumulative programs")
ax2.set_ylim(1980, 2310)
ax2.set_ylabel("Cumulative strict programs", color="#8b5c17")
ax2.tick_params(axis="y", colors="#8b5c17")
ax2.spines["right"].set_visible(True)
ax2.spines["right"].set_color("#8b5c17")
for i, y in enumerate(cumulative_programs):
    ax2.annotate(str(y), (i, y), textcoords="offset points", xytext=(0, -9), ha="center", fontsize=6.5, color="#8b5c17")
lines = [bars, ax2.lines[0]]
ax.legend(lines, ["New programs", "Cumulative programs"], loc="upper right", frameon=False)
fig.tight_layout()
fig.savefig(FIG / "fig_growth.pdf")
plt.close(fig)

# ------------------------------------------------------------------ figure 2 native models
native = v["native_conjugate_replay"]["studies"]
study_labels = {
    "conjugate-nhanes-trace-metals": ("Trace metals", "clinical"),
    "conjugate-nhanes-cvfitness-exam": ("Cardiovascular fitness", "phenotype"),
    "conjugate-nhanes-spirometry-panel": ("Spirometry panel", "clinical"),
    "conjugate-nhanes-medical-conditions": ("Medical conditions", "clinical"),
    "conjugate-nhanes-sleep-duration": ("Sleep duration/timing", "phenotype"),
    "conjugate-nhanes-weight-report": ("Weight history", "phenotype"),
    "conjugate-nhanes-smoking-interview": ("Smoking interview", "phenotype"),
    "conjugate-nhanes-kidney-albuminuria": ("Kidney albuminuria", "clinical"),
    "conjugate-nhanes-body-measures": ("Body measures", "clinical"),
    "conjugate-nhanes-urinary-leakage": ("Urinary leakage", "phenotype"),
    "conjugate-nhanes-blood-pressure": ("Blood pressure", "clinical"),
    "conjugate-nhanes-depression": ("Depressive symptoms", "phenotype"),
    "conjugate-nhanes-lipids-panel": ("Serum lipids panel", "clinical"),
    "conjugate-nhanes-alcohol": ("Alcohol use", "phenotype"),
    "conjugate-nhanes-lipids-report": ("Lipid cooperation fit", "cooperation"),
    "conjugate-nhanes-cotinine-smoking": ("Cotinine cooperation fit", "cooperation"),
    "conjugate-nhanes-adiposity-report": ("Adiposity cooperation fit", "cooperation"),
}
items = []
for key, meta in native.items():
    if key in study_labels:
        label, lane = study_labels[key]
        items.append((meta["models"], label, lane))
items.sort()
colors = {"clinical": NAVY, "phenotype": TEAL, "cooperation": AMBER}
fig, ax = plt.subplots(figsize=(6.8, 4.15))
ypos = range(len(items))
bars = ax.barh(list(ypos), [x[0] for x in items], color=[colors[x[2]] for x in items], height=0.68)
ax.set_yticks(list(ypos))
ax.set_yticklabels([x[1] for x in items])
for b, x in zip(bars, items):
    ax.text(b.get_width() + 8, b.get_y() + b.get_height()/2, f"{x[0]:,}", va="center", fontsize=6.9, color="#233d38")
ax.set_xlim(0, 850)
ax.set_xlabel("Native Julia/RxInfer conjugate models in verified receipts")
ax.set_title("Post21–Post29 native conjugate models by study", loc="left", color=NAVY, fontweight="bold")
ax.grid(axis="x", color=LIGHT, lw=0.7)
ax.set_axisbelow(True)
ax.legend(handles=[Patch(facecolor=colors[k], label=k.capitalize()) for k in ("clinical", "phenotype", "cooperation")],
          loc="lower right", frameon=False)
fig.tight_layout()
fig.savefig(FIG / "fig_native_models.pdf")
plt.close(fig)

# ------------------------------------------------------------------ figure 3 post26 coverage & rows
def numeric_coverage(summary):
    vals = []
    for row in summary["endpoints"].values():
        if row["status"] == "evaluated":
            cov = row.get("scores", {}).get("L", {}).get("coverage90")
            if isinstance(cov, (int, float)):
                vals.append(cov)
    return vals

cov_kid = numeric_coverage(kid)
cov_slp = numeric_coverage(slp)
fig, axes = plt.subplots(1, 2, figsize=(6.9, 2.65))
ax = axes[0]
import random
rng = random.Random(20261222)
for i, (vals, col, label) in enumerate(((cov_kid, NAVY, "Kidney albuminuria"), (cov_slp, TEAL, "Sleep duration/timing"))):
    jitter = [i + rng.uniform(-0.16, 0.16) for _ in vals]
    ax.scatter(jitter, vals, s=22, color=col, alpha=0.78, linewidths=0.4, edgecolors="white", zorder=3)
    med = sorted(vals)[len(vals)//2]
    lo, hi = sorted(vals)[len(vals)//4], sorted(vals)[3*len(vals)//4]
    ax.plot([i-0.27, i+0.27], [med, med], color="#1b2e2a", lw=1.7, zorder=4)
    ax.plot([i, i], [lo, hi], color="#1b2e2a", lw=0.9, zorder=2)
ax.axhline(0.90, color=AMBER, ls=(0, (4, 2)), lw=1.1)
ax.text(1.42, 0.905, "nominal 90%", ha="right", fontsize=6.7, color="#8b5c17")
ax.set_xticks([0, 1])
ax.set_xticklabels(["Kidney\n(n=%d numeric)" % len(cov_kid), "Sleep\n(n=%d numeric)" % len(cov_slp)])
ax.set_ylabel("Empirical coverage of 90% predictive interval")
ax.set_ylim(0.84, 1.0)
ax.set_title("A · Numeric interval calibration (Post26)", loc="left", color=NAVY, fontweight="bold")
ax.grid(axis="y", color=LIGHT, lw=0.7)
ax.set_axisbelow(True)
ax = axes[1]
roles_k = Counter()
for r in kid_var:
    if r["status"] == "evaluated":
        roles_k[(r["study_role"], "Kidney")] += 1
roles_s = Counter()
for r in slp_var:
    if r["status"] == "evaluated":
        roles_s[(r["study_role"], "Sleep")] += 1
all_roles = sorted({k[0] for k in roles_k} | {k[0] for k in roles_s})
colors_role = {"urine_albumin": NAVY, "urine_creatinine": "#4a6fa5", "albuminuria_ratio": "#8fa8cc",
               "reported_sleep_duration": TEAL, "derived_sleep_timing": "#69b39f"}
short = {"urine_albumin": "Urine albumin", "urine_creatinine": "Urine creatinine",
         "albuminuria_ratio": "Albuminuria ratio/stage", "reported_sleep_duration": "Reported sleep duration",
         "derived_sleep_timing": "Derived sleep timing"}
ypos = range(len(all_roles))
for y, role in zip(ypos, all_roles):
    left = 0
    for study in ("Kidney", "Sleep"):
        vcount = roles_k.get((role, study), 0) + roles_s.get((role, study), 0)
        if vcount:
            ax.barh(y, vcount, left=left, color=colors_role.get(role, GRAY), height=0.62)
            if vcount >= 2:
                ax.text(left + vcount/2, y, str(vcount), ha="center", va="center", fontsize=6.7, color="white", fontweight="bold")
            left += vcount
ax.set_yticks(list(ypos))
ax.set_yticklabels([short.get(r, r.replace("_", " ")) for r in all_roles])
ax.set_xlabel("Evaluated outcome contexts")
ax.set_title("B · Post26 evaluated context families", loc="left", color=NAVY, fontweight="bold")
ax.grid(axis="x", color=LIGHT, lw=0.7)
ax.set_axisbelow(True)
fig.tight_layout()
fig.savefig(FIG / "fig_post26.pdf")
plt.close(fig)

# ------------------------------------------------------------------ figure 4 registry disposition
statuses = q["registry"]["statuses"]
ns = q["registry"]["namespace_statuses"]
order = [
    ("held_out_outcome_context", "Held-out outcome context", TEAL),
    ("mapping_or_measured_context_only", "Mapping or measured context only", "#7fb5a5"),
    ("insufficient_independent_observations", "Insufficient independent observations", AMBER),
    ("deterministic_or_structural", "Deterministic or structural", "#8d9bb5"),
    ("no_direct_empirical_identification", "No direct empirical identification", "#b8c2bf"),
    ("constant_reported_state", "Constant reported state", RED),
]
namespaces = ["fhir", "phenotype", "study"]
labels = {"fhir": "FHIR fields", "phenotype": "Phenotype terms", "study": "Study variables"}
fig, ax = plt.subplots(figsize=(6.8, 2.45))
for y, space in enumerate(namespaces):
    total = sum(ns[space].values())
    left = 0
    for key, label, color in order:
        val = ns[space].get(key, 0)
        if not val:
            continue
        frac = val / total
        ax.barh(y, frac, left=left, color=color, height=0.56, edgecolor="white", linewidth=0.5)
        if frac >= 0.075:
            ax.text(left + frac/2, y, f"{100*frac:.0f}%", ha="center", va="center", fontsize=6.6,
                    color="white" if key in {"held_out_outcome_context", "no_direct_empirical_identification"} else "#1c2e2b")
        left += frac
    ax.text(1.015, y, f"{total:,}", va="center", ha="left", fontsize=7.2, color="#1c2e2b")
ax.set_yticks(range(len(namespaces)))
ax.set_yticklabels([labels[s] for s in namespaces])
ax.set_xlim(0, 1.0)
ax.set_xticks([0, .25, .5, .75, 1.0])
ax.set_xticklabels(["0%", "25%", "50%", "75%", "100%"])
ax.set_xlabel("Share of registered variables (total count at right)")
ax.set_title("Cumulative registry disposition by namespace", loc="left", color=NAVY, fontweight="bold")
ax.legend(handles=[Patch(facecolor=c, label=l) for _, l, c in order], ncol=3, loc="upper center",
          bbox_to_anchor=(0.46, -0.34), frameon=False, fontsize=6.6, columnspacing=1.0, handlelength=1.1)
fig.subplots_adjust(left=0.14, right=0.86, bottom=0.37, top=0.86)
fig.savefig(FIG / "fig_registry.pdf")
plt.close(fig)

# ------------------------------------------------------------------ figure 5 cooperation forest
forest = [
    ("Serum lipids", q["cooperation_lipids"], [
        ("both_minus_absent", "Both lipid features vs. absent"),
        ("non_hdl_minus_absent", "Non-HDL vs. absent"),
        ("hdl_minus_absent", "HDL vs. absent"),
        ("report_minus_absent", "Reported high cholesterol vs. absent"),
    ]),
    ("Cotinine / smoking", q["cooperation_cotinine"], [
        ("both_minus_absent", "Both biomarkers vs. absent"),
        ("cotinine_minus_absent", "Cotinine vs. absent"),
        ("hydroxycotinine_minus_absent", "Hydroxycotinine vs. absent"),
        ("report_minus_absent", "Reported smoking status vs. absent"),
    ]),
    ("Adiposity / self-report", q["cooperation_weight"], [
        ("both_minus_absent", "BMI and waist vs. absent"),
        ("bmi_minus_absent", "Measured BMI vs. absent"),
        ("waist_minus_absent", "Measured waist vs. absent"),
        ("report_minus_absent", "Reported obesity vs. absent"),
    ]),
]
fig, axes = plt.subplots(1, 3, figsize=(7.1, 2.35), sharex=True)
for ax, (title, coop, rows) in zip(axes, forest):
    yvals = list(range(len(rows)))
    for y, (key, label) in zip(yvals, rows):
        direction = "report" if key.startswith("report") else "measure"
        stats = coop["heldout_results"][direction]["contrasts"][key]
        est = stats["estimate"]
        lo, hi = stats["low95"], stats["high95"]
        color = TEAL if direction == "measure" else AMBER
        ax.plot([lo, hi], [y, y], color=color, lw=1.7, solid_capstyle="round")
        ax.plot(est, y, "o", color=color, ms=4.2, mec="white", mew=0.5)
    ax.axvline(0, color=GRAY, lw=0.8, ls="--")
    ax.set_yticks(yvals)
    ax.set_yticklabels([r[1] for r in rows], fontsize=6.7)
    ax.invert_yaxis()
    ax.set_title(title, loc="left", color=NAVY, fontweight="bold", fontsize=8.6)
    ax.set_xlabel("Paired log-loss difference")
    ax.grid(axis="x", color=LIGHT, lw=0.6)
    ax.set_axisbelow(True)
# shared x range symmetric-ish; set based on data
axes[1].set_xlim(-1.2, 0.06)
fig.tight_layout(w_pad=1.0)
fig.savefig(FIG / "fig_cooperation.pdf")
plt.close(fig)

# ------------------------------------------------------------------ figure 6 FHIR frontier
verified = q["fhir"]["total_verified"]
total = q["fhir"]["baseline_targets"]
remaining = q["fhir"]["remaining"]
dispositions = Counter(row["disposition"] for row in h["fhir"]["open_profiles"])
pretty = {
    "published_invariant_on_extension": "Publisher invariant on extension",
    "published_extension_context_conflict": "Extension context conflict",
    "published_versioned_value_set_unavailable": "Versioned ValueSet unavailable",
    "fixed_published_loinc_displays_rejected": "Published LOINC displays rejected",
    "contradictory_required_code_and_pattern": "Contradictory code and pattern",
    "unconstrained_prohibited_patch_slice": "Unconstrained prohibited PATCH slice",
    "unresolvable_published_slice_path": "Unresolvable published slice path",
}
fig, axes = plt.subplots(1, 2, figsize=(6.9, 2.35), gridspec_kw={"width_ratios": [1.0, 1.55]})
ax = axes[0]
ax.barh([0], [verified], color=TEAL, height=0.45)
ax.barh([0], [remaining], left=[verified], color=RED, height=0.45)
ax.text(verified/2, 0, f"{verified} verified", ha="center", va="center", color="white", fontsize=8.2, fontweight="bold")
ax.set_xlim(0, total)
ax.set_yticks([])
ax.set_xlabel("Exact published FHIR profile targets")
ax.set_title("A · Exact qualification 924 / 933", loc="left", color=NAVY, fontweight="bold")
ax.spines["left"].set_visible(False)
ax.annotate(f"{remaining} open · upstream blockers", xy=(verified + remaining/2, 0.24), xytext=(total, 0.46),
            ha="right", va="bottom", fontsize=6.5, color="#7a3737",
            arrowprops=dict(arrowstyle="-|>", color=RED, lw=0.7, shrinkA=2, shrinkB=1))
ax.set_ylim(-0.32, 0.62)
ax = axes[1]
disp_items = sorted(dispositions.items(), key=lambda x: x[1])
ypos = range(len(disp_items))
ax.barh(list(ypos), [x[1] for x in disp_items], color=NAVY, height=0.58)
ax.set_yticks(list(ypos))
ax.set_yticklabels([pretty.get(k, k) for k,_ in disp_items], fontsize=6.8)
for y, (_, n) in zip(ypos, disp_items):
    ax.text(n + 0.06, y, str(n), va="center", fontsize=6.8)
ax.set_xlim(0, 2.6)
ax.set_xlabel("Open exact targets by recorded disposition")
ax.set_title("B · Remaining nine exact targets", loc="left", color=NAVY, fontweight="bold")
ax.grid(axis="x", color=LIGHT, lw=0.7)
ax.set_axisbelow(True)
fig.tight_layout()
fig.savefig(FIG / "fig_fhir.pdf")
plt.close(fig)

# ------------------------------------------------------------------ LaTeX tables
def esc(s):
    return str(s).replace("_", r"\_").replace("%", r"\%").replace("&", r"\&").replace("#", r"\#")

def fnum(x):
    return f"{x:,}" if isinstance(x, int) else f"{x:,.0f}"

# Table 1: Post21-26 calibration studies
rows = []
def add_study(release, lane, name, waves, qq, nat, proj):
    att = qq.get("attempted", qq.get("source_outcome_channels_inventoried"))
    ev = qq.get("evaluated", qq.get("variables_evaluated"))
    rows.append((release, lane.capitalize(), name, waves, f"{ev}/{att}",
                 fnum(qq["heldout_endpoint_rows"]),
                 f"{qq.get('hierarchical_variables',0)} ({fnum(qq.get('hierarchical_heldout_endpoint_rows',qq.get('hierarchical_rows',0)))})",
                 f"{nat['models']:,} ({nat['calls']:,})".replace("(", "("),
                 fnum(proj)))

add_study("Post21", "clinical", "Urine metals & serum trace elements", "I/P, H/I",
          q["clinical_trace_metals"]["qualification"], q["clinical_trace_metals"]["native"],
          q["clinical_trace_metals"].get("typed_value_reconstructions", 0))
add_study("Post21", "phenotype", "Cardiovascular fitness treadmill", "B/C",
          q["phenotype_cvfitness"]["qualification"], q["phenotype_cvfitness"]["native"],
          q["phenotype_cvfitness"].get("phenopacket_value_reconstructions", 0))
add_study("Post22", "phenotype", "Smoking interview", "P/L",
          q["phenotype_smoking"]["qualification"], q["phenotype_smoking"]["native"],
          q["phenotype_smoking"].get("phenophenotype_value_reconstructions", q["phenotype_smoking"].get("phenopacket_value_reconstructions", 0)))
add_study("Post23", "phenotype", "Weight history & self-reported anthropometry", "P/L",
          q["phenotype_weight"]["qualification"], q["phenotype_weight"]["native"],
          q["phenotype_weight"].get("phenopacket_value_reconstructions", 0))
add_study("Post24", "clinical", "Spirometry & respiratory examination", "F/G",
          q["clinical_spirometry"]["qualification"], q["clinical_spirometry"]["native"],
          q["clinical_spirometry"].get("typed_value_reconstructions", 0))
add_study("Post25", "clinical", "Medical conditions & respiratory interview", "P/L",
          q["clinical_medical_conditions"]["qualification"], q["clinical_medical_conditions"]["native"],
          q["clinical_medical_conditions"].get("typed_value_reconstructions", 0))
add_study("Post26", "clinical", "Kidney albuminuria panel", "P/L",
          q["clinical_kidney_albuminuria"]["qualification"], q["clinical_kidney_albuminuria"]["native"],
          q["clinical_kidney_albuminuria"].get("typed_value_reconstructions", 0))
add_study("Post26", "phenotype", "Sleep duration & sleep timing", "P/L",
          q["phenotype_sleep"]["qualification"], q["phenotype_sleep"]["native"],
          q["phenotype_sleep"].get("phenopacket_value_reconstructions", 0))
add_study("Post27", "clinical", "Measured body measures & anthropometry", "P/L",
          q["clinical_body_measures"]["qualification"], q["clinical_body_measures"]["native"],
          q["clinical_body_measures"].get("typed_value_reconstructions", 0))
add_study("Post27", "phenotype", "Urinary leakage & kidney-condition interview", "P/L",
          q["phenotype_urinary"]["qualification"], q["phenotype_urinary"]["native"],
          q["phenotype_urinary"].get("phenopacket_value_reconstructions", 0))
add_study("Post28", "clinical", "Oscillometric blood pressure & pulse", "P/L",
          q["clinical_blood_pressure"]["qualification"], q["clinical_blood_pressure"]["native"],
          q["clinical_blood_pressure"].get("typed_value_reconstructions", 0))
add_study("Post28", "phenotype", "Depressive symptoms & functional impact", "P/L",
          q["phenotype_depression"]["qualification"], q["phenotype_depression"]["native"],
          q["phenotype_depression"].get("phenopacket_value_reconstructions", 0))
add_study("Post29", "clinical", "Serum lipids & lipoprotein panel", "P/L",
          q["clinical"]["qualification"], q["clinical"]["native"],
          q["clinical"].get("typed_value_reconstructions", 0))
add_study("Post29", "phenotype", "Alcohol use & heavy drinking", "P/L",
          q["phenotype"]["qualification"], q["phenotype"]["native"],
          q["phenotype"].get("phenopacket_value_reconstructions", 0))

lines = [r"\begin{tabular}{@{}llllrrrr@{}}", r"\toprule",
         r"Rel. & Lane & Study & Waves & Eval./cand. & Held-out rows & Hier. vars (rows) & Native models (calls) \\",
         r"\midrule"]
for r in rows:
    lines.append(" & ".join(esc(x) for x in r[:8]) + r" \\")
lines += [r"\bottomrule", r"\end{tabular}"]
(TAB / "tab_studies.tex").write_text("\n".join(lines) + "\n")

# Table 2: cooperation benchmarks
coop_rows = []
for rel, name, key in [
    ("Post21", "Serum cholesterol/HDL $\\leftrightarrow$ reported high cholesterol", "cooperation_lipids"),
    ("Post22", "Serum cotinine/hydroxycotinine $\\leftrightarrow$ smoking status", "cooperation_cotinine"),
    ("Post23", "Measured BMI/waist $\\leftrightarrow$ self-reported obesity", "cooperation_weight"),
]:
    c = q[key]
    sc = c["source_census"]
    held = sc.get("L", sc.get("G"))["paired"]
    train = sc.get("P", sc.get("F"))["paired"]
    measure = c["heldout_results"]["measure"]["contrasts"]["both_minus_absent"]
    report = c["heldout_results"]["report"]["contrasts"]["report_minus_absent"]
    def ci(x):
        return f"{x['estimate']:.3f} [{x['low95']:.3f}, {x['high95']:.3f}]"
    coop_rows.append((rel, name, f"{train:,}/{held:,}", f"{c['exchange']['programs']}",
                      f"{c['exchange']['message_checks']}", ci(measure), ci(report)))
lines = [r"\begin{tabular}{@{}llrrrrr@{}}", r"\toprule",
         r"Rel. & Benchmark & Fit/Holdout adults & Programs & Msg. checks & Both vs. absent & Report vs. absent \\",
         r"\midrule"]
for r in coop_rows:
    lines.append(" & ".join(esc(x) for x in r) + r" \\")
lines += [r"\bottomrule", r"\end{tabular}"]
(TAB / "tab_cooperation.tex").write_text("\n".join(lines) + "\n")

# Table 3: open FHIR profiles
short_target = {
    "allergyintolerance-substanceExposureRisk": "AllergyIntolerance-substanceExposureRisk",
    "cdshooksguidanceresponse": "cds-hooks GuidanceResponse",
    "iso21090-EN-use": "iso21090-EN-use",
    "lipidprofile": "lipidprofile",
    "batch-bundle": "batch-bundle",
    "history-bundle": "history-bundle",
    "subscription-notification-bundle": "subscription-notification-bundle",
}
lines = [r"\begin{tabular}{@{}llll@{}}", r"\toprule",
         r"Suite & Canonical suffix & Version & Recorded upstream blocker \\", r"\midrule"]
for p in h["fhir"]["open_profiles"]:
    suffix = p["canonical"].rsplit("/", 1)[-1]
    lines.append(" & ".join(esc(x) for x in (p["suite"], short_target.get(suffix, suffix), p["version"],
                                             pretty.get(p["disposition"], p["disposition"]))) + r" \\")
lines += [r"\bottomrule", r"\end{tabular}"]
(TAB / "tab_open.tex").write_text("\n".join(lines) + "\n")

# Table 4: release lineage
lines = [r"\begin{tabular}{@{}llrrrr@{}}", r"\toprule",
         r"Release & Archive SHA-256 (prefix) & Members & New contexts & Cumulative contexts & Cumulative programs \\", r"\midrule"]
for n in posts:
    qq = read(OUTPUTS / f"gnn-life-qualification-post{n}.json")
    vv = read(OUTPUTS / f"gnn-life-verification-post{n}.json")
    zip_name = f"gnn-life-rxinfer-2026.12.17.post{n}.zip"
    zh = vv["exact_artifacts"][zip_name][:16] + "..."
    lines.append(" & ".join(esc(x) for x in (
        f"Post{n}", zh, fnum(vv["verified_archive_members"]),
        fnum(len(qq["registry"]["new_outcome_variables"])),
        fnum(qq["registry"]["statuses"]["held_out_outcome_context"]),
        fnum(qq["cumulative_gnn_programs"]))) + r" \\")
lines += [r"\bottomrule", r"\end{tabular}"]
(TAB / "tab_releases.tex").write_text("\n".join(lines) + "\n")

# Table 5: Post26 roles summary
role_rows = []
for lane, var, summary in (("Clinical", kid_var, kid), ("Phenotype", slp_var, slp)):
    roles = defaultdict(list)
    for row in var:
        if row["status"] != "evaluated":
            continue
        roles[row["study_role"]].append(summary["endpoints"][row["endpoint"]])
    for role in sorted(roles):
        eps = roles[role]
        rows_ = sum(e["scores"]["L"]["rows"] for e in eps)
        cov = [e["scores"]["L"]["coverage90"] for e in eps if "coverage90" in e.get("scores", {}).get("L", {})]
        hier = sum(x.get("hierarchical", {}).get("rows", 0) for e in eps for b in e.get("bands", {}).values() for x in b.get("evaluations", {}).values())
        med = f"{sorted(cov)[len(cov)//2]:.3f}" if cov else "---"
        role_rows.append((lane, role.replace("_", " "), str(len(eps)), fnum(rows_), med, fnum(hier)))
lines = [r"\begin{tabular}{@{}llrrrr@{}}", r"\toprule",
         r"Lane & Endpoint family & Contexts & Held-out rows & Median 90\% coverage & Hierarchy rows \\", r"\midrule"]
for r in role_rows:
    lines.append(" & ".join(esc(x) for x in r) + r" \\")
lines += [r"\bottomrule", r"\end{tabular}"]
(TAB / "tab_post26_roles.tex").write_text("\n".join(lines) + "\n")

print("Figures and tables generated.")
print("contexts", contexts, "new", new_programs, "cum", cumulative_programs)
print("coverage", (len(cov_kid), len(cov_slp)))
