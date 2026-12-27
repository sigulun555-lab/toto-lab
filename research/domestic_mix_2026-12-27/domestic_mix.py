#!/usr/bin/env python3
"""過去のtotoの国内リーグ戦（J1〜J3）で、今の方式に近い形（単純ポアソン3＋投票7）と、投票の補正・J1オッズを比べる。
Usage: domestic_mix.py <JPN.csv>（football-data.co.uk、オッズは締切値 AvgC）。ポアソンは各週の前までの結果だけで学習（2024年〜、J1〜J3をまとめて1つ）。
投票の補正の係数は第1528回までで決めた固定値なので、第1529回以降だけが独立した検証。"""
import sys, glob, json, re, collections, csv, datetime as dt
from concurrent.futures import ProcessPoolExecutor
import numpy as np
sys.path.insert(0, 'scripts'); import auto_collect as a, auto_research as R
FIX = {'C大阪': 'セレッソ大阪', 'G大阪': 'ガンバ大阪', '川崎F': '川崎フロンターレ', '横浜FM': '横浜F・マリノス', '東京V': '東京ヴェルディ', '札幌': '北海道コンサドーレ札幌', '栃木C': '栃木シティ', '栃木': '栃木SC', '栃木SC': '栃木SC', '大宮': 'RB大宮アルディージャ', '横浜FC': '横浜FC', 'FC東京': 'FC東京', 'YS横浜': 'Y.S.C.C.横浜', 'Y.S.C.C.': 'Y.S.C.C.横浜', '岩手': 'いわてグルージャ盛岡', '滋賀': 'レイラック滋賀FC'}
one = lambda s: {'大宮アルディージャ': 'RB大宮アルディージャ'}.get(a.key(s), a.key(s))
A = [m for f in glob.glob('data/auto/jleague/*.json') for m in json.load(open(f, encoding='utf-8'))['matches'] if m['state'] == 'game-over']
M = [(dt.date.fromisoformat(m['date']), one(m['home']), one(m['away']), *m['score'], m['league'] if '百年' not in m['leagueName'] else 'j1s') for m in A]
full = {t for m in M for t in m[1:3]}
def club(s):
    s = a.key(s); h = [FIX[s]] if s in FIX else [t for t in full if s in t]
    return h[0] if len(h) == 1 else None
O = collections.defaultdict(list)
for r in csv.DictReader(open(sys.argv[1], encoding='utf-8-sig')):
    try: O[dt.datetime.strptime(r['Date'], '%d/%m/%Y').date(), int(r['HG']), int(r['AG'])].append((r['Home'], r['Away'], [1 / float(r['AvgC' + k]) for k in 'HDA']))
    except ValueError: pass
S, miss = [], collections.Counter()
for l in open('data/history/official_votes_results.jsonl', encoding='utf-8'):
    d = json.loads(l); T = [t for t in d['results'] if t and 'home' in t[0]]; seen = set()
    m5 = [t for t in T if len(t) == 5]; ps = [('toto', t) for t in T if len(t) == 13] + (list(zip(('mini toto A組', 'mini toto B組'), m5)) if len(m5) == 2 else [])
    for n, t in ps:
        v = d['votes'].get(n)
        if not v or len(v['counts']) != len(t): continue
        q = re.match(r'(\d+)年(\d+)月(\d+)日', v['at'] or '')
        if not q or int(q[1]) < 2024: continue
        day = dt.date(*map(int, q.groups()))
        for x, c in zip(t, v['counts']):
            h, w = club(x['home']), club(x['away'])
            if (h, w) in seen or not isinstance(x['goals'], list) or min(c) <= 0: continue
            if not h or not w: miss.update(z for z, y in ((x['home'], h), (x['away'], w)) if not y); continue
            z = [m for m in M if m[1:3] == (h, w) and -1 <= (m[0] - day).days <= 4 and list(m[3:5]) == x['goals']]
            if len(z) == 1:
                o = O.get((z[0][0], *z[0][3:5]), []) if z[0][5] == 'j1' else []
                seen.add((h, w)); S.append((d['round'], z[0][5], z[0], np.array(c) / sum(c), np.array(o[0][2]) / sum(o[0][2]) if len(o) == 1 else None))  # 同日同スコアが複数なら使わない
def job(g):
    day, ix = g; tr = [(m[0], m[1], m[2], m[3], m[4], None) for m in M if m[0] < day]
    if len(tr) < 300: return []
    At, De, mh, ma = R.fit(tr, day)
    return [(i, R.outcome(mh * At[S[i][2][1]] * De[S[i][2][2]], ma * At[S[i][2][2]] * De[S[i][2][1]])) for i in ix]
if __name__ == '__main__':
    G = collections.defaultdict(list)
    for i, s in enumerate(S): G[s[2][0] - dt.timedelta(s[2][0].weekday())].append(i)
    with ProcessPoolExecutor(4) as ex: P = dict(z for r in ex.map(job, list(G.items())) for z in r)
    I = sorted(P); P = np.array([P[i] for i in I]); S = [S[i] for i in I]
    V = np.array([s[3] for s in S]); C = np.array([a.vote_fix(v) for v in V]); y = np.array([0 if s[2][3] > s[2][4] else 1 if s[2][3] == s[2][4] else 2 for s in S]); r = np.array([s[0] for s in S]); lg = np.array([s[1] for s in S])
    has = np.array([s[4] is not None for s in S]); OD = np.array([s[4] if s[4] is not None else [1 / 3] * 3 for s in S]); rng = np.random.default_rng(5)
    print('対象', len(S), collections.Counter(lg), '名前なし(国内のみ見る)', [k for k in miss.most_common(60) if len(k[0]) <= 5][:12])
    X = {'今の方式に近い形(計算3+票7)': .3 * P + .7 * V, '投票だけ': V, '計算だけ': P, '計算3+補正票7': .3 * P + .7 * C, '計算5+補正票5': .5 * P + .5 * C, '補正票だけ': C}
    XO = {**X, 'オッズ5+票5(締切値)': .5 * OD + .5 * V, 'オッズだけ(締切値)': OD}
    new = r >= 1529
    for nm, k, Z in (('全部', r > 0, X), ('第1529回以降', new, X), ('J1 第1529回以降', new & (lg == 'j1'), X), ('J2・J3 第1529回以降', new & np.isin(lg, ('j2', 'j3')), X), ('J2・J3 全部', np.isin(lg, ('j2', 'j3')), X), ('J1 オッズあり 全部', has, XO), ('J1 オッズあり 第1529回以降', has & new, XO)):
        if k.sum() < 30: print('==', nm, k.sum(), '少なすぎ'); continue
        u = np.unique(r[k]); B = rng.integers(0, len(u), (3000, len(u))); print('==', nm, k.sum(), '試合', len(u), '回 実際', np.bincount(y[k], minlength=3) / k.sum())
        L = {n: -np.log(v[np.arange(len(y)), y]) for n, v in Z.items()}; b0 = L['今の方式に近い形(計算3+票7)']
        for n, v in L.items():
            e = (b0 - v)[k]; s = np.array([e[r[k] == q].sum() for q in u]); c = np.array([(r[k] == q).sum() for q in u])
            print(f'  {n}: 対数損失 {v[k].mean():.4f} 差 {e.mean():+.4f} {np.percentile(s[B].sum(1) / c[B].sum(1), [2.5, 97.5]).round(4)} 的中 {(Z[n][k].argmax(1) == y[k]).mean():.3f}')
