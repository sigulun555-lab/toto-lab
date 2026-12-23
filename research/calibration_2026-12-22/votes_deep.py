#!/usr/bin/env python3
"""投票補正の頑健性: 年別・リーグ別、J1でのオッズ/単純ポアソンとの比較と組み合わせ、GOAL票の較正、ダブルの選び方、期待値。Usage: <odds dir>"""
import sys, io, csv, json, re, contextlib, datetime as dt, numpy as np
from concurrent.futures import ProcessPoolExecutor
from scipy.optimize import minimize
O = sys.argv[1]; sys.argv = sys.argv[:1]; sys.path[:0] = ['scripts', 'research/calibration_2026-12-22']
with contextlib.redirect_stdout(io.StringIO()): import past_votes as pv
import auto_collect as a, engine_draw_fix as ef
rng = np.random.default_rng(4); A = pv.A; nll = lambda P, y: -np.log(np.clip(P[np.arange(len(y)), y], 1e-9, 1))
AT = {}
for d in pv.R:
    for p, v in d['votes'].items():
        m = re.match(r'(\d{4})年(\d+)月(\d+)日', v['at'] or '')
        if m: AT[d['round']] = dt.date(*map(int, m.groups()))
J1 = {'C大阪': 'Cerezo Osaka', '名古屋': 'Nagoya Grampus', '福岡': 'Avispa Fukuoka', '鹿島': 'Kashima Antlers', '京都': 'Kyoto', 'G大阪': 'Gamba Osaka', '広島': 'Sanfrecce Hiroshima', '柏': 'Kashiwa Reysol', '浦和': 'Urawa Reds', '神戸': 'Vissel Kobe', 'FC東京': 'FC Tokyo', 'F東京': 'FC Tokyo', '札幌': 'Hokkaido Consadole Sapporo', '新潟': 'Albirex Niigata', '川崎F': 'Kawasaki Frontale', '川崎': 'Kawasaki Frontale', '清水': 'Shimizu S-Pulse', '湘南': 'Shonan Bellmare', '岡山': 'Okayama', '東京V': 'Verdy', '横浜FM': 'Yokohama F. Marinos', '横浜M': 'Yokohama F. Marinos', '鳥栖': 'Sagan Tosu', '町田': 'Machida', '磐田': 'Iwata', '横浜FC': 'Yokohama FC', '長崎': 'V-Varen Nagasaki', '千葉': 'Chiba', '水戸': 'Mito'}
def poisson(args):
    sys.argv = ['', O]; import odds_ratings as o; day, tr, te = args; T, n, b = o.newton(tr, day, 0, 240, 4); at = lambda t, k: b[k + T[t]] if t in T else 0.
    out = []
    for i, h, w in te:
        lh = np.exp(b[-2] + b[-1] + at(h, 0) - at(w, n)); la = np.exp(b[-2] + at(w, 0) - at(h, n)); out.append((i, [o.skellam.sf(0, lh, la), o.skellam.pmf(0, lh, la), o.skellam.cdf(-1, lh, la)]))
    return out
def pool(Q, y, tr):  # 対数線形の合成（各予想のべき＋引分・アウェイの定数）。引分・アウェイの定数込み
    def P(b, i): z = sum(w * np.log(q[i]) for w, q in zip(b, Q)) + np.array([0, b[-2], b[-1]]); z = np.exp(z - z.max(1, keepdims=True)); return z / z.sum(1, keepdims=True)
    b = minimize(lambda b: nll(P(b, tr), y[tr]).mean() + .002 * (b[:-2] ** 2).sum(), [1 / len(Q)] * len(Q) + [0, 0]).x; return P(b, slice(None)), b.round(2)
if __name__ == '__main__':
    U = pv.U; T13 = pv.T13
    print('[年別] toto13: 本命の投票/的中、固定係数(1528回まで学習)の利得')
    for yr in range(2021, 2027):
        z = [x for x in T13 if AT.get(x['r']) and AT[x['r']].year == yr]
        if z: V, y = A(z, 'v'), A(z, 'y'); g = nll(V, y) - nll(pv.tr(V, pv.q), y); print(' ', yr, len(z), '投票', V.max(1).mean().round(3), '的中', (V.argmax(1) == y).mean().round(3), '引分 投票/実際', V[:, 1].mean().round(3), (y == 1).mean().round(3), '利得', g.mean().round(4), '(学習に使った年)' if z[-1]['r'] < pv.cut else '')
    cm = a.club_map(); kind = lambda x: 'J1' if all(k in J1 for k in x['k']) else '海外クラブ' if all(k in cm for k in x['k']) else 'その他(J2・代表など)'
    print('[対象別] 後半だけ')
    for nm in ('J1', '海外クラブ', 'その他(J2・代表など)'):
        z = [x for x in U if x['r'] >= pv.cut and kind(x) == nm]; V, y = A(z, 'v'), A(z, 'y'); g = nll(V, y) - nll(pv.tr(V, pv.q), y); print(' ', nm, len(z), '本命 投票', V.max(1).mean().round(3), '的中', (V.argmax(1) == y).mean().round(3), '利得', g.mean().round(4), '±', (1.96 * g.std() / len(g) ** .5).round(4))
    M = []
    for r in csv.DictReader(open(f'{O}/new_JPN.csv', encoding='utf-8-sig')):
        if r['HG'] and r['AvgCH'] and r['League'].strip() == 'J1 League': q = np.array([1 / float(r['AvgC' + k]) for k in 'HDA']); M.append((dt.datetime.strptime(r['Date'], '%d/%m/%Y').date(), r['Home'], r['Away'], int(r['HG']), int(r['AG']), q / q.sum(), None, (0, 0)))
    S = []
    for x in U:
        if kind(x) != 'J1' or x['r'] not in AT: continue
        h, w = (J1[k] for k in x['k']); c = [m for m in M if m[1:3] == (h, w) and -1 <= (m[0] - AT[x['r']]).days <= 6]
        if len(c) == 1 and x['y'] == (0 if c[0][3] > c[0][4] else 1 if c[0][3] == c[0][4] else 2): S.append((x, c[0]))
    S.sort(key=lambda s: s[1][0]); W = {}
    for i, (x, m) in enumerate(S): W.setdefault(m[0] - dt.timedelta(m[0].weekday()), []).append((i, m[1], m[2]))
    with ProcessPoolExecutor(4) as ex: PP = dict(p for r in ex.map(poisson, [(d, [m for m in M if m[0] < d and (d - m[0]).days < 1100], te) for d, te in W.items()]) for p in r)
    V = np.array([x['v'] for x, _ in S]); OD = np.array([m[5] for _, m in S]); PO = np.clip([PP[i] for i in range(len(S))], 1e-6, 1); y = np.array([x['y'] for x, _ in S]); n = len(S); tr = slice(0, n // 2)
    D = {'投票': V, '今の配合(投票7+計算3)': .7 * V + .3 * PO, '単純ポアソン': PO, 'オッズ(締切値)': OD}
    for nm, Q in (('投票を補正', [V]), ('投票+計算を補正', [V, PO]), ('投票+オッズを補正', [V, OD]), ('3つ全部', [V, PO, OD]), ('オッズ+計算', [OD, PO])): D[nm], b = pool(Q, y, tr); print('  係数', nm, b)
    te = slice(n // 2, n); ef.report(f'J1 {S[n // 2][1][0]}以降（係数は前半{n // 2}試合で決定）', [S[i][0]['r'] for i in range(n)][te], y[te], {k: v[te] for k, v in D.items()}, '今の配合(投票7+計算3)', rng)
    # 現行の7:3配合の「投票」部分を補正版に替えた場合
    C = pv.tr(V, pv.q); g = nll(D['今の配合(投票7+計算3)'], y) - nll(.7 * C + .3 * PO, y); s = np.array([x['r'] >= pv.cut for x, _ in S]); print('配合の投票だけ補正に交換: 後半n', s.sum(), '利得', g[s].mean().round(4), '±', (1.96 * g[s].std() / s.sum() ** .5).round(4))
    print('\n[ダブルの選び方] toto13 後半。各回でダブルをk試合。平均的中数')
    by = {}
    for x in T13:
        if x['r'] >= pv.cut: by.setdefault(x['r'], []).append(x)
    by = [z for z in by.values() if len(z) == 13]
    for k in (0, 3, 5):
        for nm, f in (('投票', lambda V: V), ('補正', lambda V: pv.tr(V, pv.q))):
            hit = []; pr = []
            for z in by:
                Pm = f(A(z, 'v')); yy = A(z, 'y'); o = np.argsort(-Pm, 1); s = np.sort(Pm, 1)[:, ::-1]; dbl = set(np.argsort(-((s[:, 0] + s[:, 1]) / s[:, 0]))[:k]); hit.append(sum(yy[i] == o[i, 0] or (i in dbl and yy[i] == o[i, 1]) for i in range(13)))
            print(' ', k, nm, '回', len(by), '平均', np.mean(hit).round(3), '11以上', np.mean(np.array(hit) >= 11).round(3))
    print('\n[割安・割高] 票が集まった割合に対する実際の割合（1より上=割安）。全期間 toto13')
    V, y = A(T13, 'v'), A(T13, 'y'); f = V.ravel(); h = (np.arange(3) == y[:, None]).ravel()
    for p, q in ((0, .1), (.1, .2), (.2, .3), (.3, .4), (.4, .5), (.5, .6), (.6, .7), (.7, .8), (.8, 1)): i = (f >= p) & (f < q); print(f'  {p:.0%}-{q:.0%} n={i.sum()} 投票 {f[i].mean():.3f} 実際 {h[i].mean():.3f} 比 {h[i].mean() / f[i].mean():.2f}')
    G = []
    for d in pv.R:
        for p in ('totoGOAL3',):
            t = [t for t in d['results'] if 'team' in t[0]]
            if p in d['votes'] and len(t) == 1 and len(t[0]) == 6 == len(d['votes'][p]['counts']):
                for m, c in zip(t[0], d['votes'][p]['counts']): G.append((d['round'], np.array(c) / sum(c), min(3, m['goals'] if isinstance(m['goals'], int) else m['goals'][0])))
    V = np.array([g[1] for g in G]); y = np.array([g[2] for g in G]); r = np.array([g[0] for g in G]); print('\n[GOAL3票] 枠', len(G), '投票', V.mean(0).round(3), '実際', (np.bincount(y, minlength=4) / len(y)).round(3))
    P4 = lambda b, V: (lambda z: z / z.sum(1, keepdims=True))(np.exp(b[0] * np.log(V) + np.array([0, *b[1:]]))); s = r < pv.cut; b = minimize(lambda b: nll(P4(b, V[s]), y[s]).mean(), [1, 0, 0, 0]).x; g = nll(V[~s], y[~s]) - nll(P4(b, V[~s]), y[~s]); print('  係数', b.round(3), '後半の利得', g.mean().round(4), '±', (1.96 * g.std() / len(g) ** .5).round(4), 'LL', nll(V[~s], y[~s]).mean().round(4))
