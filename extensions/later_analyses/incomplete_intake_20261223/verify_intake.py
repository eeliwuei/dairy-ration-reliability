"""Independent check: own refusal arithmetic, refusals applied to the ration amounts (not to DM), one state at a time."""
import sys; sys.dont_write_bytecode=True
from pathlib import Path; H=Path(__file__).absolute().parent; sys.path.insert(0,str(H.parent/"external_replay_20261220"))
import numpy as np, replay_common as rc
from concurrent.futures import ProcessPoolExecutor
def one(i):
    c=rc.load_cell(i); t,_,_=rc.parent_saved_test(c); g=np.random.default_rng(7); ix=np.sort(g.choice(20000,120,replace=False)); d=np.asarray(t.d); base=np.load(H/"runs"/i/"U5.npz")["refusal"]
    acts=np.load(c.formal_dir/"restricted/test_assignments.npz"); ok=n=0; md=0.
    row=lambda e:list(next(x for x in c.spec.events if x.event_id=="main_reference_plan_domain").members)
    for s,k in (("U2",None),("U5",None),("U10",None),("C5",None),("S5r3",3),("S5all",0)):
        z=np.load(H/"runs"/i/f"{s}.npz"); r=z["refusal"]; assert np.corrcoef(np.argsort(np.argsort(r)),np.argsort(np.argsort(base)))[0,1]>.999
        for p in("Q2_postUA_0p5","Q3_raw_noise_0p5"):
            for j in ix:
                q=np.array(c.q[acts[p][j]],float); off=q*d[j]; T=r[j]*off.sum()
                if s=="C5": eat=q/.95*(1-r[j])
                elif k is None: eat=q*(1-r[j])
                else:
                    F=off[:2].sum(); O=off[2:].sum()            # corn silage and hay are the first two ingredients
                    fr=T/F if k==0 else k*T/(k*F+O); ot=0 if k==0 else T/(k*F+O); eat=q*np.r_[[1-fr]*2,[1-ot]*(len(q)-2)]
                ev=c.evaluate_reference(eat,t.reordered(scenario_order=np.array([j])),c.spec); f=bool(ev.event_violation[row and "main_reference_plan_domain"][0] or ev.event_unknown["main_reference_plan_domain"][0]); n+=1; ok+=f==bool(z[p+"__failure"][j])
                md=max(md,abs(float(ev.energy.reference_margin_mcal_d[0])-float(z[p+"__margin"][j,0])))
    return i,ok,n,md
if __name__=="__main__":
    with ProcessPoolExecutor(6) as ex:
        for x in ex.map(one,rc.CELLS): print(x)
