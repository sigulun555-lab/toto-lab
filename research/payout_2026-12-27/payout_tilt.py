#!/usr/bin/env python3
"""配当を考えた買い方。公式の最終投票数から当選口数と配当を計算し、買い目の配り方ごとの回収率を出す。係数は第1528回までで決めた固定値。
買い目を「各試合で割合πに従ってばらまく」とき、結果yの回の回収率 = Ππ(y) × 等級の払戻総額 ÷ (他の人の当選口数+1) ÷ 100円。
1等だけの回収率。繰越金と1口5億円の上限は入れない。同じ買い方の人が増える影響も入れない。"""
import json, math, sys
import numpy as np
CUT = 1529; rng = np.random.default_rng(3)
def fix(q): z = q ** .559 * np.exp([0, -.135, -.108]); return z / z.sum(-1, keepdims=True)
def nz(z): return z / z.sum(-1, keepdims=True)
oc = lambda g: 0 if g[0] > g[1] else 1 if g[0] == g[1] else 2
D = {13: [], 5: []}
for l in open('data/history/official_votes_results.jsonl', encoding='utf-8'):
    d = json.loads(l)
    if d['round'] < CUT: continue
    T = [t for t in d['results'] if t and 'home' in t[0]]
    t13 = [t for t in T if len(t) == 13]; t5 = [t for t in T if len(t) == 5]
    pairs = [('toto', t13[0])] if len(t13) == 1 else []
    if len(t5) == 2: pairs += list(zip(('mini toto A組', 'mini toto B組'), t5))
    for n, t in pairs:
        c = np.array(d['votes'].get(n, {}).get('counts', []), float)
        if c.shape != (len(t), 3) or (c <= 0).any() or any(not isinstance(m['goals'], list) for m in t): continue
        D[len(t)].append((d['round'], c[0].sum(), nz(c), np.array([oc(m['goals']) for m in t])))
S = {'票のとおり': lambda q: q, '本命寄り(票^1.5)': lambda q: nz(q ** 1.5), '票^0.75': lambda q: nz(q ** .75), '票^0.5': lambda q: nz(q ** .5), '均等': lambda q: np.full_like(q, 1 / 3),
     '補正した確率': fix, '割安寄り(補正^2÷票)': lambda q: nz(fix(q) ** 2 / q)}
for n, share in ((13, .35), (5, .5)):
    G = D[n]; print(f'== {"toto13" if n == 13 else "mini"} {len(G)}くじ 第{G[0][0]}〜{G[-1][0]}回 1等への払戻は売上の{share:.0%}')
    R = np.array([g[0] for g in G]); u = np.unique(R); I = np.arange(n)
    ev = lambda P, q, N, y: np.exp(np.log(P[I, y]).sum(-1)) * share * N * (lambda L: -np.expm1(-L) / L)(np.maximum(N * np.exp(np.log(q[I, y]).sum(-1)), 1e-12))
    sims = [np.stack([rng.choice(3, 20000, p=p) for p in fix(q)], 1) for _, _, q, _ in G]
    base = None
    for nm, f in S.items():
        r = np.array([ev(f(q), q, N, y) for _, N, q, y in G]); s = np.array([r[R == k].sum() for k in u]); c = np.array([(R == k).sum() for k in u]); b = rng.integers(0, len(u), (5000, len(u)))
        base = r if base is None else base; e = r - base; se = np.array([e[R == k].sum() for k in u]); pd = np.percentile(se[b].sum(1) / c[b].sum(1), [2.5, 97.5]).round(3)
        m = np.array([ev(f(q), q, N, y).mean() for (_, N, q, _), y in zip(G, sims)])
        print(f'{nm}: 実際の結果 {r.mean():.3f} {np.percentile(s[b].sum(1) / c[b].sum(1), [2.5, 97.5]).round(3)} 票のとおりとの差 {e.mean():+.3f} {pd} 上位3回を除く {np.sort(r)[:-3].sum() / len(r):.3f} | 補正確率が正しいとした期待値 {m.mean():.3f} | 1等の出る割合(1口あたり, 100万分の) {np.mean([np.prod((f(q) * fix(q)).sum(1)) for _, _, q, _ in G]) * 1e6:.2f}')
