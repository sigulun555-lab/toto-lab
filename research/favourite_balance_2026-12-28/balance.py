#!/usr/bin/env python3
"""本命への集中を直す配合を探す（J1・プレミア・ブンデスのtoto対象試合）。
Usage: balance.py <JPN.csv> <espn_j1.json> <欧州CSVのフォルダ>   numpy・scipy が必要。生データの取り方は vote_bias_2026-12-27/bias.py と同じ。
結果を見る前に決めたこと: 形は a*オッズ + (1-a-m)*票(平らにする強さg) + m*計算。a=0.5〜1.0、g=そのまま/0.75乗/補正票、m=0/0.1/0.2。
主な判定は「前の期間（〜1528回）で一番良い形を選び、第1529回以降で今の本番（オッズ5+票5）と比べる」。ほかに、毎回それより前の試合だけで選ぶ形（順送り）も見る。区間は回ごとのブートストラップ。"""
import sys, io, contextlib, collections, datetime as dt, multiprocessing as mp
import numpy as np
av = sys.argv[:]
sys.argv = av; src = open('research/vote_bias_2026-12-27/bias.py', encoding='utf-8').read().split("print('\\n(1)")[0]
with contextlib.redirect_stdout(io.StringIO()): exec(src)
# 計算（単純ポアソン。各試合の週より前の結果だけで学習）
JS = [s for s in g['S'] if s[1] in ('j1', 'j1s') and (s[2][0], *s[2][1:3]) in g['OD']]; ES = h['S']; NJ = len(JS)
T = collections.defaultdict(list)
for i, s in enumerate(JS + ES): T['J' if i < NJ else s[1], s[2][0] - dt.timedelta(s[2][0].weekday())].append(i)
def job(z):
    (l, day), ix = z; ALL = JS + ES
    if l == 'J':
        past = [(*m[:5], None) for m in g['M'] if m[0] < day]
        if len(past) < 300: return []  # 学習できる試合が少ない時期は計算を使わない
        A, De, mh, ma = g['R'].fit(past, day, 480, 6)
    else: A, De, mh, ma = h['R'].fit([m for m in h['M'][l] if m[0] < day and (day - m[0]).days < 1100], day)
    return [(i, g['R'].outcome(mh * A[ALL[i][2][1]] * De[ALL[i][2][2]], ma * A[ALL[i][2][2]] * De[ALL[i][2][1]])) for i in ix]
with mp.get_context('fork').Pool(4) as ex: PR = dict(q for o in ex.imap_unordered(job, list(T.items()), chunksize=4) for q in o)
noP = [i for i in range(len(y)) if i not in PR]; P = np.array([PR.get(i, O[i]) for i in range(len(y))], float)  # 計算が無い試合はオッズで代用; P /= P.sum(1, keepdims=True)
fl = {'そのまま': V, '0.75乗': V ** .75 / (V ** .75).sum(1, keepdims=True), '補正票': C}
F = {(a_, g_, m): a_ * O + (1 - a_ - m) * fl[g_] + m * P for a_ in (.5, .6, .7, .8, .9, 1.) for g_ in fl for m in (0, .1, .2) if a_ + m < .999 or (a_ == 1. and m == 0 and g_ == 'そのまま')}
name = lambda k: f'オッズ{k[0]*100:.0f} 票{(1-k[0]-k[2])*100:.0f}({k[1]}) 計算{k[2]*100:.0f}'
B0 = (.5, 'そのまま', 0); base = F[B0]; L = {k: ll(p) for k, p in F.items()}; b = L[B0]; tr, te, al = r < 1529, r >= 1529, r > 0
print('試合', len(y), collections.Counter(lg.tolist()), '試した形', len(F), '計算なし（オッズで代用）', len(noP))
f = V.argmax(1); top = V.max(1); gap = V[n, f] - O[n, f]; act = (y == f).astype(float)
print('\n(1) 票の本命が勝つ確率: 票 / 今の本番 / オッズ7票3 / オッズ / 実際。最後は 本番−実際')
def tab(nm, k):
    q = [x[n, f] for x in (V, base, F[.7, 'そのまま', 0], O)]; print(f'  {nm}: {k.sum()}件 ' + ' / '.join(f'{x[k].mean():.1%}' for x in q) + f' / {act[k].mean():.1%}  {boot(q[1] - act, k)}  オッズ7票3−実際 {boot(q[2] - act, k)}')
tab('全部', al)
for lo, hi in ((0, .5), (.5, .6), (.6, .7), (.7, .8), (.8, 1.01)): tab(f'票{lo:.0%}〜{min(hi,1):.0%}', (top >= lo) & (top < hi))
tab('ホーム本命', f == 0); tab('アウェイ本命', f == 2)
for lo, hi in ((-1, 0), (0, .1), (.1, .2), (.2, 1)): tab(f'票−オッズ {lo*100:.0f}〜{hi*100:.0f}ポイント', (gap >= lo) & (gap < hi))
for l in ('J1', 'E0', 'D1'): tab(l, lg == l)
q = lambda k: np.bincount(y[k], minlength=3) / k.sum(); print('  引き分け 本番', base[:, 1].mean().round(3), 'オッズ7票3', F[.7, 'そのまま', 0][:, 1].mean().round(3), 'オッズ', O[:, 1].mean().round(3), '実際', q(al)[1].round(3))
print('\n(2) 前の期間で選んで後の期間で確かめる（差は本番との差、プラスが改善）')
def pick(k): return min(F, key=lambda z: L[z][k].mean())
def show(k_, k): return f'{boot(b - L[k_], k)} 的中 {(F[k_].argmax(1) == y)[k].mean():.1%}（本番 {(base.argmax(1) == y)[k].mean():.1%}）'
for nm, s, t in (('〜1528回で選び1529回〜で確認（主な判定）', tr, te), ('逆: 1529回〜で選び〜1528回で確認', te, tr)):
    z = pick(s); print(f'  {nm}: 選んだ形 {name(z)} {show(z, t)} {t.sum()}試合'); z = min((x for x in F if x[1] == 'そのまま' and x[2] == 0), key=lambda z: L[z][s].mean()); print(f'     オッズと票の割合だけなら {name(z)} {show(z, t)}')
u = np.unique(r); wf = np.full(len(y), np.nan); ch = collections.Counter(); wf1 = wf.copy()
for q_ in u:
    p_ = r < q_; k = r == q_
    if p_.sum() < 300: continue
    z = pick(p_); ch[name(z)] += k.sum(); wf[k] = L[z][k]; z = min((x for x in F if x[1] == 'そのまま' and x[2] == 0), key=lambda z: L[z][p_].mean()); wf1[k] = L[z][k]
k = ~np.isnan(wf); print('  順送り 全部の形から:', boot(b - np.nan_to_num(wf), k), k.sum(), '試合', ch.most_common(3)); print('  順送り 割合だけ:', boot(b - np.nan_to_num(wf1), k))
print('\n(3) 主な形の比較  全期間 / 〜1528回 / 1529回〜 / J1 / 欧州')
for z in [(a_, 'そのまま', 0) for a_ in (.6, .7, .8, .9, 1.)] + [(.5, '0.75乗', 0), (.7, '0.75乗', 0), (.5, '補正票', 0), (.7, '補正票', 0), (.8, '補正票', 0), (.7, 'そのまま', .1), (.6, 'そのまま', .2), (.8, 'そのまま', .1), (.8, 'そのまま', .2) if (.8, 'そのまま', .2) in F else (.7, 'そのまま', .2)]:
    print(f'  {name(z)}: ' + ' / '.join(boot(b - L[z], k) for k in (al, tr, te, lg == 'J1', lg != 'J1')) + f' 的中 {(F[z].argmax(1) == y).mean():.1%} 本命の強すぎ {(F[z][n, f] - act).mean():+.1%}')
print('  本番の的中', f'{(base.argmax(1) == y).mean():.1%}', '本命の変わる試合（オッズ7票3）', (F[.7, 'そのまま', 0].argmax(1) != base.argmax(1)).sum())
print('  全期間の上位5:', [(name(z), round((b - L[z]).mean(), 4)) for z in sorted(F, key=lambda z: L[z].mean())[:5]])
W = np.linspace(.3, 1, 36); LW = np.array([ll(w * O + (1 - w) * V) for w in W]); ix = np.unique(r, return_inverse=True)[1]; SS = np.array([np.bincount(ix, x) for x in LW]); BB = rng.integers(0, SS.shape[1], (3000, SS.shape[1])); m = SS[:, BB].sum(2); w = W[m.argmin(0)]
print('  割合だけの最適なオッズの重み', W[LW.mean(1).argmin()].round(2), '区間', np.percentile(w, [2.5, 97.5]).round(2), '| 0.5以下が最適になる割合', (w <= .5).mean().round(3))
for nm, d in (('オッズ7票3 vs オッズ5補正票5', L[.5, '補正票', 0] - L[.7, 'そのまま', 0]), ('オッズ7票3 vs オッズだけ', L[1., 'そのまま', 0] - L[.7, 'そのまま', 0]), ('オッズ8票2 vs オッズ7票3', L[.7, 'そのまま', 0] - L[.8, 'そのまま', 0])): print('  ', nm, boot(d, al))
