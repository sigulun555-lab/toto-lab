#!/usr/bin/env python3
"""AI・投票が「引き分け」を本命にした試合と、その当たりを数える。使い方: ai_picks.py <mainの predictions/ と results/ を取り出したフォルダ>
回ごと・AIごとに締切前の最後の版だけを使う。照合は回・試合番号・チーム名。1684回は結果が全部そろっていないので入れない。"""
import collections, datetime as dt, glob, json, os, re, sys
sys.path.insert(0, 'scripts'); import auto_collect as a, domestic_model as d
T = {m[k] for m in d.load() for k in ('home', 'away')}; nm = lambda s: d.club(s, T) or a.key(s)
R, V = {}, {}
def early(x):  # 締切前に保存したと確かめられる予想だけ
    try: return dt.datetime.fromisoformat(x['predictionConfirmedAt'].replace('Z', '+00:00')) < dt.datetime.fromisoformat(x['deadlineAt'].replace('Z', '+00:00'))
    except (KeyError, AttributeError, TypeError, ValueError): late.append(x.get('round')); return False
late = []
for l in open('data/history/official_votes_results.jsonl', encoding='utf-8'):
    r = json.loads(l); ts = [t for t in r['results'] if t and 'home' in t[0]]; t13 = [t for t in ts if len(t) == 13]; m5 = [t for t in ts if len(t) == 5]
    L = t13[0] if t13 else sum(m5, []) if len(m5) == 2 else None
    if L and r['round'] >= 1665:
        R[r['round']] = L; v = r['votes']; c = v.get('toto') if t13 else None
        V[r['round']] = c['counts'] if c else sum((v[k]['counts'] for k in ('mini toto A組', 'mini toto B組') if v.get(k)), [])
P = {}  # (AI, 回) -> (版の順, {番号: (名前か None, [1,0,2])})
def put(ai, rnd, order, rows):
    if rows and ((ai, rnd) not in P or P[ai, rnd][0] < order): P[ai, rnd] = (order, rows)
for f in glob.glob(sys.argv[1] + '/predictions/*.jsonl'):
    if 'goal' in f: continue
    rows = [json.loads(x) for x in open(f, encoding='utf-8') if x.strip()]; g = collections.defaultdict(dict)
    for x in rows:
        p = x.get('probabilities') or {}
        if set(p) >= {'0', '1', '2'} and early(x): g[x['predictionConfirmedAt'][:16]][x['matchNumber']] = ((x['homeTeam'], x['awayTeam']), [p['1'], p['0'], p['2']])
    m = {}
    for t in sorted(g): m.update(g[t])
    ai = 'GPT' if 'ChatGPT' in f else 'Muse' if 'Muse' in f else 'Claude'; blend = ' 投票込み' if 'blend' in f else ''
    if m: put(ai + (blend or ' 計算だけ'), int(re.search(r'round_(\d+)', f)[1]), max(g), m)
tri = lambda o: [o[k] for k in ('home', 'draw', 'away')]
J = lambda f: json.load(open(f, encoding='utf-8'))
for r in (1677, 1679):
    x = J(f'data/domestic/round_{r}/round_{r}_Claude_v2.json')['matches']
    put('Claude 投票込み', r, 'z', {m['no']: ((m['home'], m['away']), tri(m['submitted'].get('outcome') or m['submitted'])) for m in x})
x = J('data/domestic/round_1679/round_1679_Muse_v2.json')['matches']; put('Muse', 1679, 'z', {m['no']: ((m['home'], m['away']), tri(m['probs'])) for m in x})
for f, ai in (('Muse_v2', 'Muse'), ('Opus_advisor_v2', 'Opus総合')):
    x = J(f'data/domestic/round_1681/round_1681_{f}.json')
    L = [m['probs_1_0_2'] for k in ('mini_A', 'mini_B') for m in x[k]] if 'mini_A' in x else x['mini_A_probs_1_0_2'] + x['mini_B_probs_1_0_2']
    put(ai, 1681, 'z', {i + 1: (None, p) for i, p in enumerate(L)})
x = J('data/domestic/round_1681/round_1681_Claude_v2.json')['matches']
if len(x) == 10: put('Claude 投票込み', 1681, 'z', {i + 1: (None, tri(m['market_included']['outcome'])) for i, m in enumerate(x)})
o = 'data/overseas/predictions/round_'
put('Claude 投票込み', 1678, 'z', {m['matchNumber']: (None, tri(m['blend_30model_70market'])) for m in J(o + '1678_Claude_v2.json')['matches']})
put('Muse', 1678, 'z', {m['matchNumber']: (None, tri(m['probabilities_pct'])) for m in J(o + '1678_Muse_v1.json')['matches']})
put('GPT 投票込み', 1678, 'z', {m['matchNumber']: (None, tri(m['probabilitiesPct'])) for m in J(o + '1678_GPT_v2.json')['matches']})
put('Claude 投票込み', 1682, 'z', {i + 1: (None, p) for i, p in enumerate(J(o + '1682_Claude_v2.json')['toto13_probs_1_0_2'])})
for r, c in V.items(): put('公式投票', r, 'z', {i + 1: (None, v) for i, v in enumerate(c)})
S = collections.defaultdict(lambda: [0, 0, 0, 0, 0]); hits = []; skip = collections.Counter()
for (ai, r), (_, rows) in sorted(P.items()):
    if r not in R: skip[r] += 1; continue
    by = {(nm(m['home']), nm(m['away'])): m for m in R[r]}
    for n, (names, p) in rows.items():
        m = by.get((nm(names[0]), nm(names[1]))) if names else (R[r][n - 1] if n <= len(R[r]) else None)
        if not m or None in m['goals']: skip['照合できず'] += 1; continue
        dr = m['goals'][0] == m['goals'][1]; s = S[ai]; s[0] += 1; s[1] += dr; pick = p[1] == max(p); s[2] += pick; s[3] += pick and dr; s[4] += p[1] / sum(p)
        if pick: hits.append((ai, r, m['home'], m['away'], m['goals'], round(p[1] / sum(p), 3), '○' if dr else '×'))
print('AI | 試合 | 実際の引き分け | 引き分け本命 | 当たり | 平均の引き分け確率')
for k, s in S.items(): print(k, *s[:4], round(s[4] / s[0], 3), sep=' | ')
print('回', {k: sorted(r for (z, r) in P if z == k and r in R) for k in S}); print('除外', dict(skip), '時刻を確かめられない', dict(collections.Counter(late)))
for h in hits: print(*h)
