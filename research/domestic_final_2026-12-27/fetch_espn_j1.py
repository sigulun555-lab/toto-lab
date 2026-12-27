"""J1の発売時・締切のオッズ（ESPN公開データ）を集める。試合中・終了後の値（ID 2000、Live）は除く。Usage: fetch_espn_j1.py <保存先.json>（生データは再配布しない）"""
import json,sys,urllib.request,time,datetime as dt,collections
from concurrent.futures import ThreadPoolExecutor
import numpy as np
S=sys.argv[1]; B='https://site.api.espn.com/apis/site/v2/sports/soccer/jpn.1/'
def get(u):
    for i in range(4):
        try: return json.load(urllib.request.urlopen(u,timeout=40))
        except Exception: time.sleep(2**i)
    return {}
def dec(x):
    x=100. if str(x).upper() in('EVEN','EV') else float(x); return 1+(x/100 if x>0 else 100/-x)
def norm(v):
    s=sum(1/x for x in v); return [1/x/s for x in v] if 1<s<1.25 else None
J=[]
ms=[f'{y}{m:02}' for y in(2024,2025,2026) for m in range(2,13)]
with ThreadPoolExecutor(5) as ex:
    for r in ex.map(lambda q:get(f'{B}scoreboard?dates={q}&limit=300'),ms): J+=[e for e in r.get('events',[]) if e['status']['type'].get('completed')]
def one(e):
    d=get(f"{B}summary?event={e['id']}"); t={x['homeAway']:x for x in e['competitions'][0]['competitors']}; o1={}
    for o in (d.get('odds') or [])+(d.get('pickcenter') or []):
        p=o.get('provider') or {}
        if str(p.get('id'))=='2000' or 'live' in p.get('name','').lower(): continue
        for k in('open','close'):
            try: v=[dec(o['moneyline'][s][k]['odds']) for s in('home','draw','away')]
            except Exception:
                try:
                    kk='open' if k=='open' else 'current'
                    v=[dec(o['homeTeamOdds'][kk]['moneyLine']['american']),dec(o['drawOdds'][kk]['moneyLine']['american'] if kk in o['drawOdds'] else o['drawOdds']['moneyLine'] if kk=='current' else o[kk]['draw']['american']),dec(o['awayTeamOdds'][kk]['moneyLine']['american'])]
                except Exception: continue
            z=norm(v)
            if z: o1.setdefault(k,{})[p['name']]=z
    return dict(ko=e['date'],home=t['home']['team']['displayName'],away=t['away']['team']['displayName'],g=[int(t[s]['score']) for s in('home','away')],o=o1)
with ThreadPoolExecutor(6) as ex: R=list(ex.map(one,J))
json.dump(R,open(sys.argv[1],'w')); print('J1',len(R),collections.Counter((r['ko'][:4],bool(r['o'].get('open')),bool(r['o'].get('close'))) for r in R))
Z=[r for r in R if set(r['o'].get('open',{}))&set(r['o'].get('close',{}))]
def av(r,k): 
    c=set(r['o']['open'])&set(r['o']['close']); p=np.mean([r['o'][k][n] for n in c],0); return p/p.sum()
y=np.array([0 if r['g'][0]>r['g'][1] else 1 if r['g'][0]==r['g'][1] else 2 for r in Z]); i=np.arange(len(y)); a,b=(np.array([av(r,k) for r in Z]) for k in('open','close')); la,lb=-np.log(a[i,y]),-np.log(b[i,y]); d=la-lb
q=np.random.default_rng(1).integers(0,len(d),(4000,len(d))); print('発売時',la.mean().round(4),'締切',lb.mean().round(4),'締切のほうが良い差',d.mean().round(4),np.percentile(d[q].mean(1),[2.5,97.5]).round(4),'n',len(d),'割合だけ',(-np.log((np.bincount(y,minlength=3)/len(y))[y])).mean().round(4))
