#!/usr/bin/env python3
"""GOAL3の投票の偏り（2点が多め・0点が少なめ）を直すと良くなるか（記録用。本番は変えない）。
結果を見る前に決めた主な判定: 「計算30＋補正票70」対 今の「計算30＋投票70」。補正の係数は、
その回の締切日の7日以上前に締め切った回だけで毎回決める（代表戦なども係数の計算には使う）。
補正票 ∝ 投票^t × exp(b0..b3)。主はt=1（点数ごとの倍率だけ）。補正なしへ縮める罰則つき（仮想の100枠分）。
使い方: python3 research/goal3_vote_bias_2026-12-28/bias.py （要 numpy）"""
import contextlib, datetime as dt, io, json, re, runpy
import numpy as np
with contextlib.redirect_stdout(io.StringIO()):
    g = runpy.run_path('research/goal3_mix_2026-12-28/goal3_mix.py')
rows = sorted(g['rows'], key=lambda r: (r[2], r[1]))
y = np.array([r[5] for r in rows]); M = np.array([r[3] for r in rows]); V = np.array([r[4] for r in rows])
rd = np.array([r[1] for r in rows]); area = np.array([r[0] for r in rows]); day = np.array([r[2].toordinal() for r in rows]); I = np.arange(len(y))

# 係数を決める材料: 投票と結果がそろう全部の枠
TV, Ty, Td = [], [], []
for line in open('data/history/official_votes_results.jsonl'):
    x = json.loads(line); v = x['votes'].get('totoGOAL3'); t = x['results'][-1] if x['results'] else []
    if not v or len(t) != 6 or 'team' not in t[0]: continue
    d = dt.date(*map(int, re.match(r'(\d+)年(\d+)月(\d+)日', v['at']).groups())).toordinal()
    for i in range(6):
        c = np.array(v['counts'][i], float)
        if t[i].get('goals') is None or c.min() <= 0: continue
        TV.append(c / c.sum()); Ty.append(min(3, t[i]['goals'])); Td.append(d)
TV, Ty, Td = map(np.array, (TV, Ty, Td))

def apply(P, b, t=1.0):
    Z = t * np.log(np.clip(P, 1e-6, 1)) + b; Z = np.exp(Z - Z.max(1, keepdims=True)); return Z / Z.sum(1, keepdims=True)
def fit(P, k, temp=False, ridge=100.0):
    """ニュートン法。罰則は ridge/4×(b²+(t-1)²)。"""
    X = np.log(np.clip(P, 1e-6, 1)); Y = np.eye(4)[k]; b, t = np.zeros(4), 1.0; r = ridge / 4
    for _ in range(30):
        Q = apply(P, b, t); xb = (Q * X).sum(1)
        gr = np.append((Q - Y).sum(0) + r * b, ((Q - Y) * X).sum() + r * (t - 1))
        H = np.zeros((5, 5)); H[:4, :4] = np.diag(Q.sum(0)) - Q.T @ Q
        H[:4, 4] = H[4, :4] = (Q * (X - xb[:, None])).sum(0); H[4, 4] = (Q * X * X).sum() - (xb ** 2).sum(); H += r * np.eye(5)
        n = 5 if temp else 4; s = np.linalg.solve(H[:n, :n], gr[:n]); b = b - s[:4]
        if temp: t -= s[4]
        if abs(s).max() < 1e-9: break
    return b, t
def L(P): return -np.log(np.clip(P[I, y], 1e-9, 1))
def ci(d, mask):
    U = np.unique(rd[mask]); S = np.array([d[mask & (rd == u)].sum() for u in U]); N = np.array([(mask & (rd == u)).sum() for u in U])
    k = np.random.default_rng(1).integers(0, len(U), (4000, len(U))); b = S[k].sum(1) / N[k].sum(1)
    return f'{d[mask].mean():+.4f} [{np.percentile(b, 2.5):+.4f}, {np.percentile(b, 97.5):+.4f}]'

now = .3 * M + .7 * V
C, Ct, CB = V.copy(), V.copy(), now.copy(); used = np.zeros(len(y), bool); last = None
for d in np.unique(day):
    p = Td <= d - 7; q = day <= d - 7; m = day == d
    if p.sum() < 200 or q.sum() < 200: continue
    b, _ = fit(TV[p], Ty[p]); bt, t = fit(TV[p], Ty[p], True); bb, _ = fit(now[q], y[q])
    C[m] = apply(V[m], b); Ct[m] = apply(V[m], bt, t); CB[m] = apply(now[m], bb); used |= m; last = (b, bt, t, bb)
cand = {'【主】計算30＋補正票70': .3 * M + .7 * C, '計算50＋補正票50': .5 * M + .5 * C, '計算30＋補正票70（強さtも直す）': .3 * M + .7 * Ct,
        '混ぜたあとで補正': CB, '補正票だけ': C, '計算50＋投票50（補正なし・参考）': .5 * M + .5 * V}
print(f'係数の材料 {len(Ty)}枠、採点 {used.sum()}枠（全{len(y)}枠のうち、過去200枠がたまった後）')
print('材料全体の偏り 0/1/2/3点以上: 投票', TV.mean(0).round(3), '実際', (np.bincount(Ty, minlength=4) / len(Ty)).round(3))
yr = np.array([dt.date.fromordinal(int(d)).year for d in Td])
for u in np.unique(yr):
    k = yr == u; print(f'  {u}年 {k.sum():4d}枠 実際−投票', (np.bincount(Ty[k], minlength=4) / k.sum() - TV[k].mean(0)).round(3))
b, bt, t, bb = last
f = lambda b: np.exp(b - b.mean()).round(3)
print('最後の倍率 補正票', f(b), ' 強さつき', f(bt), 't=%.2f' % t, ' 混ぜたあと', f(bb))
order = np.where(used)[0]; mid = day[order[len(order) // 2]]
G = {'全部': used, '国内': used & (area == '国内'), '海外（英独）': used & (area != '国内'), '前半': used & (day < mid), '後半': used & (day >= mid)}
for n, P in cand.items():
    print(f'\n■ {n}（今との差。プラスが良い）')
    for a, m in G.items():
        print(f'  {a} {m.sum()}枠 {ci(L(now) - L(P), m)}  本命的中 {(now.argmax(1) == y)[m].mean()*100:.1f}→{(P.argmax(1) == y)[m].mean()*100:.1f}%')
print(f'\n主な案で本命が変わる枠: {(cand["【主】計算30＋補正票70"].argmax(1) != now.argmax(1))[used].sum()} / {used.sum()}')
d = (L(now) - L(cand['【主】計算30＋補正票70']))
for k, n in enumerate(['0点', '1点', '2点', '3点以上']): print(f'  実際{n}: {ci(d, used & (y == k))}')
