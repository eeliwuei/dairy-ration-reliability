"""Main-text Fig. 4 (pool size and feed cost), drawn from Supplementary Data Table S42.1. Usage: python make_pool_size_cost_figure.py OUT.pdf"""
import csv, sys
from pathlib import Path
import matplotlib; matplotlib.use("pdf"); import matplotlib.pyplot as plt
R={(x["item"],x["case"]):x for x in csv.DictReader(open(Path(__file__).resolve().parents[2]/"data/aggregate_results/later_analyses_tables/S42_1_failure_rates.csv"))}; v=lambda k,c:[float(R[k,c][r]) for r in("r0","r1","r2")]
plt.rcParams.update({"font.family":"Arial","font.size":8,"axes.spines.top":False,"axes.spines.right":False,"pdf.fonttype":42}); f,ax=plt.subplots(2,2,figsize=(6.9,5.2)); B,O="#0072B2","#D55E00"; S=(10,20,40,80,160,320); K={"A":([24,21,18],599),"C":([13,15,11],978)}
for j,c in enumerate("AC"):
    a=ax[0,j]; m=[sum(v(f"random{s}|ideal",c))/3 for s in S]; a.fill_between(S,[float(R[f"random{s}|ideal",c]["low"]) for s in S],[float(R[f"random{s}|ideal",c]["high"]) for s in S],color=B,alpha=.18,lw=0); a.plot(S,m,"o-",color=B,ms=3.5,label="Random subsets of the full pool")
    a.plot(K[c][0],v("Q3|ideal",c),"^",color=O,ms=5,label="Compressed pool"); a.plot([K[c][1]]*3,v("Q2|ideal",c),"s",color="k",ms=4,mfc="none",label="Full pool"); a.set_xscale("log"); a.set_xticks([10,30,100,300,1000]); a.set_xticklabels([10,30,100,300,1000]); a.minorticks_off(); a.set_ylim(0,10.5); a.set_xlabel("Rations in the pool"); a.set_ylabel("Failure (%)"); a.set_title(f"({'ab'[j]}) Case {c}: pool size",loc="left")
    b=ax[1,j]
    for q,col,mk,l in(("Q2","k","s","Full pool"),("Q3",O,"^","Compressed pool")):
        xs=[x for x in(1.02,1.04,1.06,1.08,1.1,1.12,1.14,1.16) if (f"cap_{q}_{x}|ideal",c) in R]
        for r in range(3): b.plot([v(f"cap_{q}_{x}|ideal|cost",c)[r] for x in xs],[v(f"cap_{q}_{x}|ideal",c)[r] for x in xs],mk+"-",color=col,ms=3.5,mfc="none",lw=.7,label=l if r==0 else None)
    b.set_ylim(0,36); b.set_xlabel("Mean feed cost relative to M0"); b.set_ylabel("Failure (%)"); b.set_title(f"({'cd'[j]}) Case {c}: cost limit",loc="left")
ax[0,0].legend(frameon=False); ax[1,0].legend(frameon=False); f.tight_layout(); f.savefig(sys.argv[1])
