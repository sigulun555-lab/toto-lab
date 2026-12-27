import sys; S=sys.argv[1]; ROOT=sys.argv[0]
sys.argv=['x',S+'/cup']; exec(open('research/cup_odds_2026-12-27/cl_test.py').read().split("ROWS=")[0])
YF=y; sys.argv=['x',S+'/fa']; src=open('research/fa_cup_tier_2026-12-26/cup_ties.py').read().split('def job(day)')[0]; exec(src)
sys.argv=['x',S+'/cup']
R=[r for r in R if r['league']=='eng.fa' and r['odds']]
def key2(r):
    y0=int(r['ko'][2:4])-1; h,w=FD.get(r['home'],r['home']),FD.get(r['away'],r['away']); return y0,h,w,TIER.get((y0,h)),TIER.get((y0,w))
def job2(day):
    now=dt.datetime.combine(day,dt.time(),dt.timezone.utc); te=[(r,key2(r)) for r in R if r['t'].date()==day]; te=[z for z in te if z[1][3] and z[1][4]]
    if not te: return []
    y0=te[0][1][0]; M=m.fit([q for q in LG if q[1]<now and int(q[2][3:])>=y0-1],now)
    out=[]
    for r,k in te:
        p=m.predict(M,k[1],k[2],f'E0_{y0}')
        if p: out.append((r['id'],k[3:],p[0]))
    return out
if __name__=='__main__':
    with ProcessPoolExecutor(4) as ex: Z=[z for o in ex.map(job2,sorted({r['t'].date() for r in R})) for z in o]
    B={r['id']:r for r in R}; un={x for r in R for x in(FD.get(r['home'],r['home']),FD.get(r['away'],r['away'])) if not any((y,x) in TIER for y in range(20,27))}
    print('対象',len(Z),'名簿外（3部以下など）',len(un),sorted(un)[:60])
    for nm_,f in (('FA 1部2部すべて',lambda t:True),('1部同士',lambda t:t==(1,1)),('1部対2部',lambda t:t[0]!=t[1]),('2部同士',lambda t:t==(2,2))):
        K=[z for z in Z if f(z[1])]; M=np.array([z[2] for z in K]);O=np.array([B[z[0]]['odds'] for z in K])
        rep(nm_,{'計算だけ':M,'オッズ5計算5':.5*M+.5*O,'オッズ7計算3':.3*M+.7*O,'オッズだけ':O},[YF(B[z[0]]) for z in K],'計算だけ',[str(B[z[0]]['t'].date()) for z in K])
