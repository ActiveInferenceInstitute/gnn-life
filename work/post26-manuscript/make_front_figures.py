"""Clean front-matter/conceptual figures for the GNN Life manuscript."""

from pathlib import Path
from hashlib import sha256
import json, random
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch, Rectangle, Circle
from matplotlib.colors import LinearSegmentedColormap

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
OUT = ROOT / "outputs"
WORK = ROOT / "work"
FIG = HERE / "figures"
FIG.mkdir(exist_ok=True)
NAVY="#1f3a5f"; DARK="#0a1f33"; TEAL="#2a8a73"; AMBER="#c7832b"; RED="#a84a4a"; GRAY="#7a8b88"; LIGHT="#e6f2ed"; INK="#1c2e2b"

def read(p): return json.loads(Path(p).read_bytes())
def box(ax,x,y,w,h,fc="#fff",ec="#b9d6ce",lw=1.0,rad=0.014,alpha=1.0,z=2,ls="-"):
    ax.add_patch(FancyBboxPatch((x,y),w,h,boxstyle=f"round,pad=0.004,rounding_size={rad}",
        linewidth=lw,edgecolor=ec,facecolor=fc,alpha=alpha,zorder=z,linestyle=ls))
def arrow(ax,x1,y1,x2,y2,color=TEAL,lw=1.3,style="-|>",rad=0.0,z=3,ls="-"):
    ax.add_patch(FancyArrowPatch((x1,y1),(x2,y2),arrowstyle=style,mutation_scale=9,
        linewidth=lw,color=color,connectionstyle=f"arc3,rad={rad}",zorder=z,linestyle=ls))

q=read(OUT/"gnn-life-qualification-post29.json")
body=read(WORK/"post27/public/clinical/summary.json")
bp=read(WORK/"post28/public/clinical/summary.json")

# =============================================================== COVER
# Read actual state-space matrices for the cover/GA motif
import re
_rt=(WORK/"gnn-domain-life-healthcare-record/models/record.longitudinal.gnn.md").read_text()
def _mat(name):
    m=re.search(rf"^\s*{name}\s*=\s*\{{(.*?)\}}\s*$",_rt,re.M|re.S)
    return [[float(x) for x in row.split(",")] for row in re.findall(r"\{([^}]+)\}",m.group(1))]
def _vec(name):
    m=re.search(rf"^\s*{name}\s*=\s*\{{([^}}]+)\}}",_rt,re.M)
    return [float(x) for x in m.group(1).split(",")]
A_rec=_mat("A"); B_rec=_mat("B"); D_rec=_vec("D")

def cell_grid(ax,x0,y0,mat,cell=.030,cmap_vals=("#eef6f3","#d9eee7","#7fb5a5","#2a8a73"),txt_dark=.55,fs=4.6,z=6):
    for i in range(2):
        for j in range(2):
            v=mat[i][j]
            if v>=.75: col=cmap_vals[3]; tc="white"
            elif v>=.25: col=cmap_vals[2]; tc="white"
            elif v>=.12: col=cmap_vals[1]; tc="#1c2e2b"
            else: col=cmap_vals[0]; tc="#1c2e2b"
            ax.add_patch(Rectangle((x0+j*cell,y0+(1-i)*cell),cell*.94,cell*.94,facecolor=col,edgecolor="none",zorder=z))
            ax.text(x0+j*cell+cell*.47,y0+(1-i)*cell+cell*.47,f"{v:.2f}",color=tc,fontsize=fs,ha="center",va="center",zorder=z+1)

fig=plt.figure(figsize=(8.5,11.0),dpi=220)
ax=fig.add_axes([0,0,1,1]); ax.set_xlim(0,1); ax.set_ylim(0,1); ax.axis("off")
grad=np.linspace(0,1,512).reshape(-1,1)
cmap=LinearSegmentedColormap.from_list("bg",["#04111d","#081d2d","#0d2c3f"])
ax.imshow(grad,extent=[0,1,0,1],aspect="auto",cmap=cmap,origin="lower",zorder=0)
# subtle geometric lattice
for gx in np.linspace(.06,.94,10):
    ax.plot([gx,gx],[.02,.98],color="#9ed7c6",alpha=.028,lw=.4,zorder=1)
for gy in np.linspace(.08,.94,12):
    ax.plot([.02,.98],[gy,gy],color="#9ed7c6",alpha=.028,lw=.4,zorder=1)
rng=random.Random(2612)
for _ in range(55):
    x=rng.uniform(.03,.97); y=rng.uniform(.60,.97)
    ax.add_patch(Circle((x,y),rng.uniform(.0009,.0022),color="#7fc7b5",alpha=rng.uniform(.10,.28),lw=0,zorder=1))

# eyebrow
ax.text(.072,.958,"ACTIVE INFERENCE INSTITUTE  ·  VERIFIED MODEL RELEASE",color="#9ed7c6",fontsize=7.4,fontweight="bold",va="center",zorder=5)
ax.plot([.072,.33],[.942,.942],color="#2a8a73",lw=.8,zorder=5)
# title block
ax.text(.070,.858,"GNN Life",color="#f5fbf9",fontsize=53,fontweight="bold",va="center",zorder=6)
ax.text(.075,.790,"Generalized Notation Notation for",color="#d9ece5",fontsize=16.0,va="center",zorder=6)
ax.text(.075,.754,"Healthcare Records and Phenotypes",color="#d9ece5",fontsize=16.0,va="center",zorder=6)
ax.plot([.076,.53],[.721,.721],color="#2a8a73",lw=1.0,zorder=5)
ax.text(.075,.692,"Reversible record graphs  ·  state-space matrices  ·  exact Bayesian exchange  ·  native RxInfer verification",
        color="#c8e3db",fontsize=6.9,va="center",zorder=6)

# hero panels
py,ph=.395,.245
panels=[
    (.066,.198,"01","Record graph","#0d2b40","#2a8a73"),
    (.282,.180,"02","GNN model record","#f6fbf9","#ffffff"),
    (.480,.214,"03","State-space matrices","#0d2b40","#c7832b"),
    (.712,.214,"04","Native receipt","#0d2b40","#2a8a73"),
]
for x,w,num,title,fc,ec in panels:
    box(ax,x,py,w,ph,fc=fc,ec=ec,lw=1.0,alpha=.98 if fc!="#f6fbf9" else 1.0,rad=.012,z=3)
    tcol=DARK if fc=="#f6fbf9" else "#9ed7c6"
    ax.text(x+.012,py+ph-.022,num,color=tcol if fc!="#f6fbf9" else TEAL,fontsize=5.8,fontweight="bold",zorder=6)
    ax.text(x+.036,py+ph-.022,title,color=DARK if fc=="#f6fbf9" else "#eaf7f3",fontsize=7.6,fontweight="bold",zorder=6)
# panel 1: record graph
x0=.066
npos={"Observation":(x0+.036,py+.135),"status":(x0+.090,py+.172),"code":(x0+.090,py+.132),
      "value":(x0+.090,py+.092),"LOINC":(x0+.148,py+.132),"Quantity":(x0+.148,py+.092)}
for a,b in [("Observation","status"),("Observation","code"),("Observation","value"),("code","LOINC"),("value","Quantity")]:
    ax.plot([npos[a][0],npos[b][0]],[npos[a][1],npos[b][1]],color="#7fb5a5",lw=.8,zorder=4)
for name,(x,y) in npos.items():
    ax.add_patch(Circle((x,y),.0048,color="#9ed7c6",zorder=5))
    ax.text(x,y-.017,name,color="#dbeee8",fontsize=4.1,ha="center",zorder=6)
ax.text(x0+.012,py+.040,"token bytes · RFC 6901",color="#9ed7c6",fontsize=4.4,zorder=6)
ax.text(x0+.012,py+.019,"lexemes · SHA-256",color="#bcd8cf",fontsize=4.2,zorder=6)
# panel 2: GNN model record
x0=.282
ax.text(x0+.012,py+ph-.056,"StateSpaceBlock",color=NAVY,fontsize=5.2,fontweight="bold",zorder=6)
ax.text(x0+.012,py+ph-.078,"s[2]  o[2]  A[2,2]",color=INK,fontsize=4.9,family="DejaVu Sans Mono",zorder=6)
ax.text(x0+.012,py+ph-.095,"B[2,2]  D[2]",color=INK,fontsize=4.9,family="DejaVu Sans Mono",zorder=6)
ax.text(x0+.012,py+ph-.121,"Equations",color=NAVY,fontsize=5.2,fontweight="bold",zorder=6)
ax.text(x0+.012,py+ph-.143,"P(o|s)=A  P(s'|s)=B",color=INK,fontsize=4.7,family="DejaVu Sans Mono",zorder=6)
ax.text(x0+.012,py+ph-.164,"render → Julia 1.13.4",color="#1c5b4d",fontsize=4.5,zorder=6)
ax.text(x0+.012,py+ph-.182,"RxInfer 6.1.0 · receipt",color="#46655e",fontsize=4.4,zorder=6)
ax.text(x0+.012,py+.022,"sections → render → receipt",color="#46655e",fontsize=4.4,zorder=6)
# panel 3: matrix heatmaps
x0=.480
ax.text(x0+.012,py+ph-.052,"record A",color="#c8e3db",fontsize=4.7,zorder=6)
ax.text(x0+.108,py+ph-.052,"record B",color="#c8e3db",fontsize=4.7,zorder=6)
cell_grid(ax,x0+.012,py+.095,A_rec,cell=.040,fs=4.4,z=6)
cell_grid(ax,x0+.108,py+.095,B_rec,cell=.040,fs=4.4,z=6)
ax.text(x0+.012,py+.072,"A: P(o|s)   B: P(s'|s)",color="#eaf7f3",fontsize=4.5,zorder=6)
ax.text(x0+.012,py+.050,"D = (0.50, 0.50)",color="#9ed7c6",fontsize=4.6,zorder=6)
ax.text(x0+.012,py+.026,"C: outcome preference",color="#f1dcb6",fontsize=4.4,zorder=6)
# panel 4: receipt
x0=.712
items=["Julia 1.13.4 · RxInfer 6.1.0","291 programs · 45 studies","28,239 fields replayed","byte-identical archives","FHIR · HPO · DPO wheels"]
yy=py+ph-.062
for txt in items:
    ax.add_patch(Circle((x0+.019,yy),.0048,color=TEAL,zorder=5))
    ax.text(x0+.019,yy,"✓",color="white",fontsize=2.9,ha="center",va="center",zorder=6)
    ax.text(x0+.030,yy,txt,color="#eaf7f3",fontsize=4.7,va="center",zorder=6)
    yy-=.034
# arrows between panels
for x1,x2 in ((.266,.280),(.464,.478),(.696,.710)):
    arrow(ax,x1,py+ph/2,x2,py+ph/2,color=AMBER,lw=1.2,z=6)

# author block
ax.text(.075,.325,"Daniel Ari Friedman",color="#ffffff",fontsize=12.4,fontweight="bold",va="center",zorder=6)
ax.text(.075,.296,"Active Inference Institute  ·  ORCID 0000-0001-6232-9096  ·  daniel@activeinference.institute",color="#bcd8cf",fontsize=6.8,va="center",zorder=6)
ax.text(.075,.266,"23 December 2026  ·  Release 2026.12.17.post29",color="#e4b363",fontsize=7.6,fontweight="bold",va="center",zorder=6)

# metrics
metrics=[("8,137","held-out outcome contexts"),("2,229","strict GNN programs"),
         ("35,718","native conjugate models"),("924 / 933","exact FHIR targets")]
for i,(val,lab) in enumerate(metrics):
    x=.075+i*.218
    box(ax,x-.020,.105,.198,.092,fc="#0b2538",ec="#2a7a68",lw=.8,alpha=.94,rad=.012,z=4)
    ax.text(x+.079,.159,val,color="#9ed7c6",fontsize=12.6,fontweight="bold",ha="center",va="center",zorder=6)
    ax.text(x+.079,.129,lab,color="#c5dcd5",fontsize=5.2,ha="center",va="center",zorder=6)
ax.text(.5,.050,"Local-only verified archive  ·  synthetic and aggregate examples only  ·  no participant-level records",color="#8eb8aa",fontsize=5.8,ha="center",zorder=6)
fig.savefig(FIG/"cover.pdf"); fig.savefig(FIG/"cover.png",dpi=220); plt.close(fig)

# =============================================================== GRAPHICAL ABSTRACT
fig=plt.figure(figsize=(7.2,4.55),dpi=300)
ax=fig.add_axes([0,0,1,1]); ax.set_xlim(0,1); ax.set_ylim(0,1); ax.axis("off")
ax.add_patch(Rectangle((0,0),1,1,facecolor="#f7fbf9",edgecolor="none",zorder=0))
ax.add_patch(Rectangle((0,.892),1,.108,facecolor=NAVY,edgecolor="none",zorder=1))
ax.text(.022,.962,"GNN Life: verified GNN models for records and phenotypes",color="white",fontsize=11.4,fontweight="bold",va="center",zorder=3)
ax.text(.022,.922,"Generalized Notation Notation (GNN) · reversible field graphs · state-space matrices · exact exchange · native receipts",
        color="#bcd8cf",fontsize=5.9,va="center",zorder=3)
box(ax,.782,.908,.194,.072,fc="#14466a",ec="#2a8a73",lw=.8,z=3)
ax.text(.879,.944,"Release 2026.12.17.post29",color="#9ed7c6",fontsize=6.0,ha="center",va="center",fontweight="bold",zorder=4)
cxs=[.02,.2585,.497,.7355]; cw=.2265; cy,ch=.49,.365
titles=["1 · Record standards","2 · Field compiler","3 · GNN state space","4 · Native replay"]
for x,title in zip(cxs,titles):
    box(ax,x,cy,cw,ch,fc="white",ec="#b9d6ce",lw=1.0,z=2)
    ax.add_patch(Rectangle((x,cy+ch-.047),cw,.047,facecolor="#e6f2ed",edgecolor="none",zorder=3))
    ax.text(x+cw/2,cy+ch-.0235,title,color=NAVY,fontsize=7.9,fontweight="bold",ha="center",va="center",zorder=4)
# card1
x0=cxs[0]+.013
chips=[("FHIR R4 / R5",TEAL,"white"),("LOINC · UCUM","#4a6fa5","white"),("openEHR · OMOP","#8fa8cc","#12211f"),
       ("HPO · DPO · PATO",AMBER,"white"),("Phenopackets v2","#7fb5a5","#12211f")]
yy=cy+ch-.080
for text,col,tc in chips:
    box(ax,x0,yy,cw-.026,.037,fc=col,ec="none",rad=.010,z=4)
    ax.text(x0+(cw-.026)/2,yy+.0185,text,color=tc,fontsize=5.8,ha="center",va="center",fontweight="bold",zorder=5)
    yy-=.047
ax.text(x0+cw/2-.006,cy+.025,"Reversible records + ontology exchange",fontsize=5.1,ha="center",color="#3d5b55",zorder=5)
# card2
cx=cxs[1]; x0=cx+.022
nodes={"r":(x0+.005,cy+.220),"a":(x0+.083,cy+.252),"b":(x0+.083,cy+.188),"c":(x0+.150,cy+.252),"d":(x0+.150,cy+.188)}
for a,b in [("r","a"),("r","b"),("a","c"),("b","d")]:
    ax.plot([nodes[a][0],nodes[b][0]],[nodes[a][1],nodes[b][1]],color=TEAL,lw=1.0,zorder=4)
for px,py in nodes.values(): ax.add_patch(Circle((px,py),.0055,color=TEAL,zorder=5))
ax.text(cx+cw/2,cy+.145,"token bytes · parent edges",fontsize=5.7,ha="center",color="#1c2e2b",zorder=5)
ax.text(cx+cw/2,cy+.115,"RFC 6901 pointers · SHA-256",fontsize=5.7,ha="center",color="#1c2e2b",zorder=5)
ax.text(cx+cw/2,cy+.063,"Reconstruct exact JSON\nand numeric lexemes offline.",fontsize=5.3,ha="center",color="#3d5b55",zorder=5)
# card3: actual record matrices A, B, D
cx=cxs[2]; x0=cx+.014
ax.text(x0+.001,cy+.262,"record A",fontsize=5.0,color=NAVY,fontweight="bold",zorder=5)
ax.text(x0+.108,cy+.262,"record B",fontsize=5.0,color=NAVY,fontweight="bold",zorder=5)
cell_grid(ax,x0,cy+.172,A_rec,cell=.041,cmap_vals=("#eef6f3","#d9eee7","#7fb5a5","#2a8a73"),fs=4.5,z=5)
cell_grid(ax,x0+.108,cy+.172,B_rec,cell=.041,cmap_vals=("#fbf3e6","#f5d9b0","#d8a55c","#c7832b"),fs=4.5,z=5)
ax.text(cx+cw/2,cy+.145,"A: P(o | s)   ·   B: P(s' | s)",fontsize=5.4,ha="center",color="#1c2e2b",zorder=5)
ax.text(cx+cw/2,cy+.114,"D = (0.50, 0.50)   ·   C: preferences",fontsize=5.3,ha="center",color="#1c2e2b",zorder=5)
ax.text(cx+cw/2,cy+.065,"Column-stochastic matrices\nmap to exact simplex factors.",fontsize=5.2,ha="center",color="#3d5b55",zorder=5)
# card4
cx=cxs[3]; x0=cx+.014
items=["Julia 1.13.4 · RxInfer 6.1.0","291 programs · 45 studies","28,239 fields replayed","byte-identical archives","FHIR · HPO · DPO wheels"]
yy=cy+ch-.078
for text in items:
    ax.add_patch(Circle((x0+.006,yy+.004),.0075,color=TEAL,zorder=4))
    ax.text(x0+.006,yy+.0035,"✓",color="white",fontsize=4.3,ha="center",va="center",zorder=5)
    ax.text(x0+.022,yy+.0035,text,color="#1c2e2b",fontsize=5.4,va="center",zorder=5)
    yy-=.043
ax.text(cx+cw/2,cy+.055,"Cumulative archives preserve every\nprior release input byte-for-byte.",fontsize=5.1,ha="center",color="#3d5b55",zorder=5)
for x in cxs[:-1]:
    arrow(ax,x+cw+.003,cy+ch/2,x+cw+.019,cy+ch/2,color=AMBER,lw=1.3)
# bottom calibration panel
axc=fig.add_axes([.078,.095,.205,.285])
ck=[e["scores"]["L"]["coverage90"] for e in body["endpoints"].values() if e["status"]=="evaluated" and "coverage90" in e.get("scores",{}).get("L",{})]
cs=[e["scores"]["L"]["coverage90"] for e in bp["endpoints"].values() if e["status"]=="evaluated" and "coverage90" in e.get("scores",{}).get("L",{})]
rr=random.Random(7)
for i,(vals,col) in enumerate(((ck,NAVY),(cs,TEAL))):
    axc.scatter([i+rr.uniform(-.15,.15) for _ in vals],vals,s=12,color=col,alpha=.82,lw=.3,ec="white",zorder=3)
    axc.plot([i-.25,i+.25],[sorted(vals)[len(vals)//2]]*2,color="#1c2e2b",lw=1.2)
axc.axhline(.90,color=AMBER,ls=(0,(3,2)),lw=.9)
axc.set_xticks([0,1]); axc.set_xticklabels(["Body\nmeasures","Blood\npressure"],fontsize=5.8)
axc.set_ylim(.84,1.0); axc.set_ylabel("90% interval coverage",fontsize=6.1)
axc.set_title("Post27–28 numeric calibration",loc="left",fontsize=7.0,color=NAVY,fontweight="bold")
axc.grid(axis="y",color=LIGHT,lw=.5); axc.set_axisbelow(True); axc.tick_params(axis="y",labelsize=5.5)
axg=fig.add_axes([.365,.095,.225,.285])
posts=[21,22,23,24,25,26,27,28,29]
ctx=[read(OUT/f"gnn-life-qualification-post{n}.json")["registry"]["statuses"]["held_out_outcome_context"] for n in posts]
prg=[read(OUT/f"gnn-life-qualification-post{n}.json")["cumulative_gnn_programs"] for n in posts]
h1,=axg.plot(posts,ctx,color=NAVY,marker="o",ms=2.4,lw=1.3,label="Contexts")
axg.set_ylabel("Held-out contexts",color=NAVY,fontsize=6.0)
axg.tick_params(axis="y",labelsize=5.4)
axg.set_xticks(posts); axg.set_xticklabels([f"P{n}" for n in posts],fontsize=5.0)
axg.set_ylim(7580,8250)
axg2=axg.twinx()
h2,=axg2.plot(posts,prg,color=AMBER,marker="s",ms=2.1,lw=1.2,label="Programs")
axg2.tick_params(axis="y",colors="#8b5c17",labelsize=5.0)
axg2.spines["right"].set_visible(True); axg2.spines["right"].set_color("#8b5c17")
axg.set_title("Verified cumulative growth",loc="left",fontsize=7.2,color=NAVY,fontweight="bold")
axg.grid(axis="y",color=LIGHT,lw=.5); axg.set_axisbelow(True)
axg.legend([h1,h2],["Contexts","Programs"],loc="upper left",frameon=False,fontsize=5.0,handlelength=1.2,borderaxespad=.25,labelspacing=.25)
tiles=[("8,137","held-out outcome\ncontexts"),("2,229","strict GNN\nprograms"),("35,718","native conjugate\nmodels replayed"),("924 / 933","exact FHIR targets\n+ 4 official 5.4.1")]
for i,(val,lab) in enumerate(tiles):
    x=.655+(i%2)*.158; y=.255-(i//2)*.135
    box(ax,x,y,.148,.118,fc="#0d2b40",ec="#2a7a68",lw=.8,z=3)
    ax.text(x+.074,y+.072,val,color="#9ed7c6",fontsize=11.2,fontweight="bold",ha="center",va="center",zorder=4)
    ax.text(x+.074,y+.032,lab,color="#c5dcd5",fontsize=5.4,ha="center",va="center",zorder=4)
fig.savefig(FIG/"fig_graphical_abstract.pdf"); fig.savefig(FIG/"fig_graphical_abstract.png",dpi=220); plt.close(fig)

# =============================================================== EHR OVERVIEW
fig,ax=plt.subplots(figsize=(7.1,4.3)); ax.set_xlim(0,1); ax.set_ylim(0,1); ax.axis("off")
ax.add_patch(Rectangle((0,0),1,1,facecolor="#f7fbf9",edgecolor="none",zorder=0))
ax.text(.012,.972,"Overview of the healthcare-record (EHR) format pipeline",fontsize=9.8,fontweight="bold",color=NAVY,va="top")
# panels A B C
for x,w in ((.015,.305),(.335,.255),(.605,.38)):
    box(ax,x,.42,w,.475,fc="white",ec="#b9d6ce",lw=1.0,z=2)
# A
ax.text(.028,.868,"A · FHIR JSON + catalog",color=NAVY,fontsize=7.2,fontweight="bold",zorder=4)
alines=[("Observation",True),('/status → "final"',False),('/code → "2093-3" (LOINC)',False),('/value[x] → Quantity',False),('  value 215.0 mg/dL',False),('/component[*].value[x]',False)]
yy=.805
for txt,bold in alines:
    ax.text(.028,yy,txt,color=NAVY if bold else "#1c2e2b",fontsize=6.0,family="DejaVu Sans Mono",fontweight="bold" if bold else "normal",zorder=4)
    yy-=.037
ax.text(.028,.548,"R4: 649 definitions · 12,927 elements",fontsize=5.8,color="#1c2e2b",zorder=4)
ax.text(.028,.516,"R5: 295 definitions · 15,312 elements",fontsize=5.8,color="#1c2e2b",zorder=4)
ax.text(.028,.484,"base map Φ_R: pointer → element + type",fontsize=5.4,color="#3d5b55",zorder=4)
ax.text(.028,.454,"bindings: LOINC codes · UCUM units",fontsize=5.4,color="#3d5b55",zorder=4)
# B
ax.text(.348,.868,"B · GNN field graph",color=NAVY,fontsize=7.2,fontweight="bold",zorder=4)
root=(.360,.758)
brow=[("status",(.400,.812),"final"),("code",(.400,.758),"LOINC"),("value[x]",(.400,.704),"Quantity")]
leafx=.490
for name,(bx,by),leaf in brow:
    ax.plot([root[0],bx],[root[1],by],color=TEAL,lw=1.0,zorder=3)
    ax.plot([bx,leafx],[by,by],color=TEAL,lw=1.0,zorder=3)
    ax.add_patch(Circle((bx,by),.005,color=TEAL,zorder=4))
    ax.add_patch(Circle((leafx,by),.005,color=TEAL,zorder=4))
    ax.text(bx+.010,by,name,fontsize=4.7,va="center",color="#1c2e2b",zorder=5,bbox=dict(facecolor="white",edgecolor="none",pad=.45))
    ax.text(leafx+.010,by,leaf,fontsize=4.8,va="center",color="#1c2e2b",zorder=5)
ax.add_patch(Circle(root,.006,color=TEAL,zorder=4))
ax.text(root[0],root[1]+.024,"root",fontsize=4.7,ha="center",color="#3d5b55",zorder=5)
ax.text(.348,.602,"node x_v = ASCII token bytes",fontsize=5.5,color="#1c2e2b",zorder=4)
ax.text(.348,.570,"edge v → π(v) = parent occurrence",fontsize=5.5,color="#1c2e2b",zorder=4)
ax.text(.348,.538,"pointer ptr(v) = RFC 6901 path",fontsize=5.5,color="#1c2e2b",zorder=4)
ax.text(.348,.496,"reconstruct R(x,π) → SHA-256",fontsize=5.5,color="#3d5b55",zorder=4)
ax.text(.348,.466,"numeric lexemes remain exact",fontsize=5.3,color="#3d5b55",zorder=4)
# C
ax.text(.618,.868,"C · Typed projection & admission",color=NAVY,fontsize=7.0,fontweight="bold",zorder=4)
box(ax,.695,.775,.20,.070,fc="#e6f2ed",ec=TEAL,lw=.8,z=3)
ax.text(.795,.810,"Observation.value[x]",fontsize=5.9,ha="center",va="center",color=NAVY,fontweight="bold",zorder=4)
box(ax,.622,.645,.165,.085,fc="#f7fbf9",ec="#4a6fa5",lw=.8,z=3)
ax.text(.7045,.698,"Quantity",fontsize=5.9,ha="center",color=NAVY,fontweight="bold",zorder=4)
ax.text(.7045,.667,"value + unit (UCUM)",fontsize=5.1,ha="center",color="#3d5b55",zorder=4)
box(ax,.802,.645,.165,.085,fc="#f7fbf9",ec="#4a6fa5",lw=.8,z=3)
ax.text(.8845,.698,"CodeableConcept",fontsize=5.9,ha="center",color=NAVY,fontweight="bold",zorder=4)
ax.text(.8845,.667,"coded text / system",fontsize=5.1,ha="center",color="#3d5b55",zorder=4)
arrow(ax,.770,.772,.710,.733,color=GRAY,lw=.9)
arrow(ax,.820,.772,.880,.733,color=GRAY,lw=.9)
ax.text(.618,.607,"Base R4/R5 binding checks datatype, lexical value",fontsize=5.2,color="#1c2e2b",zorder=4)
ax.text(.618,.581,"and unit; official admission is tracked separately.",fontsize=5.2,color="#1c2e2b",zorder=4)
box(ax,.618,.458,.352,.09,fc="#fbf3e6",ec=AMBER,lw=.8,z=3)
ax.text(.794,.520,"Official HL7 Validator 7.0.10 trials",fontsize=6.0,ha="center",color="#7a4e12",fontweight="bold",zorder=4)
ax.text(.794,.488,"924/933 exact · 4 official 5.4.1 successors · 9 blockers",fontsize=5.0,ha="center",color="#7a4e12",zorder=4)
# arrows between panels
arrow(ax,.322,.675,.333,.675,color=AMBER,lw=1.4)
arrow(ax,.592,.675,.603,.675,color=AMBER,lw=1.4)
# bottom boxes
bottoms=[(.015,"Secondary record formats",["openEHR RM 1.1.0 typed JSON","OMOP CDM 5.4 PERSON projection","scope-limited · base JSON preserved"]),
         (.345,"Probabilistic field compiler",["catalog cardinalities + bindings","synthetic element-local likelihoods","separate from deterministic schema"]),
         (.675,"Cohort evidence layer",["NHANES waves → conjugate fits","native Julia/RxInfer receipts","8,137 held-out outcome contexts"])]
for x,title,lines_ in bottoms:
    box(ax,x,.205,.31,.17,fc="#eef4f2",ec="#b9d6ce",lw=.9,z=2)
    ax.text(x+.013,.347,title,fontsize=6.2,fontweight="bold",color=NAVY,zorder=4)
    for i,ln in enumerate(lines_):
        ax.text(x+.013,.306-i*.038,ln,fontsize=5.5,color="#1c2e2b",zorder=4)
# dark strip
ax.add_patch(Rectangle((.015,.028),.97,.152,facecolor="#0d2b40",edgecolor="none",zorder=1))
ax.text(.028,.160,"FHIR exact qualification and protocol separation",color="#9ed7c6",fontsize=6.5,fontweight="bold",zorder=4)
labels=[("924","verified exact",TEAL),("9","upstream blocked",RED),("4","official 5.4.1",AMBER),("12","molar LDL pairs","#6f86b3"),("0","synthetic wrappers","#5fa392")]
for i,(num,lab,col) in enumerate(labels):
    x=.032+i*.191
    ax.add_patch(Rectangle((x,.040),.173,.088,facecolor=col,edgecolor="none",alpha=.95,zorder=3))
    ax.text(x+.0865,.101,num,color="white",fontsize=9.2,fontweight="bold",ha="center",va="center",zorder=4)
    ax.text(x+.0865,.060,lab,color="white",fontsize=4.8,ha="center",va="center",zorder=4)
fig.savefig(FIG/"fig_ehr_overview.pdf"); plt.close(fig)

# =============================================================== STANDARDS
def edge_between(ax,p1,p2,r=.027,color="#c7a46a",lw=.9,alpha=.78,z=2):
    import math
    x1,y1=p1; x2,y2=p2; dx=x2-x1; dy=y2-y1; d=math.hypot(dx,dy)
    ux,uy=dx/d,dy/d
    ax.plot([x1+ux*r,x2-ux*r],[y1+uy*r,y2-uy*r],color=color,lw=lw,alpha=alpha,zorder=z)
fig,ax=plt.subplots(figsize=(7.1,2.95)); ax.set_xlim(0,1); ax.set_ylim(0,1); ax.axis("off")
ax.add_patch(Rectangle((0,0),1,1,facecolor="#f7fbf9",edgecolor="none",zorder=0))
ax.text(.012,.965,"Dual-domain standards and ontology landscape targeted by GNN Life",fontsize=8.8,fontweight="bold",color=NAVY,va="top")
box(ax,.015,.07,.44,.845,fc="white",ec="#b9d6ce",lw=1.0,z=1)
ax.text(.028,.855,"Healthcare record stack",fontsize=7.2,fontweight="bold",color=NAVY,zorder=3)
recs=[("FHIR R4 4.0.1","649 definitions · 12,927 elements",.69,TEAL),("FHIR R5 5.0.0","295 definitions · 15,312 elements",.575,TEAL),
      ("LOINC + UCUM","observation codes · units",.46,"#4a6fa5"),("openEHR RM 1.1.0","typed JSON index · version / audit",.345,"#4a6fa5"),
      ("OMOP CDM 5.4","PERSON projection · explicit mapping",.23,"#4a6fa5")]
for name,desc,y,col in recs:
    box(ax,.03,y,.41,.087,fc="#eef6f3",ec=col,lw=.9,z=2)
    ax.text(.042,y+.054,name,fontsize=6.5,fontweight="bold",color=NAVY,zorder=3)
    ax.text(.042,y+.025,desc,fontsize=5.5,color="#3d5b55",zorder=3)
ax.text(.03,.10,"FHIR catalogs · reversible field graphs · typed projections;\nopenEHR/OMOP adapters are bounded and base-JSON preserving.",fontsize=5.4,color="#3d5b55",zorder=3)
box(ax,.475,.07,.51,.845,fc="white",ec="#b9d6ce",lw=1.0,z=1)
ax.text(.488,.855,"Phenotype knowledge and exchange stack",fontsize=7.2,fontweight="bold",color=NAVY,zorder=3)
ont=[("HPO","20,606 terms",.565,.685,TEAL),("DPO","257 terms",.690,.685,TEAL),
     ("HAO","2,596 terms",.805,.685,"#4a6fa5"),("PATO","2,847 terms",.920,.685,"#4a6fa5"),
     ("uPheno","54,198 terms · 16,833 links",.700,.445,AMBER),
     ("Phenopackets v2","75 messages · 302 fields",.865,.445,"#8b6d3f")]
pos={n:(x,y) for n,d,x,y,c in ont}
for a,b in [("HPO","uPheno"),("DPO","uPheno"),("HAO","uPheno"),("PATO","uPheno"),("uPheno","Phenopackets v2"),("PATO","Phenopackets v2"),("HPO","Phenopackets v2")]:
    edge_between(ax,pos[a],pos[b])
for name,desc,x,y,col in ont:
    ax.add_patch(Circle((x,y),.027,color=col,alpha=.95,zorder=3,ec="white",lw=.7))
    ax.text(x,y,"PP" if name=="Phenopackets v2" else name.split()[0],color="white",fontsize=5.2 if name=="Phenopackets v2" else 5.6,fontweight="bold",ha="center",va="center",zorder=4)
    if y>.6:
        ax.text(x,y+.065,name,color=NAVY,fontsize=5.8,ha="center",fontweight="bold",zorder=4)
        ax.text(x,y+.042,desc,color="#3d5b55",fontsize=4.9,ha="center",zorder=4)
    else:
        ax.text(x,y-.053,name,color=NAVY,fontsize=5.8,ha="center",fontweight="bold",zorder=4)
        ax.text(x,y-.076,desc,color="#3d5b55",fontsize=4.9,ha="center",zorder=4)
ax.text(.488,.126,"OBO · OBO Graphs JSON · OWL RDF/XML · Phenopackets v2;",fontsize=5.2,color="#3d5b55",zorder=3)
ax.text(.488,.099,"four taxon-scoped standalone trait models.",fontsize=5.2,color="#3d5b55",zorder=3)
arrow(ax,.457,.50,.472,.50,color=AMBER,lw=1.2)
fig.tight_layout(); fig.savefig(FIG/"fig_standards.pdf"); plt.close(fig)

# =============================================================== STUDY DESIGN
fig,ax=plt.subplots(figsize=(7.1,3.1)); ax.set_xlim(0,1); ax.set_ylim(0,1); ax.axis("off")
ax.add_patch(Rectangle((0,0),1,1,facecolor="#f7fbf9",edgecolor="none",zorder=0))
ax.text(.012,.960,"Held-out GNN design: NHANES wave lattice, PSU roles and evaluation controls",fontsize=8.8,fontweight="bold",color=NAVY,va="top")
box(ax,.015,.13,.57,.785,fc="white",ec="#b9d6ce",lw=1.0,z=1)
ax.text(.028,.860,"Wave lattice: development → held-out cycles",fontsize=6.8,fontweight="bold",color=NAVY,zorder=3)
ax.text(.0975,.821,"development",fontsize=5.4,color="#3d5b55",ha="center",zorder=3)
ax.text(.2875,.821,"held-out",fontsize=5.4,color="#3d5b55",ha="center",zorder=3)
rows=[("B 2001–02","C 2003–04","Cardiovascular fitness (B → C)","#4a6fa5"),
      ("F 2009–10","G 2011–12","Spirometry panel (F → G)","#2a8a73"),
      ("H 2013–14","I 2015–16","Serum trace elements (H → I)","#4f8f7c"),
      ("I 2015–16","P 2017–20","Urine metals panel (I → P)","#5f9c8c"),
      ("P 2017–20","L 2021–23","Assays, oral health, endocrine,\nthyroid, smoking, weight, conditions,\nkidney, sleep (P → L)","#c7832b")]
centers=[.742,.622,.502,.382,.252]
for (dev,hold,desc,col),cy in zip(rows,centers):
    h=.092 if "\n" not in desc else .100
    box(ax,.03,cy-h/2,.135,h,fc=col,ec="none",rad=.010,z=2)
    ax.text(.0975,cy,dev,color="white",fontsize=5.7,ha="center",va="center",fontweight="bold",zorder=3)
    arrow(ax,.170,cy,.215,cy,color=col,lw=1.0)
    box(ax,.220,cy-h/2,.135,h,fc="#fbf3e6" if col=="#c7832b" else "#eef6f3",ec=col,lw=.9,rad=.010,z=2)
    ax.text(.2875,cy,hold,color="#1c2e2b",fontsize=5.7,ha="center",va="center",fontweight="bold",zorder=3)
    ax.text(.365,cy,desc,color="#1c2e2b",fontsize=5.0,va="center",linespacing=1.15,zorder=3)
ax.text(.03,.165,"Every pair: development wave → participant-disjoint held-out wave.",fontsize=5.2,color="#3d5b55",zorder=3)
# right: PSU partition
box(ax,.60,.48,.385,.435,fc="white",ec="#b9d6ce",lw=1.0,z=1)
ax.text(.613,.875,"Development PSU partition (hashed order)",fontsize=6.6,fontweight="bold",color=NAVY,zorder=3)
for i,(lab,col) in enumerate((("Fit",TEAL),("Prior donor","#4a6fa5"),("Tuning","#8fa8cc"))):
    x=.63+i*.115
    box(ax,x,.755,.10,.070,fc=col,ec="none",z=3)
    ax.text(x+.05,.790,lab,color="white",fontsize=5.1,ha="center",va="center",fontweight="bold",zorder=4)
box(ax,.63,.635,.335,.060,fc="#fbf3e6",ec=AMBER,lw=.9,z=3)
ax.text(.7975,.665,"Held-out wave untouched · evaluation rows only",color="#7a4e12",fontsize=5.6,ha="center",va="center",fontweight="bold",zorder=4)
ax.text(.613,.578,"Fit ≥ 30 rows / 7 PSUs · tuning ≥ 30 / 7 · held-out ≥ 45 / 10\nmasked-target invariance · disjoint cycles · design-weighted scoring",
        fontsize=5.0,color="#3d5b55",va="top",linespacing=1.25,zorder=3)
# right: qualification gates
box(ax,.60,.13,.385,.33,fc="white",ec="#b9d6ce",lw=1.0,z=1)
ax.text(.613,.430,"Qualification gates and controls",fontsize=6.6,fontweight="bold",color=NAVY,zorder=3)
checks=["published codebook + exact transport columns","disjoint waves & masked development PSUs","sparse / detection dispositions preserved","native oracle error ≤ 1e-10 per model","held-out target mutation invariance","exact typed FHIR / Phenopacket round-trip"]
for i,txt in enumerate(checks):
    y=.385-i*.036
    ax.add_patch(Circle((.619,y),.0052,color=TEAL,zorder=4))
    ax.text(.629,y,txt,fontsize=5.25,va="center",color="#1c2e2b",zorder=4)
ax.add_patch(Rectangle((.015,.035),.97,.07,facecolor="#0d2b40",edgecolor="none",zorder=1))
ax.text(.5,.070,"Post21–26: 665 evaluated contexts · 908,454 held-out endpoint rows · 2,607 native conjugate models · exact enumeration controls",
        color="#c5dcd5",fontsize=5.8,ha="center",va="center",zorder=3)
fig.tight_layout(); fig.savefig(FIG/"fig_study_design.pdf"); plt.close(fig)

print("front figures regenerated")
