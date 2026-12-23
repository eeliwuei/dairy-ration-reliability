"""Added after the results of analysis 6 were seen (not registered): (i) canonical evaluator on DM-corrected states v. fast flags; (ii) original Q3 v. Q2 choices under DM correction; (iii) row causes; (iv) error in the DM measurement used for corn-silage correction."""
import analyze_referee as A
from run_referee import *
C=A.C; n=20000; J=np.arange(n); out={}
def F(i):
    c=rc.load_cell(i); t,_,_=rc.parent_saved_test(c); old=np.load(c.formal_dir/"restricted/test_assignments.npz"); r={}
    for w in("all","corn"):
        N=bits(np.load(R/"runs"/f"{i}__dmcorr__{w}.npz"),"nine"); x=fixdm(c,t,w); e=rc.evaluate(c,x,old["Q2_postUA_0p5"]); assert np.array_equal(e["failure"],N[J,old["Q2_postUA_0p5"]])
        r[w]={k:(N[J,old["Q2_"+k]],N[J,old["Q3_"+k]]) for k in("ideal_delta","postUA_0p1","postUA_0p5")}
    g=np.random.default_rng(20261223).standard_normal(n)
    for s in(.0145,.034):
        d=np.array(t.d,float); d[:,c.corn]=c.dm_mean[c.corn]*d[:,c.corn]/np.clip(d[:,c.corn]+s*g,.05,1); x=c.DrawSet(np.asarray(t.theta),np.minimum(d,1.),t.stream,f"{t.stream_id}|e{s}",t.model_id,t.model_fingerprint,t.ingredient_ids,t.nutrient_ids,t.is_synthetic); assert (d<=1).mean()>.999,(d>1).sum()
        r[f"err{s}"]={k:rc.evaluate(c,x,old["Q2_"+k])["failure"] for k in("ideal_delta","postUA_0p1","postUA_0p5")}
    return i,r
if __name__=="__main__":
    with ProcessPoolExecutor(6) as ex: X=dict(ex.map(F,rc.CELLS))
    print("canonical evaluator agrees for 12 x 20,000 choices")
    for c in "AC":
        for w in("all","corn"):
            for k in X[C[c][0]][w]: A.contrast(f"dmcorr {w} Q2-Q3|{k}",c,[X[i][w][k] for i in C[c]]); print(c,w,k,"Q3",[round(100*X[i][w][k][1].mean(),3) for i in C[c]])
        for s in(.0145,.034): print(c,"DM measurement error",s,{k:[round(100*X[i][f"err{s}"][k].mean(),2) for i in C[c]] for k in("ideal_delta","postUA_0p1","postUA_0p5")})
