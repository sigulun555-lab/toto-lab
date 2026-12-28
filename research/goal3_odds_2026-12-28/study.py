#!/usr/bin/env python3
"""GOAL3: 締切前オッズから出した各チームの得点は、自前の計算より良いか（記録用。本番は変えない）。
オッズ→得点: 「勝ち−負け」の差と「合計2.5点より多い」の確率に合う、独立ポアソンの2つの平均得点を逆算する（引き分けは合わせない）。
見る前に決めた主な判定: 海外のtoto GOAL3で「オッズ60＋投票40」対 今の本番「計算60＋投票40」。
副: (A) 投票なしのプレミア・ブンデス全試合で、オッズだけ対 計算だけ。(B) 国内J1は合計点のオッズが無いので、差はオッズ・合計は計算（締切値の参考）。
使い方: python3 research/goal3_odds_2026-12-28/study.py （要 numpy）"""
import concurrent.futures as cf, contextlib, csv, datetime as dt, io, math, sys
import numpy as np
sys.path.insert(0, 'scripts')
import auto_collect as a, auto_research as R

G = np.arange(13); F = np.array([math.factorial(g) for g in G], float)
def pois(l): return np.exp(-l) * l ** G / F
def stats(lh, la):
    J = np.outer(pois(lh), pois(la)); s = np.add.outer(G, G)
    return np.tril(J, -1).sum() - np.triu(J, 1).sum(), J[s > 2.5].sum()
def total_from_over(po):
    lo, hi = .3, 9.
    for _ in range(50):
        t = (lo + hi) / 2; u = math.exp(-t) * (1 + t + t * t / 2); lo, hi = (t, hi) if 1 - u < po else (lo, t)
    return t  # 独立ポアソンの合計もポアソンなので、合計は差と関係なく決まる
def implied(pr, t):
    """pr=勝分負の確率、t=合計の平均。差が合う配分を二分探索。"""
    lo, hi = .02, .98
    for _ in range(40):
        s = (lo + hi) / 2; lo, hi = (s, hi) if stats(t * s, t * (1 - s))[0] < pr[0] - pr[2] else (lo, s)
    return t * s, t * (1 - s)
def bucket(l):
    p = [math.exp(-l) * l ** g / math.factorial(g) for g in range(3)]; return p + [1 - sum(p)]
def norm(o): s = sum(1 / x for x in o); return [1 / x / s for x in o]
def num(r, ks):
    try: v = [float(r[k]) for k in ks]
    except (KeyError, ValueError, TypeError): return None
    return v if min(v) > 1 else None

def league(lg):
    ms, O = [], {}
    for s in R.SEASONS:
        for r in csv.DictReader(io.StringIO(a.get(f'https://www.football-data.co.uk/mmz4281/{s}/{lg}.csv').lstrip('\ufeff'))):
            try: d = dt.datetime.strptime(r['Date'], '%d/%m/%Y' if len(r['Date']) == 10 else '%d/%m/%y').date(); g = int(r['FTHG']), int(r['FTAG'])
            except (KeyError, ValueError, TypeError): continue
            ms.append((d, r['HomeTeam'], r['AwayTeam'], *g, None))
            w, u = num(r, ('AvgH', 'AvgD', 'AvgA')), num(r, ('Avg>2.5', 'Avg<2.5'))
            if w and u: O[d, r['HomeTeam'], r['AwayTeam']] = implied(norm(w), total_from_over(norm(u)[0]))
    out, C = [], {}
    for m in ms:
        if m[0] < dt.date(2020, 8, 1) or m[:3] not in O: continue
        wk = m[0] - dt.timedelta(days=m[0].weekday())
        if wk not in C:
            tr = [x for x in ms if x[0] < wk]; C[wk] = (R.fit(tr, wk), {t for x in tr for t in x[1:3]})
        (A, D, mh, ma), known = C[wk]
        if m[1] not in known or m[2] not in known: continue
        for i, lm in enumerate((mh * A[m[1]] * D[m[2]], ma * A[m[2]] * D[m[1]])):
            out.append((lg, wk.toordinal(), min(3, m[3 + i]), lm, O[m[:3]][i], m[3 + i], m[0].year))
    return out, O

def ci(d, grp):
    U, k = np.unique(grp, return_inverse=True); S = np.bincount(k, d); N = np.bincount(k)
    j = np.random.default_rng(1).integers(0, len(U), (4000, len(U))); b = S[j].sum(1) / N[j].sum(1)
    return f'{d.mean():+.4f} [{np.percentile(b, 2.5):+.4f}, {np.percentile(b, 97.5):+.4f}]'
def L(P, y): return -np.log(np.clip(P[np.arange(len(y)), y], 1e-9, 1))

def toto():
    src = open('research/goal3_mix_2026-12-28/goal3_mix.py').read().split('\nW = ')[0]
    s2 = src.replace("lam, t[2 * k + i]['goals']))", "lam, t[2 * k + i]['goals'], home, away, key, i, mh * A[home] * De[away] + ma * A[away] * De[home]))"); assert s2 != src
    g = {'__name__': 'x'}; exec(compile(s2, 'goal3_mix', 'exec'), g); return g['rows']

if __name__ == '__main__':
    with cf.ProcessPoolExecutor(3) as ex:
        f = {lg: ex.submit(league, lg) for lg in ('E0', 'D1')}; ft = ex.submit(toto)
        A_, O = [], {}
        for lg in f: o, q = f[lg].result(); A_ += o; O[lg] = q
        rows = ft.result()
    print('■ (A) 投票なし。オッズだけ 対 計算だけ（プラスはオッズが良い）')
    def showA(n, r):
        y = np.array([x[2] for x in r]); M = np.array([bucket(x[3]) for x in r]); Q = np.array([bucket(x[4]) for x in r]); g = np.array([x[1] for x in r])
        print(f'{n} {len(r)}枠  損失 計算{L(M, y).mean():.4f} オッズ{L(Q, y).mean():.4f}  差 {ci(L(M, y) - L(Q, y), g)}  的中 {(M.argmax(1) == y).mean()*100:.1f}→{(Q.argmax(1) == y).mean()*100:.1f}%  平均得点 計算{np.mean([x[3] for x in r]):.2f} オッズ{np.mean([x[4] for x in r]):.2f} 実際{np.mean([x[5] for x in r]):.2f}')
    showA('全部', A_)
    for lg, n in (('E0', 'プレミア'), ('D1', 'ブンデス')): showA(n, [x for x in A_ if x[0] == lg])
    for u in sorted({x[6] for x in A_}): showA(f'  {u}年', [x for x in A_ if x[6] == u])
    r = A_; y = np.array([x[2] for x in r]); Q = np.array([bucket(x[4]) for x in r])
    print('オッズの確率', Q.mean(0).round(3), '実際', (np.bincount(y, minlength=4) / len(y)).round(3))

    # toto
    def near(tab, d, h, aw):
        c = [k for k in tab if k[1] == h and k[2] == aw and 0 <= (k[0] - d).days <= 5]; return tab[c[0]] if len(c) == 1 else None
    T = [(x, near(O[x[10]], x[2], x[8], x[9])) for x in rows if x[10] in O]
    print(f'\n■ 主な判定: 海外のGOAL3 {len(T)}枠のうちオッズあり {sum(o is not None for _, o in T)}枠（プラスが良い）')
    def showT(n, T):
        T = [(x, o) for x, o in T if o]; y = np.array([x[5] for x, _ in T]); M = np.array([x[3] for x, _ in T]); V = np.array([x[4] for x, _ in T]); g = np.array([x[1] for x, _ in T])
        Q = np.array([bucket(o[x[11]]) for x, o in T]); w0 = .6 if n.startswith('海外') else .5; base = w0 * M + (1 - w0) * V
        print(f'{n} {len(y)}枠 今の本番の損失 {L(base, y).mean():.4f} 本命的中 {(base.argmax(1) == y).mean()*100:.1f}%  平均得点 計算{np.mean([x[6] for x,_ in T]):.2f} オッズ{np.mean([o[x[11]] for x,o in T]):.2f} 実際{np.mean([x[7] for x,_ in T]):.2f}')
        for k, P in [(f'オッズ{w}＋投票{100-w}', w / 100 * Q + (1 - w / 100) * V) for w in (50, 60, 70, 80, 90, 100)] + [('従来 計算30＋投票70', .3 * M + .7 * V)]:
            print(f'  {k}: {ci(L(base, y) - L(P, y), g)}  本命的中 {(P.argmax(1) == y).mean()*100:.1f}%')
    showT('海外', T); n = sorted(x[2] for x, _ in T)[len(T) // 2]
    showT('海外 前半', [t for t in T if t[0][2] < n]); showT('海外 後半', [t for t in T if t[0][2] >= n])

    # 国内J1（締切値の参考）
    import json
    sys.path.insert(0, 'research/domestic_final_2026-12-27')
    EN = {}
    J1 = list(csv.DictReader(io.StringIO(a.get('https://www.football-data.co.uk/new/JPN.csv').lstrip('\ufeff'))))
    JR = [x for x in rows if x[10] == 'J']
    import domestic_model as D
    # 日付とスコアでチーム名を対応させる（名簿を手で書かない）: 同じ日・同じスコアが一番多く重なる相手を選ぶ
    off = [m for m in D.load('data/auto') if m['state'] == 'game-over' and None not in m['score']]
    cnt = {}; by = {}
    for m in off: by.setdefault((m['day'], tuple(m['score'])), []).append(m)
    J1p = []
    for r in J1:
        try: d = dt.datetime.strptime(r['Date'], '%d/%m/%Y').date(); g = (int(r['HG']), int(r['AG']))
        except (ValueError, TypeError): continue
        w = num(r, ('AvgCH', 'AvgCD', 'AvgCA'))
        for dd in (d, d + dt.timedelta(days=1), d - dt.timedelta(days=1)):
            for m in by.get((dd, g), []):
                for e, j in ((r['Home'], m['home']), (r['Away'], m['away'])): cnt.setdefault(e, {}); cnt[e][j] = cnt[e].get(j, 0) + 1
        if w: J1p.append((d, r['Home'], r['Away'], norm(w)))
    name = {e: max(c, key=c.get) for e, c in cnt.items()}
    dup = [j for j in name.values() if list(name.values()).count(j) > 1]; print('\nJ1の名前の対応の重なり（あれば外す）:', sorted(set(dup)))
    tab = {}
    for d, h, aw, p in J1p:
        if h in name and aw in name and name[h] not in dup and name[aw] not in dup: tab[d, name[h], name[aw]] = p
    def nj(x):
        c = [k for k in tab if k[1] == x[8] and k[2] == x[9] and -1 <= (k[0] - x[2]).days <= 5]
        return implied(tab[c[0]], x[12]) if len(c) == 1 else None
    TJ = [(x, nj(x)) for x in JR]
    print(f'■ (B) 国内 {len(TJ)}枠のうちJ1オッズあり {sum(o is not None for _, o in TJ)}枠（締切値。合計点は計算のまま）')
    showT('国内J1', TJ)
