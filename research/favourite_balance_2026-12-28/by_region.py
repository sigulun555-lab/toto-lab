#!/usr/bin/env python3
"""国内（J1）と海外（プレミア・ブンデス）で、オッズと票の割合を別々に見る。形は w*オッズ+(1-w)*票 だけ。
Usage: by_region.py <JPN.csv> <espn_j1.json> <欧州CSVのフォルダ>（balance.py と同じ）"""
import sys, io, contextlib
src = open('research/vote_bias_2026-12-27/bias.py', encoding='utf-8').read().split("print('\\n(1)")[0]
with contextlib.redirect_stdout(io.StringIO()): exec(src)
W = np.round(np.arange(.3, 1.001, .05), 2); L = np.array([ll(w * O + (1 - w) * V) for w in W]); b = L[list(W).index(.5)]; f = V.argmax(1); act = (y == f) * 1.
def opt(k):
    u, ix = np.unique(r[k], return_inverse=True); S = np.array([np.bincount(ix, x[k]) for x in L]); B = rng.integers(0, len(u), (4000, len(u)))
    m = W[S[:, B].sum(2).argmin(0)]; return f'最適 {W[L[:, k].mean(1).argmin()]:.2f} 95%区間 {np.percentile(m, 2.5):.2f}〜{np.percentile(m, 97.5):.2f}'
J = lg == 'J1'
for nm, k in (('国内 J1', J), ('海外 全部', ~J), (' プレミア', lg == 'E0'), (' ブンデス', lg == 'D1'), ('国内 1529回〜', J & (r >= 1529)), ('海外 1529回〜', ~J & (r >= 1529))):
    print(f'== {nm}: {k.sum()}試合 {opt(k)}')
    for w in (.5, .6, .7, .8, .9, 1.):
        p = w * O + (1 - w) * V; print(f'   オッズ{w*10:.0f}: 差 {boot(b - ll(p), k)} 本命の見すぎ {(p[n, f] - act)[k].mean():+.1%} 的中 {(p.argmax(1) == y)[k].mean():.1%}')
# 分けて選ぶ価値があるか: 前の期間で選んだ重みを、後の期間で比べる
tr, te = r < 1529, r >= 1529; w = {nm: L[:, k].mean(1).argmin() for nm, k in (('共通', tr), ('国内', tr & J), ('海外', tr & ~J))}
print('〜1528回で選んだオッズの重み', {k: float(W[v]) for k, v in w.items()}); sep = np.where(J, L[w['国内']], L[w['海外']]); print('1529回〜 分けた形−共通の形', boot(L[w['共通']] - sep, te))
