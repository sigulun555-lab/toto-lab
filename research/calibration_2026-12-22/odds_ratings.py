#!/usr/bin/env python3
"""候補の一括検証（欧州9リーグ911試合＋J1）: 過去オッズ由来のチーム力、オッズの変換方法(power)、休養日差。Usage: <odds dir>"""
import csv, datetime as dt, sys, numpy as np
from concurrent.futures import ProcessPoolExecutor
from scipy.stats import skellam
from scipy.optimize import brentq
sys.path.insert(0, 'research/calibration_2026-12-22')
O = sys.argv[1]; LG = 'E0 E1 D1 D2 SP1 I1 F1 N1 P1 JPN'.split(); WS = (0, .5, .8, 1)
G = np.exp(np.linspace(np.log(.25), np.log(4), 90)); H, A = np.meshgrid(G, G, indexing='ij'); GP = np.stack([skellam.sf(0, H, A), skellam.pmf(0, H, A), skellam.cdf(-1, H, A)], -1)
def inv(p): i = ((GP - p) ** 2).sum(-1).argmin(); return H.flat[i], A.flat[i]
def power(q): k = brentq(lambda k: (q ** k).sum() - 1, .5, 3); return q ** k
def read(l):
    out = []
    if l == 'JPN':
        for r in csv.DictReader(open(f'{O}/new_JPN.csv', encoding='utf-8-sig')):
            d = dt.datetime.strptime(r['Date'], '%d/%m/%Y').date()
            if d.year >= 2025 and r['AvgCH'] and r['HG']: q = np.array([1 / float(r['AvgC' + k]) for k in 'HDA']); out.append((d, r['Home'], r['Away'], int(r['HG']), int(r['AG']), q))
    else:
        for s in ('2526', '2627'):
            for r in csv.DictReader(open(f'{O}/eu/{s}_{l}.csv', encoding='utf-8-sig', errors='replace')):
                if r.get('FTHG') and r.get('AvgH'): q = np.array([1 / float(r['Avg' + k]) for k in 'HDA']); out.append((dt.datetime.strptime(r['Date'], '%d/%m/%Y').date(), r['HomeTeam'], r['AwayTeam'], int(r['FTHG']), int(r['FTAG']), q))
    return [m + (m[5] / m[5].sum(), inv(m[5] / m[5].sum())) for m in out]
def newton(tr, day, w, hl, ridge):
    T = {t: i for i, t in enumerate(sorted({x for m in tr for x in m[1:3]}))}; n = len(T); N = len(tr); X = np.zeros((2 * N, 2 * n + 2)); y = np.zeros(2 * N); W = np.zeros(2 * N)
    for i, m in enumerate(tr):
        X[2 * i, [T[m[1]], -2, -1]] = 1; X[2 * i, n + T[m[2]]] = -1; X[2 * i + 1, [T[m[2]], -2]] = 1; X[2 * i + 1, n + T[m[1]]] = -1
        y[2 * i], y[2 * i + 1] = w * m[7][0] + (1 - w) * m[3], w * m[7][1] + (1 - w) * m[4]; W[2 * i:2 * i + 2] = .5 ** ((day - m[0]).days / hl)
    R = np.full(2 * n + 2, 2. * ridge); R[-2:] = 0; b = np.zeros(2 * n + 2); b[-2] = .3
    for _ in range(40):
        mu = np.exp(X @ b); st = np.linalg.solve((X * (W * mu)[:, None]).T @ X + np.diag(R + 1e-10), X.T @ (W * (y - mu)) - R * b); b += st
        if abs(st).max() < 1e-8: break
    return T, n, b
def league(l):
    M = read(l); out = []; d = dt.date(2026, 10, 5)
    while d < dt.date(2026, 12, 22):
        e = d + dt.timedelta(7); te = [m for m in M if d <= m[0] < e]; tr = [m for m in M if m[0] < d]
        if te:
            F = {w: newton(tr, d, w, 120 if w else 240, 1 if w else 4) for w in WS}
            for m in te:
                P = {}
                for w, (T, n, b) in F.items():
                    at = lambda t, o: b[o + T[t]] if t in T else 0.
                    lh = np.exp(b[-2] + b[-1] + at(m[1], 0) - at(m[2], n)); la = np.exp(b[-2] + at(m[2], 0) - at(m[1], n)); P[f'過去オッズ{w}'] = np.array([skellam.sf(0, lh, la), skellam.pmf(0, lh, la), skellam.cdf(-1, lh, la)])
                rs = [min(14, (m[0] - max([x[0] for x in M if x[0] < m[0] and t in x[1:3]] or [m[0] - dt.timedelta(14)])).days) for t in m[1:3]]
                out.append((d.toordinal(), l, P, m[6], power(m[5]), 0 if m[3] > m[4] else 1 if m[3] == m[4] else 2, rs[0] - rs[1]))
        d = e
    return out
if __name__ == '__main__':
    import engine_draw_fix as ef
    with ProcessPoolExecutor(4) as ex: Z = [x for r in ex.map(league, LG) for x in r]
    rng = np.random.default_rng(8)
    for nm, f in (('欧州9リーグ', lambda x: x[1] != 'JPN'), ('J1（オッズは締切値）', lambda x: x[1] == 'JPN')):
        z = [x for x in Z if f(x)]; D = {k: np.array([x[2][k] for x in z]) for k in z[0][2]}; D['当日のオッズ(比例)'] = np.array([x[3] for x in z]); D['当日のオッズ(power)'] = np.array([x[4] for x in z])
        ef.report(nm, [x[0] for x in z], [x[5] for x in z], D, '過去オッズ0', rng)
        r = np.array([x[6] for x in z]); y = np.array([x[5] for x in z]); o = D['当日のオッズ(比例)']
        for a, b, t in ((-99, -2, 'ホームが2日以上短い'), (2, 99, 'アウェイが2日以上短い')):
            s = (r <= b) if a < 0 else (r >= a); print('  休養', t, 'n', s.sum(), 'ホーム勝ち 実際', (y[s] == 0).mean().round(3), 'オッズ', o[s, 0].mean().round(3))
