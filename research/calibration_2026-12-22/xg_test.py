#!/usr/bin/env python3
"""Does match xG improve a ridge Poisson model? 9 European leagues, 2026/27 weekly walk-forward. Research only.
Usage: xg_test.py <dir eu>. Target strength data y = w*xG+(1-w)*goals for 2026/27 (2025/26 has goals only)."""
import sys,csv,math,datetime as dt,numpy as np,json
from multiprocessing import Pool
from scipy.optimize import minimize
O=sys.argv[1];LG=['E0','E1','D1','D2','SP1','I1','F1','N1','P1']
def load(l):
    R=[]
    for s in('2526','2627'):
        for r in csv.DictReader(open(f'{O}/{s}_{l}.csv',encoding='utf-8-sig',errors='replace')):
            if not r.get('FTHG'): continue
            d=dt.datetime.strptime(r['Date'],'%d/%m/%Y').toordinal();x=(float(r['HxG']),float(r['AxG'])) if r.get('HxG') else None
            o=np.array([1/float(r['Avg'+k]) for k in 'HDA'])
            R.append((s,d,r['HomeTeam'],r['AwayTeam'],int(r['FTHG']),int(r['FTAG']),x,o/o.sum()))
    return R
def fit(R,now,w,hl=240,rg=4):
    T=sorted({q[2] for q in R}|{q[3] for q in R});ix={t:i for i,t in enumerate(T)};n=len(T);h=np.array([ix[q[2]] for q in R]);a=np.array([ix[q[3]] for q in R])
    X=np.array([w*q[6][0]+(1-w)*q[4] if q[6] else q[4] for q in R]);Y=np.array([w*q[6][1]+(1-w)*q[5] if q[6] else q[5] for q in R]);W=.5**((now-np.array([q[1] for q in R]))/hl)
    def f(p):
        lh=p[-2]+p[-1]+p[h]-p[n+a];la=p[-2]+p[a]-p[n+h];eh,ea=np.exp(lh),np.exp(la);rh=W*(eh-X);ra=W*(ea-Y);g=np.zeros_like(p)
        np.add.at(g,h,rh);np.add.at(g,a,ra);np.add.at(g,n+a,-rh);np.add.at(g,n+h,-ra);g[:2*n]+=2*rg*p[:2*n];g[-2]=(rh+ra).sum();g[-1]=rh.sum();return (W*(eh-X*lh+ea-Y*la)).sum()+rg*(p[:2*n]**2).sum(),g
    p=np.zeros(2*n+2);p[-2]=.2;p[-1]=.2;return ix,n,minimize(f,p,jac=True,method='L-BFGS-B').x
def pr(m,h,a):
    ix,n,p=m;s=lambda t,o:p[o+ix[t]] if t in ix else 0.
    q=lambda l:np.array([math.exp(-l)*l**k/math.factorial(k) for k in range(11)]);X=np.outer(q(math.exp(p[-2]+p[-1]+s(h,0)-s(a,n))),q(math.exp(p[-2]+s(a,0)-s(h,n))));P=np.array([np.tril(X,-1).sum(),np.trace(X),np.triu(X,1).sum()]);return P/P.sum()
WS=[0,.3,.5,.7,1]
def run(l):
    R=load(l);out=[];c=dt.date(2026,10,5).toordinal()
    while c<dt.date(2026,12,22).toordinal():
        te=[q for q in R if c<=q[1]<c+7];tr=[q for q in R if q[1]<c]
        if te:
            M=[fit(tr,c,w) for w in WS]
            for q in te: out.append((c,l,[pr(m,q[2],q[3]) for m in M],q[7],0 if q[4]>q[5] else 1 if q[4]==q[5] else 2))
        c+=7
    return out
if __name__=='__main__':
    with Pool(4) as p: A=[x for r in p.map(run,LG) for x in r]
    y=np.array([a[4] for a in A]);i=np.arange(len(y));g=np.array([a[0] for a in A]);L=lambda Q:-np.log(Q[i,y]);P=[np.array([a[2][k] for a in A]) for k in range(len(WS))];O_=np.array([a[3] for a in A]);rng=np.random.default_rng(1);u=np.unique(g);ix=[np.where(g==k)[0] for k in u]
    ci=lambda d:np.percentile([d[np.concatenate([ix[j] for j in rng.integers(0,len(u),len(u))])].mean() for _ in range(4000)],[2.5,97.5]).round(4).tolist()
    print('n',len(y),'weeks',len(u),'odds LL',L(O_).mean().round(4),'acc',(O_.argmax(1)==y).mean().round(3))
    for w,Q in zip(WS,P): d=L(P[0])-L(Q);print('xG weight',w,'LL',L(Q).mean().round(4),'acc',(Q.argmax(1)==y).mean().round(3),'gain vs goals',d.mean().round(4),ci(d),'| odds.7+model.3',L(.7*O_+.3*Q).mean().round(4))
    d=L(P[0])-L(O_);print('odds gain vs goals model',d.mean().round(4),ci(d))
    f=O_.max(1);print('odds calibration',[(a,int(((f>=a)&(f<b)).sum()),f[(f>=a)&(f<b)].mean().round(3),(O_.argmax(1)==y)[(f>=a)&(f<b)].mean().round(3)) for a,b in((0,.45),(.45,.55),(.55,.65),(.65,1))])
