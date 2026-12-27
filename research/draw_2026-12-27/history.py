#!/usr/bin/env python3
"""引き分けは事前に読めるか。オッズ（football-data.co.uk）・公式投票・計算の3つで、引き分けが本命になる頻度と、見込みの高さ別の実際の割合を数える。
使い方（リポジトリの一番上で。numpy が必要）: history.py   生データは再配布しない。"""
import collections, csv, datetime as dt, io, json, re, sys
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
import numpy as np
sys.path.insert(0, 'scripts'); import auto_collect as a, auto_research as R, domestic_model as d
rng = np.random.default_rng(5)
def ci(y):
    y = np.asarray(y, float); s = 1.96 * (y.mean() * (1 - y.mean()) / len(y)) ** .5; return f'{y.mean():.1%} [{y.mean()-s:.1%}, {y.mean()+s:.1%}]'
def table(nm, p, y, odds=None):
    p, y = np.asarray(p, float), np.asarray(y); dr = y == 1; top = p.argmax(1) == 1
    print(f'== {nm}: {len(y)}試合 引き分け {dr.mean():.1%} / 引き分けが本命 {top.sum()}試合' + (f' 当たり {ci(dr[top])}' if top.sum() else ''))
    q = np.quantile(p[:, 1], [0, .2, .4, .6, .8, .9, 1])
    for lo, hi in zip(q, q[1:]):
        k = (p[:, 1] >= lo) & ((p[:, 1] < hi) if hi < q[-1] else (p[:, 1] <= hi))
        if k.sum(): print(f'  見込み {lo:.1%}〜{hi:.1%}: {k.sum()}試合 見込み平均 {p[k,1].mean():.1%} 実際 {ci(dr[k])}' + (f' 1円あたり払戻 {(odds[k,1]*dr[k]).mean():.3f}' if odds is not None else ''))
def get(u):
    try: return list(csv.DictReader(io.StringIO(a.get(a.ODDS + u).lstrip('\ufeff'))))
    except Exception as e: print('取得失敗', u, e); return []
def od(r, sets):
    for s in sets:
        try:
            o = [float(r[k]) for k in s]
            if min(o) > 1 and 1 < sum(1 / x for x in o) < 1.25: return o
        except (KeyError, ValueError, TypeError): pass
def europe():
    U = [f'mmz4281/{s}/{l}.csv' for l in ('E0', 'E1', 'D1', 'D2', 'I1', 'SP1', 'F1') for s in ('1920', '2021', '2122', '2223', '2324', '2425', '2526', '2627')]
    with ThreadPoolExecutor(6) as ex: L = list(zip(U, ex.map(get, U)))
    P, Y, O, G = [], [], [], []
    for u, rows in L:
        for r in rows:
            o = od(r, [('AvgH', 'AvgD', 'AvgA')])
            if o and r.get('FTR') in ('H', 'D', 'A'):
                p = 1 / np.array(o); P.append(p / p.sum()); O.append(o); Y.append('HDA'.index(r['FTR'])); 
                try: x = float(r['Avg>2.5']), float(r['Avg<2.5']); u25 = (1 / x[1]) / (1 / x[0] + 1 / x[1])
                except (KeyError, ValueError, TypeError, ZeroDivisionError): u25 = np.nan
                G.append((u.split('/')[-1][:-4], u25))
    P, Y, O = map(np.array, (P, Y, O)); lg = np.array([g[0] for g in G]); u = np.array([g[1] for g in G])
    table('欧州7リーグ 締切前オッズ', P, Y, O)
    for l in ('E0', 'D1'): table('  ' + l, P[lg == l], Y[lg == l], O[lg == l])
    gap = abs(P[:, 0] - P[:, 2])
    for nm, k in (('勝敗の差10pt未満', gap < .1), ('2.5点以下の見込み55%以上', u >= .55), ('両方', (gap < .1) & (u >= .55)), ('差10pt未満＋2.5点以下60%以上', (gap < .1) & (u >= .6)), ('差40pt以上', gap >= .4)): print(f'  {nm}: {k.sum()}試合 引き分け {ci(Y[k]==1)}')
def japan():
    P, Y, O = [], [], []
    for r in get('new/JPN.csv'):
        o = od(r, [('AvgCH', 'AvgCD', 'AvgCA'), ('AvgH', 'AvgD', 'AvgA'), ('PSCH', 'PSCD', 'PSCA')])
        if o and r.get('Res') in ('H', 'D', 'A'): p = 1 / np.array(o); P.append(p / p.sum()); O.append(o); Y.append('HDA'.index(r['Res']))
    if P: table('J1 締切時オッズ', P, Y, np.array(O))
M = [(m['day'], m['home'], m['away'], *m['score'], m['league']) for m in d.load() if m['state'] == 'game-over' and None not in m['score']]
def job(z):
    w, ms = z; tr = [(*m[:5], None) for m in M if m[0] < w]
    if len(tr) < 300: return []
    A, D, mh, ma = R.fit(tr, w); return [(R.outcome(mh * A[m[1]] * D[m[2]], ma * A[m[2]] * D[m[1]]), 0 if m[3] > m[4] else 1 if m[3] == m[4] else 2) for m in ms]
def model():
    G = collections.defaultdict(list)
    for m in M: G[m[0] - dt.timedelta(m[0].weekday())].append(m)
    with ProcessPoolExecutor(4) as ex: Z = [z for r in ex.map(job, G.items()) for z in r]
    table('J1〜J3 計算（その週より前の結果だけで学習）', [z[0] for z in Z], [z[1] for z in Z])
def votes():
    P, Y, RD = [], [], []
    for l in open('data/history/official_votes_results.jsonl', encoding='utf-8'):
        r = json.loads(l); ts = [t for t in r['results'] if t and 'home' in t[0]]; m5 = [t for t in ts if len(t) == 5]; t13 = [t for t in ts if len(t) == 13]
        use = [('toto', t13[0])] if t13 else list(zip(('mini toto A組', 'mini toto B組'), m5)) if len(m5) == 2 else []
        for n, t in use:
            v = r['votes'].get(n)
            if not v or len(v['counts']) != len(t): continue
            for x, c in zip(t, v['counts']):
                if sum(c) and None not in x['goals']: g = x['goals']; P.append(np.array(c) / sum(c)); Y.append(0 if g[0] > g[1] else 1 if g[0] == g[1] else 2); RD.append(r['round'])
    table('公式投票（第1300〜1682回）', P, Y); P, Y, RD = map(np.array, (P, Y, RD))
    for n in (1, 2, 3):
        h = [(Y[RD == r][np.argsort(-P[RD == r][:, 1])[:n]] == 1).mean() for r in np.unique(RD)]; print(f'  各回で引き分け票の多い順に{n}試合を選ぶ: 当たり {np.mean(h):.1%}（{len(h)}回）')
    c = collections.Counter(collections.Counter(RD[Y == 1]).get(r, 0) for r in np.unique(RD) if (RD == r).sum() == 13); print('  toto13の1回あたりの引き分け数', sorted(c.items()))
if __name__ == '__main__':
    {'europe': europe, 'japan': japan, 'model': model, 'votes': votes}[sys.argv[1]]() if len(sys.argv) > 1 else [f() for f in (europe, japan, model, votes)]
