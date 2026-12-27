import sys; S=sys.argv[1]; sys.argv=['x',S+'/cup']
exec(open('research/cup_odds_2026-12-27/cl_test.py').read().split("if __name__=='__main__':")[0])
import difflib
DK=json.load(open(S+'/cup/dk.json')); T=json.load(open('data/overseas/teams_overseas.json'))['clubs']; J={}
for c in T:
    for n in [c['canonical_jp_as_shown_on_toto']]+c['aliases_jp']: J[a.key(n)]=c['canonical_en']
if __name__=='__main__':
    rows=[];seen=set();un=collections.Counter()
    for l in open('data/history/official_votes_results.jsonl'):
        d=json.loads(l)
        if d['round'] not in (1605,1611,1615,1662,1678): continue
        tt=[t for t in d['results'] if t and 'home' in t[0]]; m5=[t for t in tt if len(t)==5]
        ps=[('toto',t) for t in tt if len(t)==13]+(list(zip(('mini toto A組','mini toto B組'),m5)) if len(m5)==2 else [])
        if len(m5)==1: ps+=[(n,m5[0]) for n in d['votes'] if 'mini' in n]
        for n,t in ps:
            v=d['votes'].get(n)
            if not v or len(v['counts'])!=len(t): continue
            q=re.match(r'(\d+)年(\d+)月(\d+)日',v['at']); day=dt.date(*map(int,q.groups()))
            for x,c in zip(t,v['counts']):
                k=(d['round'],x['home'],x['away'])
                if k in seen or not isinstance(x['goals'],list): continue
                h,w=J.get(a.key(x['home'])),J.get(a.key(x['away']))
                C=[r for r in R if r['league']=='uefa.champions' and r['s90']==tuple(x['goals']) and 0<=(r['t'].date()-day).days<=3]
                f=lambda j,e: difflib.SequenceMatcher(None,nm(j),nm(e)).ratio() if j else .5
                C=sorted(((f(h,r['home'])+f(w,r['away']),r) for r in C),key=lambda z:-z[0])
                if C and (len(C)==1 or C[0][0]>=1.1) and (h or w) and C[0][0]>.95: seen.add(k); rows.append((d['round'],C[0][1],np.array(c)/sum(c)))
                else: un[k]+=1
    print('票つきCL',len(rows),collections.Counter(r[0] for r in rows),'未照合',list(un))
    days=sorted({r[1]['t'].date() for r in rows}); ex=ProcessPoolExecutor(4); pr={}
    def add(o):
        for z in o: pr.setdefault(z[0],[]).append(z)
    for o in ex.map(job,days): add(o)
    K=[]
    for q,r,v in rows:
        c=sorted(((difflib.SequenceMatcher(None,nm(z[1]),nm(r['home'])).ratio()+difflib.SequenceMatcher(None,nm(z[2]),nm(r['away'])).ratio(),z) for z in pr.get(r['t'].date(),[]) if (z[3],z[4])==r['s90']),key=lambda z:-z[0])
        if c and c[0][0]>.95: K.append((q,r,v,np.array(c[0][1][5])))
    print('計算も照合',len(K))
    V=np.array([k[2] for k in K]);M=np.array([k[3] for k in K]);O=np.array([k[1]['odds'] for k in K]);Y=[y(k[1]) for k in K];X=np.array([a.vote_fix(v) for v in V])
    rep('票つきCL',{'今の方式 計算3票7':.3*M+.7*V,'票だけ':V,'計算だけ':M,'オッズ5票5':.5*O+.5*V,'オッズだけ':O,'オッズ7計算3':.7*O+.3*M,'補正票7計算3':.7*X+.3*M},Y,'今の方式 計算3票7',[str(k[1]['t'].date()) for k in K])
    for lg in('uefa.champions','eng.fa'):
        F=[r for r in R if r['league']==lg and (DK.get(r['id']) or {}).keys()>={'open','close'}]
        if F: rep(lg+' DraftKings 発売時と締切',{'締切':np.array([DK[r['id']]['close'] for r in F]),'発売時':np.array([DK[r['id']]['open'] for r in F]),'各社平均(締切)':np.array([r['odds'] for r in F])},[y(r) for r in F],'締切',[str(r['t'].date()) for r in F])
