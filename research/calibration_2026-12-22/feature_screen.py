#!/usr/bin/env python3
"""候補の特徴量がオッズに上乗せできるかを一括判定。オッズの対数を土台に固定し、特徴量1つ（ホーム対アウェイ軸 or 引分軸）を足した尤度比検定。
過去の試合だけで特徴量を計算。前半で係数を決め後半で評価した利得も出す。Usage: <odds dir>"""
import csv, datetime as dt, glob, os, sys, numpy as np
from collections import defaultdict
from scipy.optimize import minimize
from scipy.stats import chi2
O = sys.argv[1]; R = []
for f in sorted(glob.glob(f'{O}/eu/*_*.csv')):
    s, l = os.path.basename(f)[:-4].split('_')
    for r in csv.DictReader(open(f, encoding='utf-8-sig', errors='replace')):
        if r.get('FTHG') and r.get('AvgH') and r.get('AvgD') and r.get('AvgA'):
            r.update(s=s, l=l, d=dt.datetime.strptime(r['Date'], '%d/%m/%Y').date()); R.append(r)
R.sort(key=lambda r: r['d'])
num = lambda r, k: float(r[k]) if r.get(k) not in (None, '') else np.nan
def imp(r, k): q = np.array([1 / num(r, k + x) for x in 'HDA']); return q / q.sum()
teams = defaultdict(set)
for r in R: teams[r['s'], r['l']] |= {r['HomeTeam'], r['AwayTeam']}
hist = defaultdict(list); h2h = defaultdict(list); ref = defaultdict(list); X = []
mean = lambda v, n, k: np.mean(v[-n:]) if len(v) >= k else np.nan
for r in R:
    h, a, l = r['HomeTeam'], r['AwayTeam'], r['l']; p = imp(r, 'Avg'); g = num(r, 'FTHG') - num(r, 'FTAG'); y = 0 if g > 0 else 1 if g == 0 else 2; e = (y == 0) - (y == 2) - (p[0] - p[2])
    H, A = hist[l, h], hist[l, a]; F = {}
    F['休養日の差'] = np.clip((r['d'] - H[-1][0]).days, 0, 14) - np.clip((r['d'] - A[-1][0]).days, 0, 14) if H and A else np.nan
    for nm, i, n in (('直近5試合の調子(期待との差)', 1, 5), ('直近10試合の調子(期待との差)', 1, 10), ('枠内シュート差(直近10)', 2, 10), ('決定力の運(得点−枠内率, 直近10)', 3, 10), ('コーナー差(直近10)', 4, 10), ('退場(直前の試合)', 5, 1)):
        F[nm] = mean([x[i] for x in H], n, min(n, 5)) - mean([x[i] for x in A], n, min(n, 5))
    F['対戦成績(期待との差)'] = mean(h2h[l, h, a], 4, 1)
    F['審判のホーム寄り'] = mean(ref[r.get('Referee')], 30, 8) if r.get('Referee') else np.nan
    F['昇降格直後の差'] = (h not in teams['2526', l]) - float(a not in teams['2526', l]) if r['s'] == '2627' else np.nan
    t = r.get('Time') or ''; F['昼開始(15時前)'] = float(int(t[:2]) < 15) if t[:2].isdigit() else np.nan
    F['平日開催'] = float(r['d'].weekday() in (1, 2, 3))
    F['冬(12-2月)'] = float(r['d'].month in (12, 1, 2)); F['シーズン終盤(4-5月)'] = float(r['d'].month in (4, 5))
    try: c = imp(r, 'AvgC'); F['オッズの動き(締切−事前)'] = (np.log(c[0] / c[2]) - np.log(p[0] / p[2]))
    except (ValueError, ZeroDivisionError): F['オッズの動き(締切−事前)'] = np.nan
    try: o = 1 / num(r, 'Avg>2.5'); u = 1 / num(r, 'Avg<2.5'); F['合計得点のオッズ'] = o / (o + u) - .5
    except ZeroDivisionError: F['合計得点のオッズ'] = np.nan
    try: F['オッズ会社の割れ(最大/平均)'] = np.log(num(r, 'MaxH') / num(r, 'AvgH')) - np.log(num(r, 'MaxA') / num(r, 'AvgA'))
    except ZeroDivisionError: F['オッズ会社の割れ(最大/平均)'] = np.nan
    X.append((r['d'].toordinal(), r['s'], l, p, y, F)); st = num(r, 'HST') - num(r, 'AST'); co = num(r, 'HC') - num(r, 'AC')
    for t, s, k in ((h, 1, 'HR'), (a, -1, 'AR')): hist[l, t].append((r['d'], s * e, s * st, s * g - .3 * s * st, s * co, num(r, k)))
    h2h[l, h, a].append(e); h2h[l, a, h].append(-e); ref[r.get('Referee')].append(e)
print('試合', len(X), 'リーグ', sorted({x[2] for x in X}))
def P(p, x, b): z = np.log(p) + np.outer(x, [b[0], b[1], -b[0]]); z = np.exp(z - z.max(1, keepdims=True)); return z / z.sum(1, keepdims=True)
def nll(p, x, y, b): return -np.log(P(p, x, b)[np.arange(len(y)), y])
out = []
for nm in X[0][5]:
    z = [x for x in X if np.isfinite(x[5][nm])]
    if len(z) < 200: out.append((1, nm, len(z), 'データ不足')); continue
    p, y, f = np.array([x[3] for x in z]), np.array([x[4] for x in z]), np.array([x[5][nm] for x in z], float)
    if f.std() == 0: continue
    c = len(z) // 2; f = (f - f[:c].mean() * 0) / f.std(); q = lambda i: minimize(lambda b: nll(p[i], f[i], y[i], b).mean(), [0, 0]).x
    b = q(slice(None)); lr = 2 * (nll(p, f, y, [0, 0]).sum() - nll(p, f, y, b).sum()); bt = q(slice(0, c)); G = nll(p[c:], f[c:], y[c:], [0, 0]) - nll(p[c:], f[c:], y[c:], bt)
    out.append((chi2.sf(lr, 2), nm, len(z), f'係数 {b.round(3)}  後半の利得 {G.mean():+.4f} ± {1.96 * G.std() / len(G) ** .5:.4f}'))
m = len(out)
for i, (pv, *r) in enumerate(sorted(out, key=lambda x: x[0])): print(f'p={pv:.4f} Holm={min(1, pv * (m - i)):.3f}', *r)
