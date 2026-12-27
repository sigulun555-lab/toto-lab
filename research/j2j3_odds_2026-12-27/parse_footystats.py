import json,re,sys,collections
f=sys.argv[1]  # web_fetch（full_content）で保存されたJSON
d=json.load(open(f)); out=[]
for r in d['results']:
    t=r.get('full_content') or '\n'.join(r.get('excerpts') or []); t=t.replace('\\','')
    lg='j2' if 'j2-league' in r['url'] else 'j3'; day=None; i=t.find('Past Odds'); L=[x.strip() for x in t[i:].split('\n') if x.strip()]
    for k,x in enumerate(L):
        if re.fullmatch(r'[A-Z][a-z]+ \d+, 20\d\d',x): day=x
        m=re.match(r'\[(.+?) (\d\.\d\d) vs (\d\.\d\d) (.+?)\]\(',x)
        if m:
            o=[]
            for z in L[k+1:k+4]:
                try:o.append(float(z))
                except ValueError:o.append(None)
            out.append((lg,day,m[1],m[4],o))
    print(lg,len(t),len(L))
print(len(out),collections.Counter(x[0] for x in out),out[0],out[-1],'bad',sum(None in x[4] or len(x[4])<3 for x in out))
print(sorted({x[k] for x in out for k in (2,3)}))
json.dump(out,open(sys.argv[2],'w'))
