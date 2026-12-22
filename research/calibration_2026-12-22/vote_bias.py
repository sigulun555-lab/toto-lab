#!/usr/bin/env python3
"""Bias of official toto vote shares vs results. Research only. Run from repo root."""
import json,io,contextlib,runpy,glob,re,numpy as np
with contextlib.redirect_stdout(io.StringIO()): c=runpy.run_path('research/calibration_2026-12-22/compare.py')
D=[(k[0],c['MK'][k],c['y'][k]) for k in c['KM']]
H=json.load(open('data/analysis/rakuten_match_history_1596_1681_single_source.json'))
o=lambda a,b:0 if a>b else 1 if a==b else 2
m=json.load(open('data/overseas/market/round_1678_v2_1730_20261208T083036Z.json'))['matches'];r=H['1678']['m']
D+=[(1678,np.array([x['homePct'],x['drawPct'],x['awayPct']])/(x['homePct']+x['drawPct']+x['awayPct']),o(*r[x['matchNumber']-1][2:])) for x in m]
mk=json.load(open(glob.glob('data/overseas/market/round_1682_v2_*.json')[0]))
R=[json.loads(l) for l in open('results/pending_single_source/round_1682_toto13.jsonl')]
def find(z):
    if isinstance(z,dict):
        for k,v in z.items():
            q=find(v)
            if q: return q
    if isinstance(z,list):
        if len(z)==13 and all(isinstance(a,list) and len(a)==3 for a in z): return z
        if len(z)==13 and all(isinstance(a,dict) and 'homePct' in a for a in z): return [[a['homePct'],a['drawPct'],a['awayPct']] for a in z]
        for v in z:
            q=find(v)
            if q: return q
q=find(mk);print('1682 market found',bool(q),str(mk)[:200] if not q else '')
if q: D+=[(1682,np.array(p,float)/sum(p),{1:0,0:1,2:2}[x['result']]) for p,x in zip(q,R)]
P=np.array([d[1] for d in D]);y=np.array([d[2] for d in D]);g=[d[0] for d in D];n=len(y);rng=np.random.default_rng(5)
ll=lambda Q:-np.log(Q[np.arange(n),y])
u=sorted(set(g));ix=[np.array([i for i,x in enumerate(g) if x==k]) for k in u]
def ci(d):
    z=[]
    for _ in range(4000):
        k=np.concatenate([ix[i] for i in rng.integers(0,len(u),len(u))]);z.append(d[k].mean())
    return np.percentile(z,[2.5,97.5]).round(3).tolist()
print('n',n,'rounds',u,'LL',ll(P).mean().round(4));E=np.eye(3)[y]
for i,t in enumerate(['home','draw','away']): print(t,'vote',P[:,i].mean().round(3),'actual',E[:,i].mean().round(3),'actual-vote ci',ci(E[:,i]-P[:,i]))
f=P.max(1);h=(P.argmax(1)==y)
for a,b in((0,.45),(.45,.55),(.55,.65),(.65,1.01)):
    s=(f>=a)&(f<b);print('favourite',a,b,'n',s.sum(),'vote',f[s].mean().round(3),'hit',h[s].mean().round(3))
for t in(.7,.8,.9,1.1,1.2,1.3):
    Q=P**t;Q/=Q.sum(1,keepdims=True);d=ll(P)-ll(Q);print('power',t,'gain',d.mean().round(4),ci(d))
