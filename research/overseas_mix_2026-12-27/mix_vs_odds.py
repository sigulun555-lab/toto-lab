#!/usr/bin/env python3
"""過去のtotoに入った海外リーグの試合で、今の方式に相当する形（単純ポアソン3＋公式投票7）と締切前オッズを比べる。
Usage: mix_vs_odds.py <dir>  dir/<シーズン>_<リーグ>.csv = football-data.co.uk。オッズは Avg（締切前）。投票の補正の係数は第1528回までで決めた固定値。"""
import sys, glob, os, json, re, collections, datetime as dt
from concurrent.futures import ProcessPoolExecutor
import numpy as np
sys.path.insert(0, 'scripts'); import auto_collect as a, auto_research as R
D = sys.argv[1]; MORE = {'レスター シティ': 'Leicester', 'サウザンプトン': 'Southampton', 'サウサンプトン': 'Southampton', 'シェフィールド ユナイテッド': 'Sheffield United', 'ウェストハム ユナイテッド': 'West Ham', 'ウルヴァーハンプトン': 'Wolves', 'ウォルヴァーハンプトン': 'Wolves', 'ウルヴァーハンプトン ワンダラーズ': 'Wolves', 'ウォルヴァーハンプトン ワンダラーズ': 'Wolves', 'ルートン タウン': 'Luton', 'バーンリーＦＣ': 'Burnley', 'ヴェルダー ブレーメン': 'Werder Bremen', 'ＶｆＬボーフム': 'Bochum', 'ボーフム': 'Bochum', 'ダルムシュタット': 'Darmstadt', 'ＶｆＬヴォルフスブルク': 'Wolfsburg', 'ヴォルフスブルク': 'Wolfsburg', 'ＦＣザンクトパウリ': 'St Pauli', 'ザンクトパウリ': 'St Pauli', 'ホルシュタイン キール': 'Holstein Kiel', 'ハイデンハイム': 'Heidenheim', 'ヘルタ ベルリン': 'Hertha', 'ワトフォードＦＣ': 'Watford', 'ノリッジ シティ': 'Norwich', 'ビーレフェルト': 'Bielefeld', 'グロイター フュルト': 'Greuther Furth'}
cm = {**a.club_map(), **{a.key(k): v for k, v in MORE.items()}}; M = {l: [] for l in ('E0', 'D1')}
for f in glob.glob(D + '/*.csv'):
    l = os.path.basename(f)[5:-4]
    if l in M: M[l] += R.read_matches(open(f, encoding='utf-8-sig', errors='replace').read())
S = []; miss = collections.Counter()
for line in open('data/history/official_votes_results.jsonl', encoding='utf-8'):
    d = json.loads(line); T = [t for t in d['results'] if t and 'home' in t[0]]; seen = set()
    m5 = [t for t in T if len(t) == 5]; ps = [('toto', t) for t in T if len(t) == 13] + (list(zip(('mini toto A組', 'mini toto B組'), m5)) if len(m5) == 2 else [])
    for n, t in ps:
        v = d['votes'].get(n)
        if not v or len(v['counts']) != len(t): continue
        q = re.match(r'(\d+)年(\d+)月(\d+)日', v['at'] or '')
        if not q: continue
        day = dt.date(*map(int, q.groups()))
        for x, c in zip(t, v['counts']):
            k = (a.key(x['home']), a.key(x['away']))
            if k in seen or not isinstance(x['goals'], list) or min(c) <= 0: continue
            h, w = cm.get(k[0]), cm.get(k[1])
            if not h or not w:
                if re.search('[ァ-ヶ]{3}', x['home']): miss.update(z for z, y in ((x['home'], h), (x['away'], w)) if not y)
                continue
            for l in M:
                z = [m for m in M[l] if m[1:3] == (h, w) and -1 <= (m[0] - day).days <= 4]
                if len(z) == 1 and list(z[0][3:5]) == x['goals']: seen.add(k); S.append((d['round'], l, z[0], np.array(c) / sum(c)))
def job(g):
    l, day, ix = g; A, De, mh, ma = R.fit([m for m in M[l] if m[0] < day and (day - m[0]).days < 1100], day)
    return [(i, R.outcome(mh * A[S[i][2][1]] * De[S[i][2][2]], ma * A[S[i][2][2]] * De[S[i][2][1]])) for i in ix]
if __name__ == '__main__':
    print('対象', len(S), collections.Counter(s[1] for s in S), '回', len({s[0] for s in S}), '年', sorted(collections.Counter(s[2][0].year for s in S).items())); print('名前なし', miss.most_common(12))
    G = collections.defaultdict(list)
    for i, s in enumerate(S): G[s[1], s[2][0] - dt.timedelta(s[2][0].weekday())].append(i)
    with ProcessPoolExecutor(4) as ex: P = dict(z for r in ex.map(job, [(*k, v) for k, v in G.items()]) for z in r)
    P = np.array([P[i] for i in range(len(S))]); V = np.array([s[3] for s in S]); O = np.array([s[2][5][0] for s in S]); C = np.array([a.vote_fix(v) for v in V]); y = np.array([0 if s[2][3] > s[2][4] else 1 if s[2][3] == s[2][4] else 2 for s in S]); r = np.array([s[0] for s in S]); lg = np.array([s[1] for s in S]); rng = np.random.default_rng(9)
    X = {'今の方式(計算3+票7)': .3 * P + .7 * V, '投票だけ': V, '計算だけ': P, '計算3+補正票7': .3 * P + .7 * C, '補正票だけ': C, 'オッズ3+票7': .3 * O + .7 * V, 'オッズ5+票5': .5 * O + .5 * V, 'オッズ7+計算3': .7 * O + .3 * P, 'オッズだけ': O}; L = {k: -np.log(v[np.arange(len(y)), y]) for k, v in X.items()}; b0 = L['今の方式(計算3+票7)']
    for nm, k in (('全部', r > 0), ('プレミア', lg == 'E0'), ('ブンデス', lg == 'D1'), ('第1529回以降', r >= 1529)):
        u = np.unique(r[k]); B = rng.integers(0, len(u), (4000, len(u))); print('==', nm, k.sum(), '試合', len(u), '回')
        for n, v in L.items():
            e = (b0 - v)[k]; s = np.array([e[r[k] == q].sum() for q in u]); c = np.array([(r[k] == q).sum() for q in u]); print(f'  {n}: 対数損失 {v[k].mean():.4f} 今の方式との差 {e.mean():+.4f} {np.percentile(s[B].sum(1) / c[B].sum(1), [2.5, 97.5]).round(4)} 的中 {(X[n][k].argmax(1) == y[k]).mean():.3f}')
