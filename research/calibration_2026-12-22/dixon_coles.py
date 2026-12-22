#!/usr/bin/env python3
"""Dixon-Coles rho on walk-forward plain Poisson lambdas (domestic + overseas). Research only."""
import sys,json,math,datetime as dt,numpy as np
sys.path[:0]=['research/calibration_2026-12-22','scripts']
import domestic as D, overseas_poisson_1678 as M
S={}
S['domestic']=[(q[0],q[5],q[6],q[4]) for q in D.walk(range(1618,1682),480,8)]
R=M.load_matches();u=dt.timezone.utc;c=dt.datetime(2026,9,21,tzinfo=u);o=[]
while c<dt.datetime(2026,12,21,tzinfo=u):
    te=[r for r in R if c<=r[1]<c+dt.timedelta(7) and r[2]!='UCL' and not r[2].startswith('espn')]
    if te:
        m=M.fit([r for r in R if r[1]<c],c,half_life=240,ridge=5)
        for r in te:
            q=M.predict(m,r[3],r[4],r[2])
            if q: o.append((c.date().isoformat(),*q[1],0 if r[5]>r[6] else 1 if r[5]==r[6] else 2))
    c+=dt.timedelta(7)
S['overseas']=o
def P(l,a,rho):
    f=lambda z:np.array([math.exp(-z)*z**k/math.factorial(k) for k in range(11)]);X=np.outer(f(l),f(a))
    X[0,0]*=1-l*a*rho;X[0,1]*=1+l*rho;X[1,0]*=1+a*rho;X[1,1]*=1-rho
    p=np.array([np.tril(X,-1).sum(),np.trace(X),np.triu(X,1).sum()]);return p/p.sum()
rng=np.random.default_rng(3);out={}
for n,s in S.items():
    b={}
    L={r:np.array([-math.log(P(l,a,r)[y]) for _,l,a,y in s]) for r in(.05,0,-.05,-.1,-.15)}
    g=sorted({x[0] for x in s});ix=[np.array([i for i,x in enumerate(s) if x[0]==k]) for k in g]
    for r,v in L.items():
        d=v-L[0];z=[]
        for _ in range(4000):
            k=rng.integers(0,len(g),len(g));z.append(sum(d[ix[i]].sum() for i in k)/sum(len(ix[i]) for i in k))
        b[str(r)]={'logloss':round(float(v.mean()),4),'worse_than_rho0':round(float(d.mean()),4),'ci95':[round(float(q),4) for q in np.percentile(z,[2.5,97.5])],'mean_draw':round(float(np.mean([P(l,a,r)[1] for _,l,a,_ in s])),3)}
    out[n]={'n':len(s),'actual_draw':round(float(np.mean([x[3]==1 for x in s])),3),'rho':b}
json.dump(out,open('research/calibration_2026-12-22/dixon_coles_summary.json','w'),indent=1)
for n in out: print(n,out[n]['n'],out[n]['actual_draw']);[print('  ',r,v) for r,v in out[n]['rho'].items()]
