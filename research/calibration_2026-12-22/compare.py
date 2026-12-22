#!/usr/bin/env python3
"""Same-match comparison: production engine (model only) vs plain ridge Poisson, test rounds 1665+. Research only."""
import json,glob,numpy as np
S={(p['round'],i):p for r in range(1665,1682) for i,p in enumerate([q for q in json.load(open('research/calibration_2026-12-22/domestic_predictions.json'))['predictions'] if q['round']==r],1)}
E={};MK={};chk=[]
def put(r,i,p,h,mk=None):
    q=S.get((r,i))
    if not q: return
    E[(r,i)]=np.array(p,float)/sum(p);chk.append((r,i,h,q['home']))
    if mk: MK[(r,i)]=np.array(mk,float)/sum(mk)
o=lambda d:[d['1'],d['0'],d['2']]
mv={}
for f in glob.glob('predictions/round_*_Claude*v2.jsonl')+glob.glob('predictions/round_*_ChatGPT*.jsonl'):
    for l in open(f):
        x=json.loads(l)
        if x.get('marketVoteShare') and 'matchNumber' in x: mv.setdefault((x['round'],x['matchNumber']),o(x['marketVoteShare']))
for r in (1665,1668,1669,1670,1672,1674,1675,1676):
    for l in open(f'predictions/round_{r}_Claude.jsonl'):
        x=json.loads(l)
        if x.get('revisionOf'): continue
        put(r,x['matchNumber'],o(x['probabilities']),x['homeTeam'],mv.get((r,x['matchNumber'])))
t=lambda d:[d['home'],d['draw'],d['away']]
for x in json.load(open('data/domestic/round_1679/round_1679_Claude_v2.json'))['matches']: put(1679,x['no'],t(x['modelOnly']),x['home'],t(x['market']))
V=[[39.92,30.05,30.03],[12.97,19.58,67.45],[20.98,22.19,56.83],[30.24,30.45,39.31],[35.77,24.06,40.17],[48.20,26.94,24.86],[24.43,27.87,47.70],[68.30,19.20,12.50],[37.48,30.20,32.32],[23.55,27.49,48.96]]
for i,x in enumerate(json.load(open('data/domestic/round_1681/round_1681_Claude_v2.json'))['matches'],1): put(1681,i,t(x['model_only']['outcome']),x['key'],V[i-1])
K=sorted(E);y={k:(0 if S[k]['goals'][0]>S[k]['goals'][1] else 1 if S[k]['goals'][0]==S[k]['goals'][1] else 2) for k in K}
P={k:np.array(S[k]['p_1_0_2'])/sum(S[k]['p_1_0_2']) for k in K};rng=np.random.default_rng(7)
def ll(f,ks): return np.array([-np.log(f(k)[y[k]]) for k in ks])
def ci(d,ks):
    u=sorted({k[0] for k in ks});a=[np.array([v for v,k in zip(d,ks) if k[0]==r]) for r in u];z=[]
    for _ in range(10000):
        s=[a[i] for i in rng.integers(0,len(u),len(u))];z.append(sum(q.sum() for q in s)/sum(len(q) for q in s))
    return [round(float(q),4) for q in np.percentile(z,[2.5,97.5])]
def fl(p): q=(p*np.array([1,.9,1]))**.8;return q/q.sum()
out={'name_check_sample':chk[::17],'n':len(K),'rounds':sorted({k[0] for k in K})}
def row(n,f,ks): return {'logloss':round(float(ll(f,ks).mean()),4),'accuracy':round(float(np.mean([f(k).argmax()==y[k] for k in ks])),3)}
out['model_only']={'engine':row('',lambda k:E[k],K),'engine_flattened(0.8,draw0.9)':row('',lambda k:fl(E[k]),K),'simple_poisson':row('',lambda k:P[k],K),'uniform':1.0986}
d=ll(lambda k:E[k],K)-ll(lambda k:P[k],K);out['engine_minus_simple']={'mean':round(float(d.mean()),4),'ci95_round_bootstrap':ci(d,K),'by_round':{r:round(float(np.mean([v for v,k in zip(d,K) if k[0]==r])),3) for r in out['rounds']}}
d=ll(lambda k:fl(E[k]),K)-ll(lambda k:P[k],K);out['flattened_minus_simple']={'mean':round(float(d.mean()),4),'ci95':ci(d,K)}
KM=[k for k in K if k in MK];mix=lambda a,w:(lambda k:w*a[k]+(1-w)*MK[k])
out['with_market']={'n':len(KM),'rounds':sorted({k[0] for k in KM}),'market_only':row('',lambda k:MK[k],KM),**{f'{n}_w{w}':row('',mix(a,w),KM) for n,a in(('engine',E),('simple',P)) for w in(.1,.2,.3,.5)}}
d=ll(mix(E,.3),KM)-ll(mix(P,.3),KM);out['blend30_engine_minus_simple']={'mean':round(float(d.mean()),4),'ci95':ci(d,KM)}
d=ll(lambda k:MK[k],KM)-ll(mix(P,.3),KM);out['market_minus_blend30_simple']={'mean':round(float(d.mean()),4),'ci95':ci(d,KM)}
json.dump(out,open('research/calibration_2026-12-22/compare_summary.json','w'),ensure_ascii=False,indent=1);print(json.dumps(out,ensure_ascii=False,indent=0))
