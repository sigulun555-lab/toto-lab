#!/usr/bin/env python3
"""GOAL3の計算40・50・60%の追加確認（goal3_mix.py のデータを使う。本番は変えない）。"""
import contextlib, io, os, runpy
import numpy as np
with contextlib.redirect_stdout(io.StringIO()):
    g = runpy.run_path(os.path.join(os.path.dirname(__file__), 'goal3_mix.py'))
rows = sorted(g['rows'], key=lambda r: (r[2], r[1]))
y = np.array([r[5] for r in rows]); M = np.array([r[3] for r in rows]); V = np.array([r[4] for r in rows])
rd = np.array([r[1] for r in rows]); area = np.array([r[0] for r in rows]); year = np.array([r[2].year for r in rows])
I = np.arange(len(y))
def loss(w): return -np.log(np.clip((w * M + (1 - w) * V)[I, y], 1e-9, 1))
L30 = loss(.3)
def ci(d, mask):
    U = np.unique(rd[mask]); idx = [np.where(mask & (rd == u))[0] for u in U]; rng = np.random.default_rng(1)
    b = [d[np.concatenate([idx[i] for i in rng.integers(0, len(U), len(U))])].mean() for _ in range(4000)]
    return d[mask].mean(), *np.percentile(b, [2.5, 97.5])
def show(name, mask):
    out = []
    for w in (40, 50, 60):
        m, lo, hi = ci(L30 - loss(w / 100), mask); out.append(f'{w}%: {m:+.4f} [{lo:+.4f}, {hi:+.4f}]')
    print(f'{name}（{mask.sum()}枠）', ' / '.join(out))
print('■ 今（30%）との差。プラスが良い')
show('全部', I >= 0)
for a in ('国内', '海外（英独）'):
    show(a, area == a)
    for yr in np.unique(year):
        m = (area == a) & (year == yr)
        if m.sum() >= 60: show(f'  {a} {yr}年', m)
for k, n in enumerate(['実際0点', '実際1点', '実際2点', '実際3点以上']): show(n, y == k)
W = np.arange(0, 101, 5) / 100
print('\n■ 全部を5%きざみ（損失）'); print(' '.join(f'{int(round(w*100))}%={loss(w).mean():.4f}' for w in W))
print('\n■ 過去の回だけで割合を選び、次の回に使う（選び直しを毎回）')
for a in ('全部', '国内', '海外（英独）'):
    mask = (I >= 0) if a == '全部' else area == a
    L = np.array([loss(w) for w in W]); d = np.zeros(len(y)); used = np.zeros(len(y), bool); chosen = []
    for u in sorted(np.unique(rd[mask])):
        now = mask & (rd == u); past = mask & (rd < u)
        if past.sum() < 200: continue
        j = L[:, past].mean(1).argmin(); chosen.append(W[j]); d[now] = L30[now] - L[j, now]; used |= now
    m, lo, hi = ci(d, used)
    print(f'{a}: {used.sum()}枠 今との差 {m:+.4f} [{lo:+.4f}, {hi:+.4f}] 選ばれた割合 中央値{np.median(chosen)*100:.0f}%（{min(chosen)*100:.0f}〜{max(chosen)*100:.0f}%）')
m, lo, hi = ci(L30 - loss(.5), I >= 0)
half = (hi - lo) / 2
print(f'\n50%の差が偶然でないと言える目安の枠数: 約{int(len(y) * (half / m) ** 2)}枠（いま{len(y)}枠）')
