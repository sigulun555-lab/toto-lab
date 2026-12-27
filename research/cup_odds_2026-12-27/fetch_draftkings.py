import json,sys,urllib.request,time
from concurrent.futures import ThreadPoolExecutor
S=sys.argv[1]; R=[r for r in json.load(open(S+'/cup/cup.json')) if r['ko']>='2025-08']
def dec(x):
    x=100. if str(x).upper() in('EVEN','EV') else float(x); return 1+(x/100 if x>0 else 100/-x)
def one(r):
    for i in range(4):
        try: d=json.load(urllib.request.urlopen(f"https://site.api.espn.com/apis/site/v2/sports/soccer/{r['league']}/summary?event={r['id']}",timeout=40)); break
        except Exception: time.sleep(2**i)
    else: return r['id'],None
    for o in (d.get('odds') or [])+(d.get('pickcenter') or []):
        if (o.get('provider') or {}).get('name')=='DraftKings' and 'moneyline' in o:
            z={}
            for k in('open','close'):
                try:
                    v=[dec(o['moneyline'][s][k]['odds']) for s in('home','draw','away')]; s=sum(1/x for x in v)
                    if 1<s<1.25: z[k]=[1/x/s for x in v]
                except Exception: pass
            return r['id'],z
    return r['id'],None
with ThreadPoolExecutor(6) as ex: D=dict(ex.map(one,R))
json.dump(D,open(S+'/cup/dk.json','w')); print(len(D),sum(bool(v and 'open' in v) for v in D.values()),sum(bool(v and 'close' in v) for v in D.values()))
