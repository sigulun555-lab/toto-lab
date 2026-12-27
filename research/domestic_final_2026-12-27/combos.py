#!/usr/bin/env python3
"""国内（J1〜J3）の勝敗: 計算・投票・投票の補正・J1オッズの組み合わせ。係数と計算の設定は第1528回までで決め、第1529回以降だけで比べる。
Usage: combos.py <JPN.csv>（football-data.co.uk、オッズは締切値）"""
import sys, collections, datetime as dt, itertools
from concurrent.futures import ProcessPoolExecutor
import numpy as np
from scipy.optimize import minimize
exec(open('research/domestic_mix_2026-12-27/domestic_mix.py').read().split("if __name__ == '__main__':")[0].split('def job(g):')[0])
GRID = [(480, 6), (240, 6), (960, 6), (480, 15), (480, 30), (960, 30)]
def job(z):
    (hl, k), day, ix = z; tr = [(*m[:5], None) for m in M if m[0] < day]
    if len(tr) < 300: return []
    At, De, mh, ma = R.fit(tr, day, hl, k)
    return [((hl, k), i, R.outcome(mh * At[S[i][2][1]] * De[S[i][2][2]], ma * At[S[i][2][2]] * De[S[i][2][1]])) for i in ix]
def pool(w, Xs, b):
    z = sum(a_ * np.log(x) for a_, x in zip(w, Xs)) + np.array([0, *b]); z = np.exp(z - z.max(1, keepdims=True)); return z / z.sum(1, keepdims=True)
if __name__ == '__main__':
    G = collections.defaultdict(list)
    for i, s in enumerate(S): G[s[2][0] - dt.timedelta(s[2][0].weekday())].append(i)
    with ProcessPoolExecutor(4) as ex: Z = [q for o in ex.map(job, [(g, d, ix) for g in GRID for d, ix in G.items()], chunksize=4) for q in o]
    PP = {g: {} for g in GRID}
    for g, i, p in Z: PP[g][i] = p
    I = sorted(PP[GRID[0]]); PP = {g: np.array([PP[g][i] for i in I]) for g in GRID}; S = [S[i] for i in I]; V = np.array([s[3] for s in S]); C = np.array([a.vote_fix(v) for v in V])
    y = np.array([0 if s[2][3] > s[2][4] else 1 if s[2][3] == s[2][4] else 2 for s in S]); r = np.array([s[0] for s in S]); lg = np.array([s[1] for s in S]); n = np.arange(len(y))
    has = np.array([s[4] is not None for s in S]); O_ = np.array([s[4] if s[4] is not None else [1 / 3] * 3 for s in S]); tr = r < 1529; te = ~tr; ll = lambda p: -np.log(p[n, y]); rng = np.random.default_rng(5)
    print('計算の設定（1528回までの対数損失 / 1529回以降）'); [print('  半減期・引き寄せ', g, ll(p)[tr].mean().round(4), ll(p)[te].mean().round(4)) for g, p in PP.items()]
    best = min(GRID, key=lambda g: ll(PP[g])[tr].mean()); P, P2 = PP[GRID[0]], PP[best]; print('選んだ設定', best)
    def learn(Xs, k):
        f = lambda w: -np.log(pool(w[:len(Xs)], Xs, w[len(Xs):])[n, y])[k].mean() + .002 * (w ** 2).sum()
        w = minimize(f, [1 / len(Xs)] * len(Xs) + [0, 0]).x; print('   係数', w.round(3), 'n', k.sum()); return pool(w[:len(Xs)], Xs, w[len(Xs):])
    def show(nm, k, X, base):
        u = np.unique(r[k]); B = rng.integers(0, len(u), (4000, len(u))); b0 = ll(X[base]); c = np.array([(r[k] == q).sum() for q in u]); print('==', nm, k.sum(), '試合', len(u), '回')
        for m_, p in X.items():
            e = (b0 - ll(p))[k]; s = np.array([e[r[k] == q].sum() for q in u]); print(f'  {m_}: {ll(p)[k].mean():.4f} 差 {e.mean():+.4f} {np.percentile(s[B].sum(1) / c[B].sum(1), [2.5, 97.5]).round(4)} 的中 {(p.argmax(1) == y)[k].mean():.3f}')
    b = '計算3+票7'; X = {b: .3 * P + .7 * V, '計算3+補正票7': .3 * P + .7 * C, '選んだ計算3+補正票7': .3 * P2 + .7 * C, '計算5+補正票5': .5 * P + .5 * C, '学習した重み(計算,票)': learn([P2, V], tr)}
    show('全部 1529回〜', te, X, b); show('J2・J3 1529回〜', te & np.isin(lg, ('j2', 'j3')), X, b); show('J1 1529回〜', te & (lg == 'j1'), X, b); show('百年構想J1', te & (lg == 'j1s'), X, b)
    XO = {b: X[b], 'オッズ5+票5': .5 * O_ + .5 * V, 'オッズ5+補正票5': .5 * O_ + .5 * C, 'オッズ7+補正票3': .7 * O_ + .3 * C, 'オッズ5+計算3+補正票2': .5 * O_ + .3 * P + .2 * C, 'オッズだけ': O_, '計算3+補正票7': X['計算3+補正票7'], '学習した重み(オッズ,計算,票)': learn([O_, P2, V], tr & has)}
    show('J1オッズあり 1529回〜', te & has, XO, b); show('J1オッズあり 1528回まで（参考）', tr & has, XO, b)
