#!/usr/bin/env python3
"""公式の最終投票率（過去回）の較正と補正。古い回で係数を決め、新しい回だけで評価する。Usage: past_votes.py [jsonl]"""
import json, sys, numpy as np
from scipy.optimize import minimize
sys.path[:0] = ['scripts', 'research/calibration_2026-12-22']; import auto_collect as a, engine_draw_fix as ef
F = sys.argv[1] if len(sys.argv) > 1 else 'data/history/official_votes_results.jsonl'; PR = ['toto', 'mini toto A組', 'mini toto B組']
R = [json.loads(l) for l in open(F, encoding='utf-8')]; rows = []; skipped = 0
def tables(d):
    one = [t for t in d['results'] if 'home' in t[0]]; g = [t for t in d['results'] if 'team' in t[0]]; return one, g
for d in R:
    one, goal = tables(d); have = [p for p in PR if p in d['votes']]; n = {p: len(d['votes'][p]['counts']) for p in have}
    # 結果の表と投票の表は、商品の並び順と試合数の両方が一致するときだけ使う（中止などで崩れた表は捨てる）
    if len(one) != len(have) or any(len(t) != n[p] for t, p in zip(one, have)): skipped += 1; continue
    g3 = {}
    gv = next((d['votes'][p]['counts'] for p in ('totoGOAL3', 'totoGOAL2') if p in d['votes']), None)
    if gv and len(goal) == 1 and len(goal[0]) == len(gv):
        t = goal[0]
        for i in range(0, len(t), 2):
            h, w = (np.array(gv[j], float) / sum(gv[j]) for j in (i, i + 1)); X = np.outer(h, w); X33 = X[3, 3]
            g3[a.key(t[i]['team']), a.key(t[i + 1]['team'])] = np.array([np.tril(X, -1).sum() + .25 * X33, np.trace(X) - .5 * X33, np.triu(X, 1).sum() + .25 * X33])
    seen = set()
    for t, p in zip(one, have):
        for m, c in zip(t, d['votes'][p]['counts']):
            k = (a.key(m['home']), a.key(m['away'])); s = sum(c)
            if s < 1000: continue
            x, y = m['goals']; rows.append(dict(r=d['round'], p=p, k=k, v=np.array(c, float) / s, y=0 if x > y else 1 if x == y else 2, g=g3.get(k), dup=k in seen)); seen.add(k)
print('回', len(R), '使えない回', skipped, '行', len(rows))
rng = np.random.default_rng(1); T13 = [x for x in rows if x['p'] == 'toto']; U = [x for x in rows if not x['dup']]
A = lambda z, f: np.array([x[f] for x in z])
for nm, z in (('toto13', T13), ('mini', [x for x in rows if x['p'] != 'toto'])):
    V, y = A(z, 'v'), A(z, 'y'); f = V.max(1); h = V.argmax(1) == y
    print(f'\n[{nm}] n={len(z)} 投票', V.mean(0).round(3), '実際', (np.bincount(y, minlength=3) / len(y)).round(3), '本命: 投票', f.mean().round(3), '的中', h.mean().round(3)); print('  本命の投票率帯', [(p, int(((f >= p) & (f < q)).sum()), f[(f >= p) & (f < q)].mean().round(3), h[(f >= p) & (f < q)].mean().round(3)) for p, q in ((0, .45), (.45, .55), (.55, .65), (.65, .75), (.75, 1.01)) if ((f >= p) & (f < q)).any()])
def tr(V, q): Z = np.log(np.clip(V, 1e-4, 1)) * q[0] + np.array([0, q[1], q[2]]); Z = np.exp(Z - Z.max(1, keepdims=True)); return Z / Z.sum(1, keepdims=True)
def fit(z): V, y = A(z, 'v'), A(z, 'y'); return minimize(lambda q: -np.log(tr(V, q)[np.arange(len(y)), y]).mean(), [1, 0, 0]).x
rs = sorted({x['r'] for x in U}); cut = rs[int(len(rs) * .6)]; q = fit([x for x in U if x['r'] < cut]); print('\n学習', rs[0], '-', cut - 1, '係数(べき, 引分, アウェイ)', q.round(3))
for nm, z in (('評価 toto13', [x for x in T13 if x['r'] >= cut]), ('評価 全商品(重複なし)', [x for x in U if x['r'] >= cut])):
    V, y = A(z, 'v'), A(z, 'y'); g = A(z, 'r'); P = V ** .9; D = {'votes': V, 'べき0.9': P / P.sum(1, keepdims=True), '学習した補正': tr(V, q)}; ef.report(nm, g, y, D, 'votes', rng)
z = [x for x in U if x['g'] is not None]
if z: V, G, y = A(z, 'v'), np.array([x['g'] for x in z]), A(z, 'y'); ef.report('GOAL票から計算した勝敗（同じ試合）', A(z, 'r'), y, {'votes': V, 'GOAL票': G, '平均': (V + G) / 2, '補正(参考)': tr(V, q)}, 'votes', rng)
