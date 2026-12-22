#!/usr/bin/env python3
"""911試合「オッズ 対 得点ポアソン」の別実装による再計算。xg_test.py のコードは使わない（Newton法・行列で実装）。
Usage: odds_vs_model_replication.py <dir eu>"""
import csv, datetime as dt, sys
from concurrent.futures import ProcessPoolExecutor
import numpy as np
from scipy.stats import poisson, skellam
O = sys.argv[1]; LG = 'E0 E1 D1 D2 SP1 I1 F1 N1 P1'.split()
CFG = {'same_as_first(240d,ridge4)': (240, 4), 'production_like(480d,ridge2)': (480, 2)}
START, END = dt.date(2026, 10, 5), dt.date(2026, 12, 22)


def read(l):
    out = []
    for s in ('2526', '2627'):
        for r in csv.DictReader(open(f'{O}/{s}_{l}.csv', encoding='utf-8-sig', errors='replace')):
            if r.get('FTHG'):
                q = np.array([1 / float(r[c]) for c in ('AvgH', 'AvgD', 'AvgA')])
                out.append((dt.datetime.strptime(r['Date'], '%d/%m/%Y').date(), r['HomeTeam'], r['AwayTeam'], int(r['FTHG']), int(r['FTAG']), q / q.sum()))
    return out


def newton(tr, day, hl, ridge):
    T = {t: i for i, t in enumerate(sorted({x for m in tr for x in m[1:3]}))}; n = len(T); N = len(tr)
    X = np.zeros((2 * N, 2 * n + 2)); y = np.zeros(2 * N); w = np.zeros(2 * N)
    for i, (d, h, a, g, k, _) in enumerate(tr):
        assert d < day  # 未来の試合が混ざっていないこと
        X[2 * i, [T[h], -2, -1]] = 1; X[2 * i, n + T[a]] = -1; X[2 * i + 1, [T[a], -2]] = 1; X[2 * i + 1, n + T[h]] = -1
        y[2 * i], y[2 * i + 1] = g, k; w[2 * i:2 * i + 2] = .5 ** ((day - d).days / hl)
    R = np.full(2 * n + 2, 2. * ridge); R[-2:] = 0; b = np.zeros(2 * n + 2); b[-2] = .3
    for _ in range(50):
        mu = np.exp(X @ b); st = np.linalg.solve((X * (w * mu)[:, None]).T @ X + np.diag(R + 1e-10), X.T @ (w * (y - mu)) - R * b); b += st
        if abs(st).max() < 1e-9: break
    return T, n, b


def league(l):
    M = read(l); out = []; d = START
    while d < END:
        e = d + dt.timedelta(7); te = [m for m in M if d <= m[0] < e]; tr = [m for m in M if m[0] < d]
        if te:
            F = {k: newton(tr, d, *c) for k, c in CFG.items()}
            for _, h, a, g, k, q in te:
                P = {}
                for name, (T, n, b) in F.items():
                    at = lambda t, o: b[o + T[t]] if t in T else 0.
                    lh = np.exp(b[-2] + b[-1] + at(h, 0) - at(a, n)); la = np.exp(b[-2] + at(a, 0) - at(h, n))
                    P[name] = np.array([skellam.sf(0, lh, la), skellam.pmf(0, lh, la), skellam.cdf(-1, lh, la)])
                out.append((d, l, P, q, 0 if g > k else 1 if g == k else 2))
        d = e
    return out


if __name__ == '__main__':
    with ProcessPoolExecutor(4) as ex: A = [x for r in ex.map(league, LG) for x in r]
    y = np.array([a[4] for a in A]); i = np.arange(len(y)); L = lambda P: -np.log(np.clip(P[i, y], 1e-12, 1)); Q = np.array([a[3] for a in A]); rng = np.random.default_rng(77)
    print('n', len(y), 'odds LL', round(L(Q).mean(), 4))
    for name in CFG:
        P = np.array([a[2][name] for a in A]); d = L(P) - L(Q)
        def ci(lab):
            u = np.unique(lab); S = np.array([d[lab == k].sum() for k in u]); C = np.array([(lab == k).sum() for k in u]); r = rng.integers(0, len(u), (20000, len(u)))
            return np.percentile(S[r].sum(1) / C[r].sum(1), [2.5, 97.5]).round(4).tolist()
        wk = np.array([a[0].toordinal() for a in A]); lg = np.array([a[1] for a in A])
        print(f'{name}: model LL {L(P).mean():.4f} gain {d.mean():.4f} CI(week) {ci(wk)} CI(league) {ci(lg)} | leagues better {sum(d[lg == k].mean() > 0 for k in LG)}/9 | E0 {d[lg == "E0"].mean():.4f} (n={(lg == "E0").sum()})')
        for w in (.7, .5, .3): print('   odds weight', w, 'LL', round(L(w * Q + (1 - w) * P).mean(), 4))
