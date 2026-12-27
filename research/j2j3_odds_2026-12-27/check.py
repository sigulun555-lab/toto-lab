#!/usr/bin/env python3
"""J2・J3のオッズと、投票の偏りの補正を、過去のtotoの試合で比べる。計算は百年構想400試合を足した今の本番（domestic_model）と同じもの。
Usage: check.py <odds.json>  [[リーグ, 'December 13, 2026', ホーム, アウェイ, [1, X, 2]], ...]（FootyStatsの今季の一覧。生データは再配布しない）
主な判定（先に決めた）: totoのJ2・J3で「オッズ5+票5」対「計算3+票7」。差はプラスなら改善、区間は回ごと（計算だけの表は週ごと）のブートストラップ。"""
import sys, json, re, collections, datetime as dt
from concurrent.futures import ProcessPoolExecutor
import numpy as np
sys.path.insert(0, 'scripts'); import auto_collect as a, auto_research as R, domestic_model as d
EN = dict(x.split('=') for x in '''Albirex Niigata=アルビレックス新潟|Biwako Shiga=レイラック滋賀FC|Blaublitz Akita=ブラウブリッツ秋田|Consadole Sapporo=北海道コンサドーレ札幌|Ehime=愛媛FC|Fujieda MYFC=藤枝MYFC|Fukushima United=福島ユナイテッドFC|Gainare Tottori=ガイナーレ鳥取|Gifu=FC岐阜|Giravanz Kitakyushu=ギラヴァンツ北九州|Imabari=FC今治|Iwaki=いわきFC|Jubilo Iwata=ジュビロ磐田|Kagoshima United=鹿児島ユナイテッドFC|Kamatamare Sanuki=カマタマーレ讃岐|Kataller Toyama=カターレ富山|Kochi United=高知ユナイテッドSC|Matsumoto Yamaga=松本山雅FC|Montedio Yamagata=モンテディオ山形|Nara Club=奈良クラブ|Oita Trinita=大分トリニータ|Omiya Ardija=RB大宮アルディージャ|Osaka=FC大阪|Parceiro Nagano=AC長野パルセイロ|Renofa Yamaguchi=レノファ山口FC|Roasso Kumamoto=ロアッソ熊本|Ryūkyū=FC琉球|Sagamihara=SC相模原|Sagan Tosu=サガン鳥栖|Shonan Bellmare=湘南ベルマーレ|Tegevajaro Miyazaki=テゲバジャーロ宮崎|ThespaKusatsu Gunma=ザスパ群馬|Tochigi=栃木SC|Tochigi City=栃木シティ|Tokushima Vortis=徳島ヴォルティス|Vanraure Hachinohe=ヴァンラーレ八戸|Vegalta Sendai=ベガルタ仙台|Ventforet Kofu=ヴァンフォーレ甲府|Yokohama=横浜FC|Zweigen Kanazawa=ツエーゲン金沢'''.split('|'))
M = [(m['day'], m['home'], m['away'], *m['score'], m['league']) for m in d.load() if m['state'] == 'game-over' and None not in m['score']]
T = {m[k] for m in M for k in (1, 2)}
LG = ('j2', 'j3')
def odds():
    out, bad = {}, []
    for lg, day, h, w, o in json.load(open(sys.argv[1], encoding='utf-8')):
        q = dt.datetime.strptime(day, '%B %d, %Y').date()
        z = [m for m in M if m[1:3] == (EN[h], EN[w]) and m[5] == lg and abs((m[0] - q).days) <= 1]
        if len(z) == 1: p = 1 / np.array(o); out[z[0]] = p / p.sum()
        else: bad.append((day, h, w))
    return out, bad
def votes():
    out = {}
    for l in open('data/history/official_votes_results.jsonl', encoding='utf-8'):
        r = json.loads(l); ts = [t for t in r['results'] if t and 'home' in t[0]]; m5 = [t for t in ts if len(t) == 5]
        for n, t in [('toto', t) for t in ts if len(t) == 13] + (list(zip(('mini toto A組', 'mini toto B組'), m5)) if len(m5) == 2 else []):
            v = r['votes'].get(n); q = re.match(r'(\d+)年(\d+)月(\d+)日', (v or {}).get('at') or '')
            if not q or int(q[1]) < 2024 or len(v['counts']) != len(t): continue
            day = dt.date(*map(int, q.groups()))
            for x, c in zip(t, v['counts']):
                k = d.club(x['home'], T), d.club(x['away'], T)
                if None in k or min(c) <= 0: continue
                for m in M:
                    if m[1:3] == k and -1 <= (m[0] - day).days <= 4 and list(m[3:5]) == x['goals']: out.setdefault(m, (r['round'], np.array(c) / sum(c)))
    return out
def job(z):
    w, ms = z; tr = [(*m[:5], None) for m in M if m[0] < w]
    if len(tr) < 300: return []
    A, D, mh, ma = R.fit(tr, w); return [(m, np.array(R.outcome(mh * A[m[1]] * D[m[2]], ma * A[m[2]] * D[m[1]]))) for m in ms]
if __name__ == '__main__':
    O, bad = odds(); V = votes(); G = collections.defaultdict(list); rng = np.random.default_rng(5)
    for m in set(O) | set(V): G[m[0] - dt.timedelta(m[0].weekday())].append(m)
    with ProcessPoolExecutor(4) as ex: P = dict(z for r in ex.map(job, G.items()) for z in r)
    y = {m: 0 if m[3] > m[4] else 1 if m[3] == m[4] else 2 for m in P}; C = {m: np.array(a.vote_fix(v[1])) for m, v in V.items()}
    print('オッズ', len(O), '照合できず', bad, '投票あり', len(V))
    def show(nm, ms, X, wk=False):
        ms = sorted(ms); g = np.array([m[0].toordinal() // 7 if wk else V[m][0] for m in ms]); u = np.unique(g); B = rng.integers(0, len(u), (4000, len(u))); print('==', nm, len(ms), '試合', len(u), '週' if wk else '回')
        L = [np.array([-np.log(f(m)[y[m]]) for m in ms]) for f in X.values()]; c = np.array([(g == k).sum() for k in u])
        for (n, f), l in zip(X.items(), L):
            e = L[0] - l; s = np.array([e[g == k].sum() for k in u])
            print(f'  {n}: 対数損失 {l.mean():.4f} 差 {e.mean():+.4f} {np.percentile(s[B].sum(1) / c[B].sum(1), [2.5, 97.5]).round(4)} 的中 {np.mean([f(m).argmax() == y[m] for m in ms]):.3f}')
    v, o, p, c = (lambda m: V[m][1]), (lambda m: O[m]), (lambda m: P[m]), (lambda m: C[m])
    K = {'計算だけ': p, 'オッズだけ': o, 'オッズ5+計算5': lambda m: .5 * o(m) + .5 * p(m), 'オッズ7+計算3': lambda m: .7 * o(m) + .3 * p(m)}
    for nm, ls in (('J2・J3', LG), ('J2', ('j2',)), ('J3', ('j3',))): show(nm + ' 投票なしの比較', [m for m in O if m in P and m[5] in ls], K, True)
    N = {'今の配合(計算3+票7)': lambda m: .3 * p(m) + .7 * v(m), '計算3+補正票7': lambda m: .3 * p(m) + .7 * c(m), '票だけ': v, '補正票だけ': c}
    Q = {**N, 'オッズ5+票5（主な判定）': lambda m: .5 * o(m) + .5 * v(m), 'オッズ5+補正票5': lambda m: .5 * o(m) + .5 * c(m), 'オッズだけ': o, 'オッズ4+計算2+補正票4': lambda m: .4 * o(m) + .2 * p(m) + .4 * c(m)}
    B_ = [m for m in V if m in P]
    show('totoのJ2・J3 今季・オッズあり', [m for m in B_ if m in O and m[5] in LG], Q)
    show('totoのJ2・J3 2024年〜 全部', [m for m in B_ if m[5] in LG], N); show('totoのJ2・J3 第1529回〜（補正の係数を決めた後）', [m for m in B_ if m[5] in LG and V[m][0] >= 1529], N)
    show('totoの国内全部 第1529回〜', [m for m in B_ if V[m][0] >= 1529], N)
