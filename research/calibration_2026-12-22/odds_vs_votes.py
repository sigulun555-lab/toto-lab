#!/usr/bin/env python3
"""Official toto vote share vs bookmaker odds on the same matches. Research only.
Usage (repo root): odds_vs_votes.py <dir with new_JPN.csv and eu/2627_E0.csv, eu/2627_D1.csv from football-data.co.uk>
J1 odds are CLOSING odds (after the toto deadline for most matches), so they have an information advantage."""
import sys,csv,json,io,contextlib,runpy,datetime as dt,numpy as np
O=sys.argv[1]
with contextlib.redirect_stdout(io.StringIO()):
    c=runpy.run_path('research/calibration_2026-12-22/compare.py');v=runpy.run_path('research/calibration_2026-12-22/vote_bias.py')
N={'Gamba Osaka':'G大阪','Machida':'町田','Kawasaki Frontale':'川崎F','Kashiwa Reysol':'柏','Chiba':'千葉','Cerezo Osaka':'C大阪','Kyoto':'京都','Okayama':'岡山','FC Tokyo':'FC東京','Nagoya Grampus':'名古屋','Hiroshima':'広島','Sanfrecce Hiroshima':'広島','Kashima Antlers':'鹿島','Verdy':'東京V','Tokyo Verdy':'東京V','Vissel Kobe':'神戸','Yokohama F. Marinos':'横浜FM','Avispa Fukuoka':'福岡','Shimizu S-Pulse':'清水','V-Varen Nagasaki':'長崎','Nagasaki':'長崎','Urawa Reds':'浦和','Mito':'水戸','Mito Hollyhock':'水戸','Kashima':'鹿島','Nagoya':'名古屋','Fukuoka':'福岡','Shimizu':'清水','Urawa':'浦和','JEF United Chiba':'千葉','Kashiwa':'柏','Cerezo':'C大阪'}
inv=lambda r,k:np.array([1/float(r[k%x]) for x in 'HDA'])
J={};unk=set()
for r in csv.DictReader(open(O+'/new_JPN.csv',encoding='utf-8-sig')):
    if r['Season']!='2026/2027' or not r['AvgCH']: continue
    for t in(r['Home'],r['Away']):
        if t not in N: unk.add(t)
    if r['Home'] in N and r['Away'] in N: p=inv(r,'AvgC%s');J[(N[r['Home']],N[r['Away']],int(r['HG']),int(r['AG']))]=p/p.sum()
print('unmapped',unk)
rows=[]
for k in c['KM']:
    s=c['S'][k];q=J.get((s['home'],s['away'],*s['goals']))
    if q is not None: rows.append((k[0],c['MK'][k],q,c['P'][k],c['E'][k],c['y'][k]))
E=[('D1',a,b) for a,b in[('Leverkusen','Ein Frankfurt'),('Mainz','FC Koln'),('Freiburg','Stuttgart'),('Union Berlin','Hoffenheim'),('Schalke 04',"M'gladbach"),('Augsburg','Paderborn'),('Elversberg','Hamburg'),('RB Leipzig','Dortmund')]]+[('E0',a,b) for a,b in[('Brighton','Ipswich'),('Man City','Hull'),('Liverpool','Tottenham'),('Leeds','Fulham'),('Bournemouth','Coventry')]]
F={(l,r['HomeTeam'],r['AwayTeam']):r for l in('D1','E0') for r in csv.DictReader(open(f'{O}/eu/2627_{l}.csv',encoding='utf-8-sig',errors='replace'))}
V=[d for d in v['D'] if d[0]==1682];eu=[]
for k,d in zip(E,V):
    r=F.get(k)
    if not r: print('missing',k);continue
    p=inv(r,'Avg%s');assert {'H':0,'D':1,'A':2}[r['FTR']]==d[2],k;eu.append((1682,d[1],p/p.sum(),None,None,d[2]))
rng=np.random.default_rng(11)
def rep(n,R):
    g=[r[0] for r in R];y=np.array([r[5] for r in R]);A=np.array([r[1] for r in R]);B=np.array([r[2] for r in R]);i=np.arange(len(y));L=lambda Q:-np.log(Q[i,y])
    u=sorted(set(g));ix=[np.array([j for j,x in enumerate(g) if x==k]) for k in u]
    def ci(d):
        z=[d[np.concatenate([ix[j] for j in rng.integers(0,len(u),len(u))])].mean() for _ in range(5000)] if len(u)>2 else [d[rng.integers(0,len(d),len(d))].mean() for _ in range(5000)]
        return np.percentile(z,[2.5,97.5]).round(4).tolist()
    print(f'\n{n}: n={len(y)} rounds={u}\n vote LL {L(A).mean():.4f} acc {(A.argmax(1)==y).mean():.3f} | odds LL {L(B).mean():.4f} acc {(B.argmax(1)==y).mean():.3f} | vote-odds {(L(A)-L(B)).mean():.4f} {ci(L(A)-L(B))}')
    for w in(.3,.5,.7): Q=w*A+(1-w)*B;print('  vote',w,'+odds',1-w,round(L(Q).mean(),4))
    f=A.argmax(1);print('  favourite by vote: vote',A[i,f].mean().round(3),'odds',B[i,f].mean().round(3),'hit',(f==y).mean().round(3));s=A.max(1)>=.6;print('  strong fav(vote>=60%) n',s.sum(),'vote',A[i,f][s].mean().round(3),'odds',B[i,f][s].mean().round(3),'hit',(f==y)[s].mean().round(3))
    e=A[i,f]-B[i,f];print('  vote-odds on favourite',e.mean().round(3),ci(e),'positive in',int((e>0).sum()),'of',len(e));fo=B.argmax(1);e=A[i,fo]-B[i,fo];print('  vote-odds on favourite BY ODDS (selection check)',e.mean().round(3),ci(e),'positive in',int((e>0).sum()),'of',len(e))
    if R[0][3] is not None:
        P=np.array([r[3] for r in R]);X=np.array([r[4] for r in R]);print('  current blend engine.3+vote.7',L(.3*X+.7*A).mean().round(4),'| simple.3+vote.7',L(.3*P+.7*A).mean().round(4),'| simple.3+odds.7',L(.3*P+.7*B).mean().round(4),'| engine.3+odds.7',L(.3*X+.7*B).mean().round(4));d=L(.3*X+.7*A)-L(B);print('  current blend - odds only',d.mean().round(4),ci(d))
rep('J1 (closing odds)',rows);rep('Overseas round 1682 (pre-match average odds)',eu)
if eu and rows: rep('All',[r[:3]+(None,None,r[5]) for r in rows+eu])
