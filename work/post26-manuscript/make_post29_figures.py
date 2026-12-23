"""Generate Post27-Post29 synthesis figure and new study tables."""
from collections import Counter
import json, random, statistics
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import Patch

HERE=Path(__file__).resolve().parent; ROOT=HERE.parent.parent
WORK=ROOT/"work"; OUT=ROOT/"outputs"; FIG=HERE/"figures"; TAB=HERE/"tables"
q=json.loads((OUT/"gnn-life-qualification-post29.json").read_bytes())
NAVY="#1f3a5f"; TEAL="#2a8a73"; AMBER="#c7832b"; RED="#a84a4a"; LIGHT="#e6f2ed"; INK="#1c2e2b"
plt.rcParams.update({"font.family":"DejaVu Sans","font.size":6.8,"axes.titlesize":7.4,"axes.labelsize":6.2,
                     "xtick.labelsize":5.6,"ytick.labelsize":5.6,"legend.fontsize":5.3,
                     "axes.spines.top":False,"axes.spines.right":False,"axes.edgecolor":"#516661",
                     "pdf.fonttype":42,"savefig.bbox":"tight","savefig.pad_inches":0.04})

studies=[
 ("Post27","Body measures",q["clinical_body_measures"],"post27/public/clinical/summary.json",24,16),
 ("Post27","Urinary leakage",q["phenotype_urinary"],"post27/public/phenotype/summary.json",0,0),
 ("Post28","Blood pressure",q["clinical_blood_pressure"],"post28/public/clinical/summary.json",20,0),
 ("Post28","Depressive symptoms",q["phenotype_depression"],"post28/public/phenotype/summary.json",4,0),
 ("Post29","Serum lipids",q["clinical"],"post29/public/clinical/summary.json",32,0),
 ("Post29","Alcohol use",q["phenotype"],"post29/public/phenotype/summary.json",8,0),
]
def cov_vals(summary):
    return [e["scores"]["L"]["coverage90"] for e in summary["endpoints"].values()
            if e["status"]=="evaluated" and isinstance(e.get("scores",{}).get("L",{}).get("coverage90"),(int,float))]
def hier_dirs(summary):
    b=z=d=0
    for e in summary["endpoints"].values():
        if e["status"]!="evaluated": continue
        for band in e.get("bands",{}).values():
            for ev in band.get("evaluations",{}).values():
                st=ev["paired_hierarchy_minus_direct_log_loss"]
                if st["high95"]<0: b+=1
                elif st["low95"]>0: d+=1
                else: z+=1
    return b,z,d

# ================================================= synthesis figure
fig=plt.figure(figsize=(7.1,4.75),dpi=220)
# A candidate vs evaluated
ax=fig.add_axes([0.115,0.62,0.35,0.30])
names=[s[1] for s in studies]; ys=np.arange(len(studies))[::-1]
for y,(rel,name,qq,path,_,_) in zip(ys,studies):
    ev=qq["qualification"]["variables_evaluated"]; cand=qq["qualification"]["source_outcome_channels_inventoried"]
    ax.barh(y,cand,color="#d7e4df",height=.62,zorder=1)
    ax.barh(y,ev,color=TEAL if rel=="Post27" else (NAVY if rel=="Post28" else AMBER),height=.62,zorder=2)
    ax.text(cand+1.2,y,f"{ev}/{cand}",va="center",fontsize=5.4,color="#233d38")
ax.set_yticks(ys); ax.set_yticklabels(names,fontsize=5.7)
ax.set_xlim(0,72); ax.set_xlabel("Endpoint contexts",fontsize=6.0)
ax.set_title("A · Post27–29 qualification (dark / total)",loc="left",fontsize=7.2,color=NAVY,fontweight="bold")
ax.grid(axis="x",color=LIGHT,lw=.5); ax.set_axisbelow(True)
ax.legend(handles=[Patch(facecolor="#d7e4df",label="Candidate"),Patch(facecolor=TEAL,label="Evaluated")],
          frameon=False,loc="lower right",fontsize=5.0)

# B numeric coverage across study groups
ax=fig.add_axes([0.55,0.62,0.43,0.30])
groups=[("Kidney",json.loads((WORK/"post26/public/clinical/summary.json").read_bytes()),NAVY),
        ("Sleep",json.loads((WORK/"post26/public/phenotype/summary.json").read_bytes()),"#5f9c8c")]
cols=[NAVY,"#5f9c8c",TEAL,"#8fa8cc",NAVY,"#7fb5a5",AMBER,"#4a6fa5"]
vals_groups=[]
for i,(rel,name,qq,path,_,_) in enumerate(studies):
    s=json.loads((WORK/path).read_bytes()); vals_groups.append((name,cov_vals(s),cols[i%len(cols)]))
rng=random.Random(29)
all_groups=[("Kidney",cov_vals(groups[0][1]),NAVY),("Sleep",cov_vals(groups[1][1]),"#5f9c8c")]+vals_groups
shown=[g for g in all_groups if g[1]]
for i,(name,vals,col) in enumerate(shown):
    jit=[i+rng.uniform(-.16,.16) for _ in vals]
    ax.scatter(jit,vals,s=8,color=col,alpha=.75,lw=0,zorder=3)
    med=statistics.median(vals); lo=np.quantile(vals,.25); hi=np.quantile(vals,.75)
    ax.plot([i-.27,i+.27],[med,med],color=INK,lw=1.2,zorder=4)
    ax.plot([i,i],[lo,hi],color=INK,lw=.75,zorder=2)
ax.axhline(.90,color=AMBER,ls=(0,(3,2)),lw=.9)
short_names=["Kidney","Sleep","Body","BP","Depr.","Lipids","Alcohol"]
ax.set_xticks(range(len(shown))); ax.set_xticklabels([f"{sn}\n(n={len(v)})" for sn,(n,v,_) in zip(short_names,shown)],fontsize=4.6)
ax.set_ylim(.84,1.0); ax.set_ylabel("Empirical 90% coverage",fontsize=6.0)
ax.set_title("B · Numeric interval calibration (Post26–29)",loc="left",fontsize=7.2,color=NAVY,fontweight="bold")
ax.grid(axis="y",color=LIGHT,lw=.5); ax.set_axisbelow(True)

# C BP 3-level category by age
ax=fig.add_axes([0.095,0.13,0.37,0.30])
bp=json.loads((WORK/"post28/public/clinical/summary.json").read_bytes())
pops=["age-20-plus","age-20-39","age-40-59","age-60-plus"]; labels=["20+","20–39","40–59","60+"]
freqs=[bp["endpoints"][f"{p}:bp-category"]["scores"]["L"]["observed_weighted_category_frequencies"] for p in pops]
colors=["#9ed7c6","#c7832b","#a84a4a"]; cat_names=["<130/80","130/80–139/89","≥140/90"]
ys=np.arange(len(pops))[::-1]
left=np.zeros(len(pops))
for k in range(3):
    vals=np.array([f[k] for f in freqs])
    ax.barh(ys,vals,left=left,color=colors[k],height=.58,label=cat_names[k])
    for y,l,v in zip(ys,left,vals):
        if v>=.06: ax.text(l+v/2,y,f"{100*v:.0f}%",ha="center",va="center",fontsize=4.9,color="white" if k else INK)
    left+=vals
ax.set_yticks(ys); ax.set_yticklabels(labels,fontsize=5.5)
ax.set_xlim(0,1); ax.set_ylim(-0.5,4.15); ax.set_xlabel("Weighted held-out share",fontsize=6.0)
ax.set_title("C · Blood-pressure category by age",loc="left",fontsize=7.2,color=NAVY,fontweight="bold")
ax.legend(frameon=False,ncol=3,fontsize=4.4,loc="upper center",bbox_to_anchor=(.5,1.0),handlelength=.8,columnspacing=.6)
ax.grid(axis="x",color=LIGHT,lw=.5); ax.set_axisbelow(True)

# D PHQ-9 item profile age 18+
ax=fig.add_axes([0.55,0.13,0.42,0.30])
dp=json.loads((WORK/"post28/public/phenotype/summary.json").read_bytes())
items=[("age-18-plus:phq010-interest","Interest"),("age-18-plus:phq020-depressed","Mood"),
       ("age-18-plus:phq030-sleep","Sleep"),("age-18-plus:phq040-energy","Energy"),
       ("age-18-plus:phq050-appetite","Appetite"),("age-18-plus:phq060-selfworth","Self-worth"),
       ("age-18-plus:phq070-concentration","Concentration"),("age-18-plus:phq080-psychomotor","Psychomotor"),
       ("age-18-plus:phq090-selfharm","Self-harm")]
freqs=[dp["endpoints"][k]["scores"]["L"]["observed_weighted_category_frequencies"] for k,_ in items]
ys=np.arange(len(items))[::-1]; left=np.zeros(len(items))
cols4=["#eef6f3","#9ed7c6","#2a8a73","#1f3a5f"]
for k in range(4):
    vals=np.array([f[k] for f in freqs])
    ax.barh(ys,vals,left=left,color=cols4[k],height=.58)
    left+=vals
ax.set_yticks(ys); ax.set_yticklabels([l for _,l in items],fontsize=5.1)
ax.set_xlim(0,1); ax.set_ylim(-0.5,9.55); ax.set_xlabel("Weighted held-out share of PHQ-9 responses",fontsize=6.0)
ax.set_title("D · PHQ-9 item responses (ages 18+)",loc="left",fontsize=7.2,color=NAVY,fontweight="bold")
ax.legend(handles=[Patch(facecolor=cols4[k],label=l) for k,l in enumerate(["Not at all","Several days",">Half days","Nearly daily"])],
          frameon=False,ncol=4,fontsize=4.3,loc="upper center",bbox_to_anchor=(.5,1.0),handlelength=.8,columnspacing=.6)
ax.grid(axis="x",color=LIGHT,lw=.5); ax.set_axisbelow(True)
fig.savefig(FIG/"fig_layer29.pdf"); fig.savefig(FIG/"fig_layer29.png",dpi=220); plt.close(fig)

# ================================================= tables
def esc(s): return str(s).replace("_",r"\_").replace("%",r"\%").replace("&",r"\&")
rows=[]
for rel,name,qq,path,_,_ in studies:
    qq=qq["qualification"]; nat=json.loads((WORK/path).read_bytes())
    cov=cov_vals(nat)
    qq_native=json.loads((OUT/"gnn-life-qualification-post29.json").read_bytes())
    nkey={"Body measures":"clinical_body_measures","Urinary leakage":"phenotype_urinary","Blood pressure":"clinical_blood_pressure",
          "Depressive symptoms":"phenotype_depression","Serum lipids":"clinical","Alcohol use":"phenotype"}[name]
    native=qq_native[nkey]["native"]
    recon=qq_native[nkey].get("typed_value_reconstructions",qq_native[nkey].get("phenopacket_value_reconstructions",0))
    cstr=f"{statistics.median(cov):.3f} ({min(cov):.3f}–{max(cov):.3f})" if cov else "---"
    rows.append((rel,name,str(qq["source_columns_inventoried"]),f"{qq['variables_evaluated']}/{qq['source_outcome_channels_inventoried']}",
                 f"{qq['heldout_endpoint_rows']:,}",f"{qq['hierarchical_variables']} ({qq['hierarchical_heldout_endpoint_rows']:,})",
                 f"{native['models']} ({native['calls']})",f"{recon:,}",cstr))
lines=[r"{\scriptsize",r"\setlength{\tabcolsep}{2.3pt}",r"\resizebox{\textwidth}{!}{%",
       r"\begin{tabular}{@{}llrrrrrrl@{}}",r"\toprule",
       r"Rel. & Study & Fields & Eval./cand. & Held-out rows & Hier. vars (rows) & Models (calls) & Reconstructed & 90\% coverage med. (range) \\",r"\midrule"]
for r in rows: lines.append(" & ".join(esc(x) for x in r)+r" \\")
lines += [r"\bottomrule",r"\end{tabular}}",r"}"]
(TAB/"tab_new_studies.tex").write_text("\n".join(lines)+"\n")

# hierarchy table all 8 studies
studies_h=[("Post26","Kidney albuminuria",json.loads((WORK/"post26/public/clinical/summary.json").read_bytes())),
           ("Post26","Sleep duration/timing",json.loads((WORK/"post26/public/phenotype/summary.json").read_bytes())),
           ("Post27","Body measures",json.loads((WORK/"post27/public/clinical/summary.json").read_bytes())),
           ("Post27","Urinary leakage",json.loads((WORK/"post27/public/phenotype/summary.json").read_bytes())),
           ("Post28","Blood pressure",json.loads((WORK/"post28/public/clinical/summary.json").read_bytes())),
           ("Post28","Depressive symptoms",json.loads((WORK/"post28/public/phenotype/summary.json").read_bytes())),
           ("Post29","Serum lipids",json.loads((WORK/"post29/public/clinical/summary.json").read_bytes())),
           ("Post29","Alcohol use",json.loads((WORK/"post29/public/phenotype/summary.json").read_bytes()))]
lines=[r"\begin{tabular}{@{}llrrrr@{}}",r"\toprule",
       r"Release & Study & Band comparisons & Favor borrowing & Include zero & Favor direct \\",r"\midrule"]
for rel,name,s in studies_h:
    b,z,d=hier_dirs(s); lines.append(f"{rel} & {esc(name)} & {b+z+d} & {b} & {z} & {d} \\\\")
lines += [r"\bottomrule",r"\end{tabular}"]
(TAB/"tab_hier_supp.tex").write_text("\n".join(lines)+"\n")
print("wrote fig_layer29 and new study tables")
