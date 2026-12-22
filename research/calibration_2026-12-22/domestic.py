#!/usr/bin/env python3
"""Domestic walk-forward of a plain ridge Poisson model on Rakuten toto results (90 min). Research only.
Hyper-parameters are chosen on rounds 1618-1664 only; rounds 1665+ are the test. Writes domestic_predictions.json."""
import json,math,datetime as dt
import numpy as np
from scipy.optimize import minimize
H=json.load(open('data/analysis/rakuten_match_history_1596_1681_single_source.json'))
kata=lambda s:any('\u30a0'<=c<='\u30ff' for c in s) and s not in('いわき',)
rows=[]
for r,v in H.items():
    r=int(r)
    if not v['pay'] or r<1608: continue
    d=dt.date(*v['pay']).toordinal()
    for h,a,x,y in v['m']: rows.append((r,d,h,a,x,y))
J=set()
for r,d,h,a,x,y in rows:
    if r in (1608,1609,1610,1613,1614,1618,1645,1649,1675): J|={h,a}
grow=True
rows=[q for q in rows if not(kata(q[2]) or kata(q[3])) or (q[2] in J and q[3] in J)]
def fit(R,now,hl,rg):
    T=sorted({q[2] for q in R}|{q[3] for q in R});ix={t:i for i,t in enumerate(T)};n=len(T)
    h=np.array([ix[q[2]] for q in R]);a=np.array([ix[q[3]] for q in R]);x=np.array([q[4] for q in R],float);y=np.array([q[5] for q in R],float)
    w=.5**(np.array([now-q[1] for q in R])/hl)
    def f(p):
        at,de,mu,ho=p[:n],p[n:2*n],p[-2],p[-1];lh=mu+ho+at[h]-de[a];la=mu+at[a]-de[h];eh,ea=np.exp(lh),np.exp(la)
        v=(w*(eh-x*lh+ea-y*la)).sum()+rg*((at**2).sum()+(de**2).sum());rh=w*(eh-x);ra=w*(ea-y);g=np.zeros_like(p)
        np.add.at(g,h,rh);np.add.at(g,a,ra);np.add.at(g,n+a,-rh);np.add.at(g,n+h,-ra);g[:2*n]+=2*rg*p[:2*n];g[-2]=(rh+ra).sum();g[-1]=rh.sum();return v,g
    p=np.zeros(2*n+2);p[-2]=.2;p[-1]=.15;p=minimize(f,p,jac=True,method='L-BFGS-B').x;return ix,n,p
def pr(m,h,a):
    ix,n,p=m;s=lambda t,o:p[o+ix[t]] if t in ix else 0.
    lh=math.exp(p[-2]+p[-1]+s(h,0)-s(a,n));la=math.exp(p[-2]+s(a,0)-s(h,n))
    q=lambda l:np.array([math.exp(-l)*l**k/math.factorial(k) for k in range(11)]);X=np.outer(q(lh),q(la));P=np.array([np.tril(X,-1).sum(),np.trace(X),np.triu(X,1).sum()]);return P/P.sum(),lh,la
def walk(rs,hl,rg):
    o=[]
    for r in rs:
        te=[q for q in rows if q[0]==r]
        if not te: continue
        now=te[0][1];tr=[q for q in rows if q[1]<now-1 and q[0]<r]
        if len(tr)<60: continue
        m=fit(tr,now,hl,rg)
        for q in te:
            P,lh,la=pr(m,q[2],q[3]);o.append((r,q[2],q[3],P,0 if q[4]>q[5] else 1 if q[4]==q[5] else 2,lh,la,q[4],q[5]))
    return o
ll=lambda o:float(np.mean([-math.log(q[3][q[4]]) for q in o]))
if __name__=='__main__':
    print('rows',len(rows));best=None
    for hl in(120,240,480):
        for rg in(2,4,8,16,32):
            v=ll(walk(range(1618,1665),hl,rg));best=min(best or (9,),(v,hl,rg));print(hl,rg,round(v,4),end=' | ')
    v,hl,rg=best;print('\nchosen on 1618-1664',best)
    te=walk(range(1665,1682),hl,rg);print('test n',len(te),'LL',round(ll(te),4),'meanP',np.mean([q[3] for q in te],0).round(3),'actual',np.bincount([q[4] for q in te])/len(te))
    json.dump({'half_life_days':hl,'ridge':rg,'validation_logloss':v,'predictions':[dict(round=q[0],home=q[1],away=q[2],p_1_0_2=[round(float(z),4) for z in q[3]],lam=[round(q[5],3),round(q[6],3)],goals=[q[7],q[8]]) for q in te]},open('research/calibration_2026-12-22/domestic_predictions.json','w'),ensure_ascii=False,indent=0)
