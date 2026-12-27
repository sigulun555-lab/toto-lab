#!/usr/bin/env python3
"""toto投票の偏り: (1)どこに偏るか (2)今の本番「オッズ5+票5」に補正を足すと良くなるか。
Usage: bias.py <JPN.csv> <espn_j1.json> <欧州CSVのフォルダ>（取り方は domestic_final_2026-12-27 と overseas_mix_2026-12-27 の説明）
主な判定（結果を見る前に決めた）: J1（発売時オッズ）と欧州を合わせ、係数を決めた後の第1529回以降で「オッズ5+補正票5」対「オッズ5+票5」。区間は回ごとのブートストラップ。"""
import sys, collections
import numpy as np
from scipy.optimize import minimize
av = sys.argv[:]
g = {'__name__': 'x'}; sys.argv = ['x', av[1], av[2]]; exec(open('research/domestic_final_2026-12-27/j1_odds.py').read(), g)
D = [(s[0], 'J1', s[2][1], s[2][2], s[3], np.array(g['OD'][k][0]), s[2][3:5], str(s[2][0])) for s in g['S'] if s[1] in ('j1', 'j1s') and (k := (s[2][0], *s[2][1:3])) in g['OD']]
h = {'__name__': 'x'}; sys.argv = ['x', av[3]]; exec(open('research/overseas_mix_2026-12-27/mix_vs_odds.py').read(), h)
D += [(s[0], s[1], s[2][1], s[2][2], s[3], np.array(s[2][5][0]), s[2][3:5], str(s[2][0])) for s in h['S']]
a = h['a']; r = np.array([d[0] for d in D]); lg = np.array([d[1] for d in D]); V, O = (np.array([d[i] for d in D], float) for i in (4, 5)); O /= O.sum(1, keepdims=True)
y = np.array([0 if d[6][0] > d[6][1] else 1 if d[6][0] == d[6][1] else 2 for d in D]); n = np.arange(len(y)); Y = np.eye(3)[y]; C = np.array([a.vote_fix(v) for v in V]); rng = np.random.default_rng(7)
ll = lambda p: -np.log(p[n, y]); print('試合', len(D), collections.Counter(lg), '回', r.min(), r.max(), '1529回以降', (r >= 1529).sum())
def boot(e, k):
    u, ix = np.unique(r[k], return_inverse=True); s = np.bincount(ix, e[k]); c = np.bincount(ix); B = rng.integers(0, len(u), (5000, len(u))); return f'{e[k].mean():+.4f} [{np.percentile(s[B].sum(1)/c[B].sum(1), 2.5):+.4f}, {np.percentile(s[B].sum(1)/c[B].sum(1), 97.5):+.4f}]'
print('\n(1) どこに偏るか  票 / オッズ / 実際')
def row(nm, k, j): print(f'  {nm}: {k.sum()}件 票 {V[k, j].mean():.1%} オッズ {O[k, j].mean():.1%} 実際 {Y[k, j].mean():.1%} 票−実際 {boot(V[:, j] - Y[:, j], k)} オッズ−実際 {boot(O[:, j] - Y[:, j], k)}')
al = r > 0
for j, nm in enumerate(('ホーム勝ち', '引き分け', 'アウェイ勝ち')): row(nm, al, j)
f = V.argmax(1); top = V.max(1)
for side, j in (('ホーム', 0), ('アウェイ', 2)):
    for lo, hi in ((.0, .5), (.5, .6), (.6, .7), (.7, .8), (.8, 1.01)):
        k = (f == j) & (top >= lo) & (top < hi)
        if k.sum() >= 20: row(f'票の本命が{side}で {lo:.0%}〜{min(hi, 1):.0%}', k, j)
for lo, hi in ((0, .15), (.15, .2), (.2, .25), (.25, .3), (.3, 1)): row(f'引き分け票 {lo:.0%}〜{hi:.0%}', (V[:, 1] >= lo) & (V[:, 1] < hi), 1)
print('  リーグ別の本命'); 
for l in ('J1', 'E0', 'D1'):
    k = lg == l; b = V - Y; print(f'   {l}: {k.sum()}試合 本命 票 {top[k].mean():.1%} オッズ {O[n, f][k].mean():.1%} 実際 {Y[n, f][k].mean():.1%}')
print('  クラブ別（票の勝率−オッズの勝率。20試合以上）')
T = collections.defaultdict(list)
for i, d in enumerate(D):
    for t, j in ((d[2], 0), (d[3], 2)): T[t].append((V[i, j] - O[i, j], Y[i, j] - O[i, j], r[i]))
Z = {t: np.array(v, float)[np.argsort([x[2] for x in v])] for t, v in T.items() if len(v) >= 20}
S = sorted(Z.items(), key=lambda q: -q[1][:, 0].mean())
for t, v in S[:7] + S[-7:]: print(f'   {t}: {len(v)}試合 票−オッズ {v[:, 0].mean():+.1%} 実際−オッズ {v[:, 1].mean():+.1%}')
h1, h2 = (np.array([v[s(len(v))][:, 0].mean() for v in Z.values()]) for s in (lambda m: slice(0, m // 2), lambda m: slice(m // 2, None))); print('   前半と後半の相関', np.corrcoef(h1, h2)[0, 1].round(2), 'クラブ数', len(Z))
print('   票−オッズ と 実際−オッズ の相関（票が正しい情報ならプラス）', np.corrcoef([v[:, 0].mean() for v in Z.values()], [v[:, 1].mean() for v in Z.values()])[0, 1].round(2))
print('\n(2) 今の本番（オッズ5+票5）との差。プラスが改善')
base = .5 * O + .5 * V
def pool(w): z = w[0] * np.log(O) + w[1] * np.log(V) + np.array([0, w[2], w[3]]); z = np.exp(z - z.max(1, keepdims=True)); return z / z.sum(1, keepdims=True)
tr = r < 1529; w = minimize(lambda w: ll(pool(w))[tr].mean() + .002 * (w ** 2).sum(), [.5, .5, 0, 0]).x; print('  学習した重み（オッズ, 票, 引分, アウェイ）1528回まで', w.round(3), tr.sum(), '試合')
X = {'オッズ5+票5（本番）': base, 'オッズ5+補正票5（主な判定）': .5 * O + .5 * C, 'オッズ7+票3': .7 * O + .3 * V, 'オッズ7+補正票3': .7 * O + .3 * C, 'オッズだけ': O, '票だけ': V, '補正票だけ': C, '学習した重み': pool(w)}
te = r >= 1529
for nm, k in (('第1529回以降 全部', te), (' J1', te & (lg == 'J1')), (' プレミア・ブンデス', te & (lg != 'J1')), ('第1528回まで（係数を決めた期間・参考）', tr), ('票の本命70%以上（1529回〜）', te & (top >= .7)), ('票とオッズの本命が違う（1529回〜）', te & (f != O.argmax(1)))):
    if k.sum() < 25: print(' ==', nm, k.sum(), '少なすぎ'); continue
    print(' ==', nm, k.sum(), '試合', len(np.unique(r[k])), '回')
    for m, p in X.items(): print(f'   {m}: {ll(p)[k].mean():.4f} 差 {boot(ll(base) - ll(p), k)} 的中 {(p.argmax(1) == y)[k].mean():.1%}')
