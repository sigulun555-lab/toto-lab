#!/usr/bin/env python3
"""Shadow-only probability flattening for toto13 v1 (research, not production).
Usage: shadow_flatten.py <in.jsonl|json with probabilities {"0","1","2"}> <out.json> [--t 0.8] [--draw 1.0]
p' ∝ (p0*draw)^t, p1^t, p2^t.  Output is a SHADOW record: never used for buying decisions."""
import json,sys,argparse
ap=argparse.ArgumentParser();ap.add_argument('inp');ap.add_argument('out');ap.add_argument('--t',type=float,default=0.8);ap.add_argument('--draw',type=float,default=1.0)
a=ap.parse_args()
rows=[json.loads(l) for l in open(a.inp) if l.strip()]
out=[]
for x in rows:
    p=x['probabilities'];q={'0':p['0']*a.draw,'1':p['1'],'2':p['2']}
    q={k:v**a.t for k,v in q.items()};s=sum(q.values());q={k:round(v/s,4) for k,v in q.items()}
    out.append({'round':x['round'],'matchNumber':x['matchNumber'],'source':'shadow_flatten','t':a.t,'drawScale':a.draw,'original':p,'shadow':q,'note':'shadow only; not for buying decisions; append-only'})
json.dump(out,open(a.out,'w'),ensure_ascii=False,indent=1)
print(len(out),'matches ->',a.out)
