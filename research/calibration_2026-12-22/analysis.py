#!/usr/bin/env python3
"""Out-of-sample check of the pre-registered shadow (t=0.8, draw x0.9). Research only.
A: J-League, 236 matches: score matrix rebuilt from the k=10 walk-forward GOAL3 outputs (independent margins).
B: Overseas leagues: weekly walk-forward of the Poisson model in scripts/overseas_poisson_1678.py.
Run from the repo root: python3 research/calibration_2026-12-22/analysis.py"""
import json,math,sys,datetime as dt,collections
import numpy as np
sys.path.insert(0,'scripts')
import overseas_poisson_1678 as M
rng=np.random.default_rng(20261222)
def outcome(h,a): return 0 if h>a else 1 if h==a else 2   # home, draw, away
def tr(P,t,d):
    Q=P*np.array([1,d,1]);Q=Q**t;return Q/Q.sum(1,keepdims=True)
def L(P,y): return -np.log(np.clip(P[np.arange(len(y)),y],1e-9,1))
def rps(P,y):
    O=np.eye(3)[y];return ((np.cumsum(P,1)-np.cumsum(O,1))[:,:2]**2).sum(1)/2
def boot(diff,grp,n=4000):
    u=sorted(set(grp));ix={g:np.array([i for i,x in enumerate(grp) if x==g]) for g in u}
    S=np.array([diff[ix[g]].sum() for g in u]);N=np.array([len(ix[g]) for g in u])
    k=rng.integers(0,len(u),(n,len(u)));v=S[k].sum(1)/N[k].sum(1);return [round(float(x),4) for x in np.percentile(v,[2.5,97.5])]
def report(name,P,y,grp,base):
    out={'n':len(y),'groups':len(set(grp)),'logloss':round(L(P,y).mean(),4),'rps':round(rps(P,y).mean(),4),'uniform_logloss':round(math.log(3),4),'base_rate_logloss':round(L(base,y).mean(),4),
     'accuracy':round(float((P.argmax(1)==y).mean()),3),'mean_p':[round(float(x),3) for x in P.mean(0)],'actual':[round(float((y==i).mean()),3) for i in range(3)],
     'p_draw_when_draw':round(float(P[y==1,1].mean()),3),'p_draw_when_not':round(float(P[y!=1,1].mean()),3)}
    V={}
    for t,d in [(.8,.9),(.8,1),(1,.9),(.9,1),(1,1.1),(1.1,1),(1.2,1)]:
        Q=tr(P,t,d);df=L(P,y)-L(Q,y);V[f't{t}_draw{d}']={'logloss':round(L(Q,y).mean(),4),'gain':round(float(df.mean()),4),'gain95':boot(df,grp)}
    out['variants(gain>0 = better than original)']=V
    fav=P.max(1);out['favourite_bins']=[{'range':[a,b],'n':int(m.sum()),'mean_p':round(float(fav[m].mean()),3),'hit':round(float((P.argmax(1)==y)[m].mean()),3)} for a,b in [(0,.4),(.4,.5),(.5,.6),(.6,1.01)] if (m:=(fav>=a)&(fav<b)).sum()]
    q=np.quantile(P[:,1],[0,1/3,2/3,1]);out['draw_terciles']=[{'n':int(m.sum()),'mean_p':round(float(P[m,1].mean()),3),'actual':round(float((y[m]==1).mean()),3)} for i in range(3) if (m:=(P[:,1]>=q[i])&((P[:,1]<q[i+1])|(i==2))).sum()]
    return out
res={}
# A
rows=json.load(open('research/goal3_k6_k10_2026-11-10/goal3_outer_matches.json'));by=collections.defaultdict(dict)
for r in rows: by[r['match']][r['side']]=r
def pois(p0):   # buckets are plain Poisson; recover the mean from P(0)
    m=-math.log(p0);v=np.array([math.exp(-m)*m**g/math.factorial(g) for g in range(13)]);return v/v.sum()
P=[];y=[];g=[];chk=0;skip=0
hist={}
for k,s in by.items():
    if len(s)<2: skip+=1;continue
    H,A=s['home'],s['away'];h=pois(H['p_k10'][0]);a=pois(A['p_k10'][0]);chk=max(chk,abs(h[1]-H['p_k10'][1]),abs(a[2]-A['p_k10'][2]))
    if H['actual']==A['actual']==3: skip+=1;continue   # 3+ vs 3+ : winner unknown from buckets
    X=np.outer(h,a);P.append([np.tril(X,-1).sum(),np.trace(X),np.triu(X,1).sum()]);y.append(outcome(H['actual'],A['actual']));g.append(H['date'])
P=np.array(P);y=np.array(y)
res['A_jleague']=report('A',P,y,g,np.tile([np.mean(y==i) for i in range(3)],(len(y),1)))
res['A_jleague'].update(rebuild_max_error=round(float(chk),5),skipped=skip,base_rate_note='in-sample base rate (favourable to the baseline)')
# B
R=[r for r in M.load_matches()];utc=dt.timezone.utc
P=[];y=[];g=[];B=[];c=dt.datetime(2026,9,21,tzinfo=utc)
while c<dt.datetime(2026,12,21,tzinfo=utc):
    te=[r for r in R if c<=r[1]<c+dt.timedelta(7) and r[2]!='UCL' and not r[2].startswith('espn')];trn=[r for r in R if r[1]<c]
    if te:
        mod=M.fit(trn,c,half_life=240,ridge=5);b=np.bincount([outcome(r[5],r[6]) for r in trn],minlength=3)/len(trn)
        for r in te:
            try: q=M.predict(mod,r[3],r[4],r[2])
            except TypeError: q=M.predict(mod,r[3],r[4])
            if q is None: continue
            P.append(q[0]);y.append(outcome(r[5],r[6]));g.append(c.date().isoformat());B.append(b)
    c+=dt.timedelta(7)
P=np.array(P,float);P/=P.sum(1,keepdims=True)
res['B_overseas']=report('B',P,np.array(y),g,np.array(B))
json.dump(res,open('research/calibration_2026-12-22/summary.json','w'),ensure_ascii=False,indent=1);print(json.dumps(res,ensure_ascii=False,indent=0))
