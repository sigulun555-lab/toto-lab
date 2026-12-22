#!/usr/bin/env python3
"""プレミアに絞った「オッズ 対 得点ポアソン」。2025/26（履歴 2024/25）と 2026/27 を週ごとに検証。Usage: <dir eu>"""
import csv, datetime as dt, sys
from concurrent.futures import ProcessPoolExecutor
import numpy as np
from scipy.stats import skellam
import odds_vs_model_replication as r
O = sys.argv[1]


def read(l):
    out = []
    for s in ('2425', '2526', '2627'):
        for x in csv.DictReader(open(f'{O}/{s}_{l}.csv', encoding='utf-8-sig', errors='replace')):
            if x.get('FTHG') and x.get('AvgH'):
                q = np.array([1 / float(x[c]) for c in ('AvgH', 'AvgD', 'AvgA')]); out.append((dt.datetime.strptime(x['Date'], '%d/%m/%Y').date(), x['HomeTeam'], x['AwayTeam'], int(x['FTHG']), int(x['FTAG']), q / q.sum()))
    return out


def one(a):
    l, d = a; M = read(l); e = d + dt.timedelta(7); te = [m for m in M if d <= m[0] < e]; out = []
    if te:
        T, n, b = r.newton([m for m in M if m[0] < d], d, 480, 2); at = lambda t, o: b[o + T[t]] if t in T else 0.
        for _, h, w, g, k, q in te:
            lh = np.exp(b[-2] + b[-1] + at(h, 0) - at(w, n)); la = np.exp(b[-2] + at(w, 0) - at(h, n)); y = 0 if g > k else 1 if g == k else 2
            P = np.array([skellam.sf(0, lh, la), skellam.pmf(0, lh, la), skellam.cdf(-1, lh, la)]); out.append((l, d.toordinal(), -np.log(P[y]), -np.log(q[y]), P.argmax() == y, q.argmax() == y))
    return out


if __name__ == '__main__':
    W = [dt.date(2025, 9, 15) + dt.timedelta(7 * i) for i in range(66)]
    with ProcessPoolExecutor(4) as ex: A = [x for z in ex.map(one, [(l, d) for l in ('E0', 'D1') for d in W], chunksize=4) for x in z]
    rng = np.random.default_rng(3)
    for l in ('E0', 'D1'):
        for nm, lo in (('all', 0), ('2026/27', dt.date(2026, 8, 1).toordinal())):
            x = [a for a in A if a[0] == l and a[1] >= lo]; d = np.array([a[2] - a[3] for a in x]); g = np.array([a[1] for a in x]); u = np.unique(g); S = np.array([d[g == k].sum() for k in u]); C = np.array([(g == k).sum() for k in u]); i = rng.integers(0, len(u), (20000, len(u)))
            print(l, nm, 'n', len(x), 'model', round(np.mean([a[2] for a in x]), 4), 'odds', round(np.mean([a[3] for a in x]), 4), 'gain', d.mean().round(4), np.percentile(S[i].sum(1) / C[i].sum(1), [2.5, 97.5]).round(4), 'hit model/odds', np.mean([a[4] for a in x]).round(3), np.mean([a[5] for a in x]).round(3))
