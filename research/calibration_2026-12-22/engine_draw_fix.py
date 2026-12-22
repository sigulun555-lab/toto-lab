#!/usr/bin/env python3
"""本番エンジンの引き分け補正（Dixon-Coles ρ=-0.10 と、互角の試合への上乗せ 最大+20pt）の検証。研究用。
A: 単純ポアソンの得点期待値に各補正を掛ける（国内 1618回以降の時系列検証）。1618-1664 と 1665以降を分けて表示。
B: 締切前に保存した本番エンジンの確率から得点期待値を逆算し、補正だけを外す（1665回以降）。市場70%との混合も。"""
import io, contextlib, runpy, numpy as np
from concurrent.futures import ProcessPoolExecutor
from scipy.optimize import least_squares
from math import factorial
F = np.array([factorial(k) for k in range(9)], float); K = np.arange(9); R = 'research/calibration_2026-12-22/'
VAR = {'current(rho-.10,+20)': (-.1, .3, .2), 'rho only': (-.1, .3, 0), 'boost only(+20)': (0, .3, .2), 'V1(+10,gap8)': (0, .08, .1), 'none': (0, .3, 0)}


def out(lh, la, rho, th, am, cup=False):
    X = np.outer(np.exp(-lh) * lh ** K / F, np.exp(-la) * la ** K / F)
    X[0, 0] *= 1 - lh * la * rho; X[0, 1] *= 1 + lh * rho; X[1, 0] *= 1 + la * rho; X[1, 1] *= 1 - rho
    p = np.array([np.tril(X, -1).sum(), np.trace(X), np.triu(X, 1).sum()]); p /= p.sum()
    def add(p, b): s = p[0] / (p[0] + p[2]); return np.array([p[0] - b * s, p[1] + b, p[2] - b * (1 - s)])
    g = abs(p[0] - p[2])
    if g < th: p = add(p, am * (1 - g / th))
    return add(p, .1 * (1 - p[1])) if cup else p


def invert(p):
    best = None
    for cup in (False, True):
        for s in ((1.3, 1.3), (2, 1), (1, 2), (.8, .8), (2.5, .6), (.6, 2.5), (1.6, 1.4), (1.4, 1.6)):
            r = least_squares(lambda z: out(*np.exp(z), *VAR['current(rho-.10,+20)'], cup) - p, np.log(s)); e = abs(r.fun).max()
            if best is None or e < best[0] - 1e-4: best = (e, *np.exp(r.x), cup)
    return best


def chunk(r):
    m = runpy.run_path(R + 'domestic.py', run_name='x'); return m['walk'](r, 480, 8)


def report(name, g, y, D, base, rng):
    g = np.array(g); y = np.array(y); i = np.arange(len(y)); L = {k: -np.log(np.clip(v[i, y], 1e-9, 1)) for k, v in D.items()}; u = np.unique(g); print(f'\n{name}: n={len(y)} rounds={len(u)} actual draw {np.mean(y == 1):.3f}')
    C = np.array([(g == k).sum() for k in u]); b = rng.integers(0, len(u), (20000, len(u)))
    for k, v in D.items():
        d = L[base] - L[k]; S = np.array([d[g == q].sum() for q in u]); c = np.percentile(S[b].sum(1) / C[b].sum(1), [2.5, 97.5]); print(f'  {k:30s} LL {L[k].mean():.4f} hit {np.mean(v.argmax(1) == y):.3f} meanDraw {v[:, 1].mean():.3f} drawPicks {(v.argmax(1) == 1).sum()} drawPickHit {np.mean(y[v.argmax(1) == 1] == 1) if (v.argmax(1) == 1).any() else float("nan"):.3f} gain {d.mean():+.4f} [{c[0]:+.4f},{c[1]:+.4f}]')


if __name__ == '__main__':
    rng = np.random.default_rng(5); base = 'current(rho-.10,+20)'
    with contextlib.redirect_stdout(io.StringIO()): c = runpy.run_path(R + 'compare.py')
    ks = c['K']
    with ProcessPoolExecutor(4) as ex:
        W = [q for z in ex.map(chunk, [range(a, min(a + 8, 1682)) for a in range(1618, 1682, 8)]) for q in z]; I = list(ex.map(invert, [c['E'][k] for k in ks]))
    for nm, f in (('A 単純ポアソン 1618-1664', lambda r: r < 1665), ('A 単純ポアソン 1665以降', lambda r: r >= 1665)):
        Z = [q for q in W if f(q[0])]; report(nm, [q[0] for q in Z], [q[4] for q in Z], {k: np.array([out(q[5], q[6], *v) for q in Z]) for k, v in VAR.items()}, base, rng)
    er = np.array([x[0] for x in I]); ok = er < .004; print('\n逆算の誤差', np.percentile(er, [50, 90, 100]).round(4), '使える', ok.sum(), '/', len(ok), 'cup扱い', sum(x[3] for x, o in zip(I, ok) if o))
    kk = [k for k, o in zip(ks, ok) if o]; J = [x for x, o in zip(I, ok) if o]; D = {k: np.array([out(x[1], x[2], *v, x[3]) for x in J]) for k, v in VAR.items()}; y = [c['y'][k] for k in kk]
    report('B 本番エンジン（モデルのみ）', [k[0] for k in kk], y, D, base, rng)
    m = [i for i, k in enumerate(kk) if k in c['MK']]; M = np.array([c['MK'][kk[i]] for i in m])
    report('B 本番30%＋投票70%', [kk[i][0] for i in m], [y[i] for i in m], {**{k: .3 * v[m] + .7 * M for k, v in D.items()}, 'votes only': M}, base, rng)
