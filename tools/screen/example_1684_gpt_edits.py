import json
T='/tmp/claude-0/s/896896059890/scratchpad/v2';W='/tmp/claude-0/s/896896059890/scratchpad/w'
d=json.load(open(T+'/gpt21.json'));nz=lambda v:[round(x/sum(v),4) for x in v];j=json.dumps
print('Brentford名',{m[k] for m in json.load(open('data/overseas/results/pl_2026.json'))['matches'] for k in('home','away') if 'Brentford' in m[k]})
s=open(W+'/engine_new54.html').read();E=json.JSONDecoder().raw_decode(s[s.index("'1684': ")+8:])[0];ed=[]
for x,m in zip(E['matches'],d['matches']):
    p=[m['model'][k] for k in('home','draw','away')];v=m['officialVoteSharePct'];b=m['blendedProbabilityPct']
    assert x['no']==m['matchNumber'] and max(abs(.7*a+.3*c-e) for a,c,e in zip(p,v,b))<.03 and abs(sum(p)-100)<.05
    print(x['home'],m['home'],m['away'],nz(p),'GPT試合数',m['sourceStats']['homeTeamMatches'],m['sourceStats']['awayTeamMatches'])
    pre='"adv": %s, "gpt": '%j(x['adv']);ed.append((pre+j(x['gpt']),pre+j(nz(p))))
ed+=[('"museLabel": "Muse v2（Claudeと同じ計算モデル・参考）", "gptLabel": "GPT（独立した計算・投票率なし）"','"museLabel": "Muse v2（Claudeと同じ計算モデル・参考）", "gptLabel": "GPT v2.1（独立した計算・投票率なし）"'),
('GPTは17:32のv2（PR #172）のうち、投票率を混ぜる前の独立した計算を使います。Muse v2は','GPTはv2.1（PR #175）のうち、投票率を混ぜる前の独立した計算を使います（ブレントフォードだけはGPT側に成績が入っておらず、リーグ平均で計算されています）。Muse v2は')]
for x,y in ed: assert s.count(x)==1,(s.count(x),x);s=s.replace(x,y)
open(W+'/engine_new55.html','w').write(s);json.dump([{'old_text':x,'new_text':y} for x,y in ed],open(T+'/edits4.json','w'))
