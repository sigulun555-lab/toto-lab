#!/usr/bin/env python3
"""J2・J3百年構想リーグ400試合を学習に足すと良くなるか。2026-27シーズン（2026年8月〜）のJ1〜J3を、各週の前までの結果だけで予想して比べる。
主な判定は「J2・J3の計算だけの対数損失」（先に決めた）。差は 今の方式 − 足した方式 なので、プラスなら改善。区間は週ごとのブートストラップ。"""
import sys, glob, json, re, collections, datetime as dt
from concurrent.futures import ProcessPoolExecutor
import numpy as np
sys.path.insert(0, 'scripts'); import auto_collect as a, auto_research as R, domestic_model as d
def rows(ms): return [(m['day'], m['home'], m['away'], *m['score'], None, m['league'], m['section']) for m in ms if m['state'] == 'game-over' and None not in m['score']]
BASE = [m for m in rows(d.load()) if m[6] != 'j2j3']  # load() は12/27から400試合も含むので、ここで外す
EX = rows([{**m, 'day': dt.date.fromisoformat(m['date']), 'home': d.one(m['home']), 'away': d.one(m['away'])} for f in sorted(glob.glob('data/history/j2j3_100y/*.json')) for m in json.load(open(f, encoding='utf-8'))['matches']])
SETS = {'今': BASE, '足す': BASE + EX, '足す(順位決定戦を除く)': BASE + [m for m in EX if 'プレーオフ' not in m[7]]}
TEST = [m for m in BASE if m[0] >= dt.date(2026, 8, 1)]
def job(z):
    n, w = z; tr = [m[:6] for m in SETS[n] if m[0] < w]; A, D, mh, ma = R.fit(tr, w)
    return n, [(m, R.outcome(mh * A[m[1]] * D[m[2]], ma * A[m[2]] * D[m[1]])) for m in TEST if w <= m[0] < w + dt.timedelta(7)]
def votes():
    T = {m[k] for m in BASE for k in (1, 2)}; out = {}
    for l in open('data/history/official_votes_results.jsonl', encoding='utf-8'):
        r = json.loads(l); ts = [t for t in r['results'] if t and 'home' in t[0]]; m5 = [t for t in ts if len(t) == 5]
        for n, t in [('toto', t) for t in ts if len(t) == 13] + (list(zip(('mini toto A組', 'mini toto B組'), m5)) if len(m5) == 2 else []):
            v = r['votes'].get(n); q = re.match(r'(\d+)年(\d+)月(\d+)日', (v or {}).get('at') or '')
            if not q or len(v['counts']) != len(t): continue
            day = dt.date(*map(int, q.groups()))
            for x, c in zip(t, v['counts']):
                k = d.club(x['home'], T), d.club(x['away'], T)
                for m in TEST:
                    if m[1:3] == k and -1 <= (m[0] - day).days <= 4 and list(m[3:5]) == x['goals'] and min(c) > 0: out.setdefault(m, np.array(c) / sum(c))
    return out
if __name__ == '__main__':
    W = sorted({m[0] - dt.timedelta(m[0].weekday()) for m in TEST}); P = collections.defaultdict(dict)
    with ProcessPoolExecutor(4) as ex:
        for n, r in ex.map(job, [(n, w) for w in W for n in SETS]): P[n].update(r)
    V = votes(); rng = np.random.default_rng(5); y = {m: 0 if m[3] > m[4] else 1 if m[3] == m[4] else 2 for m in TEST}
    print('追加', len(EX), '検証', len(TEST), collections.Counter(m[6] for m in TEST), '投票あり', len(V), TEST[0][0], '〜', max(m[0] for m in TEST))
    def show(nm, ms, f):
        wk = np.array([(m[0] - W[0]).days // 7 for m in ms]); u = np.unique(wk); B = rng.integers(0, len(u), (4000, len(u))); print('==', nm, len(ms))
        L = {n: np.array([-np.log(f(n, m)[y[m]]) for m in ms]) for n in SETS}
        for n in SETS:
            e = L['今'] - L[n]; s = np.array([e[wk == k].sum() for k in u]); c = np.array([(wk == k).sum() for k in u])
            print(f'  {n}: 対数損失 {L[n].mean():.4f} 差 {e.mean():+.4f} {np.percentile(s[B].sum(1) / c[B].sum(1), [2.5, 97.5]).round(4)} 的中 {np.mean([np.argmax(f(n, m)) == y[m] for m in ms]):.3f}')
    p = lambda n, m: np.array(P[n][m]); mid = sorted(TEST)[len(TEST) // 2][0]
    for nm, k in (('J2・J3（主な判定）', lambda m: m[6] != 'j1'), ('J2', lambda m: m[6] == 'j2'), ('J3', lambda m: m[6] == 'j3'), ('J1', lambda m: m[6] == 'j1'), (f'J2・J3 前半(〜{mid})', lambda m: m[6] != 'j1' and m[0] < mid), ('J2・J3 後半', lambda m: m[6] != 'j1' and m[0] >= mid)):
        show('計算だけ ' + nm, [m for m in TEST if k(m)], p)
    J = [m for m in V if m[6] != 'j1']
    if len(J) >= 20: show('本番の配合(計算3+票7) J2・J3 totoの試合', J, lambda n, m: .3 * p(n, m) + .7 * V[m])
    else: print('totoのJ2・J3で投票あり', len(J), '少ない')
