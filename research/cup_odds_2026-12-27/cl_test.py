import json,sys,re,collections,datetime as dt,unicodedata,statistics as st
from concurrent.futures import ProcessPoolExecutor
import numpy as np
sys.path.insert(0,'scripts'); import overseas_predict_round as P, auto_collect as a
m=P.m
R=json.load(open(sys.argv[1]+'/cup.json'))
rng=np.random.default_rng(7)
def nm(s): return re.sub('[^a-z]','',unicodedata.normalize('NFKD',s.replace('ø','o').replace('Ø','O')).encode('ascii','ignore').decode().lower())
def score(r):
    if r['status']=='STATUS_FULL_TIME': return tuple(map(int,r['score']))
    h,w=r['ls'].get('home') or [],r['ls'].get('away') or []
    return (int(h[0])+int(h[1]),int(w[0])+int(w[1])) if len(h)>=3 and len(w)>=3 else None
for r in R:
    r['s90']=score(r); r['odds']=list(np.array(list(r['books'].values())).mean(0)/np.array(list(r['books'].values())).mean(0).sum()) if r['books'] else None
    r['t']=dt.datetime.fromisoformat(r['ko'].replace('Z','+00:00'))
bad=[r for r in R if r['s90'] is None]; print('90分不明',len(bad),'延長/PK',sum(r['status']!='STATUS_FULL_TIME' for r in R))
def y(r): h,w=r['s90']; return 0 if h>w else 1 if h==w else 2
def rep(name,Ps,Y,base,cl=None):
    Y=np.array(Y);L={k:-np.log(np.array(v)[np.arange(len(Y)),Y]) for k,v in Ps.items()}; print('==',name,len(Y))
    g=np.array(cl) if cl is not None else np.arange(len(Y)); u=np.unique(g); B=rng.integers(0,len(u),(4000,len(u)))
    for k,l in L.items():
        e=L[base]-l; s=np.array([e[g==q].sum() for q in u]); c=np.array([(g==q).sum() for q in u])
        print(f'  {k}: {l.mean():.4f} 差 {e.mean():+.4f} {np.percentile(s[B].sum(1)/c[B].sum(1),[2.5,97.5]).round(4)} 的中 {(np.array(Ps[k]).argmax(1)==Y).mean():.3f}')
ROWS=P.extended_rows() if len(sys.argv)>2 else m.load_matches()
def job(day):
    now=dt.datetime.combine(day,dt.time(),dt.timezone.utc); tr=[r for r in ROWS if r[1]<now]
    mod=m.fit(tr,now); out=[]
    for r in ROWS:
        if r[1].date()==day and r[2]=='UCL':
            p=m.predict(mod,r[3],r[4],'UCL')
            if p: out.append((day,r[3],r[4],r[5],r[6],p[0],p[1]))
    return out
if __name__=='__main__':
    start=dt.date(2026,1,1); days=sorted({r[1].date() for r in ROWS if r[2]=='UCL' and r[1].date()>=start})
    with ProcessPoolExecutor(4) as ex: pr=[z for o in ex.map(job,days) for z in o]
    # 照合: 日付±1日・スコア・名前の一部
    idx=collections.defaultdict(list)
    for r in R:
        if r['league']=='uefa.champions' and r['s90'] and r['odds']: idx[r['t'].date()].append(r)
    import difflib
    J=[];amb=0
    for d,h,w,gh,ga,p,lam in pr:
        c=[(difflib.SequenceMatcher(None,nm(h),nm(r['home'])).ratio()+difflib.SequenceMatcher(None,nm(w),nm(r['away'])).ratio(),r) for dd in(-1,0,1) for r in idx[d+dt.timedelta(dd)] if r['s90']==(gh,ga)]
        c.sort(key=lambda z:-z[0])
        if c and c[0][0]>.95: J.append((c[0][1],p,lam))
        else: amb+=1
    J=list({j[0]['id']:j for j in J}.values()); print('CL 予想',len(pr),'照合',len(J),'照合できず',amb)
    for name,f in (('CL 2026年1月〜',lambda r:True),('今季(9-12月)',lambda r:r['t']>=dt.datetime(2026,8,1,tzinfo=dt.timezone.utc)),('昨季(1-5月)',lambda r:r['t']<dt.datetime(2026,8,1,tzinfo=dt.timezone.utc))):
        K=[j for j in J if f(j[0])]
        if len(K)<10: continue
        M=np.array([j[1] for j in K]);O=np.array([j[0]['odds'] for j in K]); Y=[y(j[0]) for j in K]
        rep(name,{'計算だけ':M,'オッズだけ':O,'オッズ5計算5':.5*M+.5*O,'オッズ7計算3':.3*M+.7*O},Y,'計算だけ',[str(j[0]['t'].date()) for j in K])
        lh=np.array([j[2][0] for j in K]);la=np.array([j[2][1] for j in K]);g=np.array([j[0]['s90'] for j in K]); fav=np.maximum(lh,la); 
        print('  得点 計算',lh.mean().round(2),la.mean().round(2),'実際',g.mean(0).round(2),' 本命の確率平均 計算',M.max(1).mean().round(3),'オッズ',O.max(1).mean().round(3))
    F=[r for r in R if r['league']=='eng.fa' and r['s90'] and r['odds']]; Y=[y(r) for r in F]; O=np.array([r['odds'] for r in F]); b=np.bincount(Y)/len(Y)
    rep('FA杯3回戦〜',{'割合だけ(同じ試合から)':np.tile(b,(len(Y),1)),'オッズだけ':O},Y,'割合だけ(同じ試合から)',[str(r['t'].date()) for r in F])
    F=[r for r in R if r['league']!='eng.fa' and r['s90'] and r['odds']]; Y=[y(r) for r in F]; O=np.array([r['odds'] for r in F]); b=np.bincount(Y)/len(Y)
    rep('CL 2021〜',{'割合だけ':np.tile(b,(len(Y),1)),'オッズだけ':O},Y,'割合だけ',[str(r['t'].date()) for r in F])
