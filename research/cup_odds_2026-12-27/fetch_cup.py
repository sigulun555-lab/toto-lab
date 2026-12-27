"""ESPN公開データから CL・FA杯(3回戦以降) の過去の試合・90分スコア・締切前オッズを集める。
試合中/終了後の値である provider 2000 (Bet 365) と Live Odds は除く。保存先は一時フォルダ（再配布しない）。"""
import json,sys,time,datetime as dt,urllib.request,os,statistics as st
from concurrent.futures import ThreadPoolExecutor
D=sys.argv[1]
B='https://site.api.espn.com/apis/site/v2/sports/soccer/'
def get(u):
    for i in range(4):
        try: return json.load(urllib.request.urlopen(u,timeout=40))
        except Exception as e:
            err=e; time.sleep(2**i)
    return {'_err':repr(err)}
def dec(x):
    x=100. if str(x).upper() in('EVEN','EV') else float(x)
    return 1+(x/100 if x>0 else 100/-x)
def one(a):
    l,e=a; d=get(f'{B}{l}/summary?event={e["id"]}'); c=e['competitions'][0]
    t={x['homeAway']:x for x in c['competitors']}
    books={}
    for o in (d.get('odds') or [])+(d.get('pickcenter') or []):
        p=o.get('provider') or {}; n=p.get('name','')
        if str(p.get('id'))=='2000' or 'live' in n.lower(): continue
        try: v=[dec(o['homeTeamOdds']['moneyLine']),dec(o['drawOdds']['moneyLine']),dec(o['awayTeamOdds']['moneyLine'])]
        except Exception: continue
        s=sum(1/x for x in v)
        if 1<s<1.25: books[n]=[1/x/s for x in v]
    ls={}
    H=(d.get('header',{}).get('competitions') or [{}])[0]
    for x in H.get('competitors',[]): ls[x['homeAway']]=[z.get('displayValue') for z in x.get('linescores') or []]
    return dict(id=e['id'],league=l,ko=e['date'],home=t['home']['team']['displayName'],away=t['away']['team']['displayName'],
      score=[t['home'].get('score'),t['away'].get('score')],status=e['status']['type'].get('name'),detail=e['status']['type'].get('detail'),ls=ls,books=books,err=d.get('_err'))
J=[]
for l,months in (('uefa.champions',[9,10,11,12,1,2,3,4,5,6]),('eng.fa',[1,2,3,4,5])):
    for y in range(2021,2027):
        for m in months:
            Y=y if m>=7 else y+1
            if (Y,m)>(2026,12): continue
            r=get(f'{B}{l}/scoreboard?dates={Y}{m:02}&limit=500')
            J+=[(l,e) for e in r.get('events',[]) if e['status']['type'].get('completed')]
J=list({e['id']:(l,e) for l,e in J}.values()); print(len(J),flush=True)
with ThreadPoolExecutor(4) as ex: R=list(ex.map(one,J))
json.dump(R,open(D+'/cup.json','w'))
import collections
print(collections.Counter((r['league'],r['ko'][:4],bool(r['books'])) for r in R)); print('err',sum(bool(r['err']) for r in R)); print(collections.Counter(r['status'] for r in R)); print(R[0])
