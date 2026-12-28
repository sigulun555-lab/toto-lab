"""CL・FA杯のGOAL3: 締切前オッズから出した得点 対 本番の計算（記録用）。
見る前に決めた主な判定: 投票なしで「オッズだけ」対「計算だけ」（各チームの0/1/2/3点以上の対数損失、90分）。CLは本番と同じデータで予想できる2026年1月〜、FA杯は1・2部同士（2022年〜）。"""
import sys
import numpy as np
sys.path.insert(0, 'scripts')
import odds_goals as og, domestic_model as dom
def lam(r):
    """各社の勝敗オッズの平均（r['odds']）と、各社の合計点の平均から。"""
    t = [og.total(p, l) for l, p in r['tot'].values()]; t = sum(t) / len(t)
    lo, hi = .02, .98; d0 = r['odds'][0] - r['odds'][2]
    for _ in range(40):
        s = (lo + hi) / 2; h, a = og.pois(t * s), og.pois(t * (1 - s))
        d = sum(x * y * ((i > j) - (i < j)) for i, x in enumerate(h) for j, y in enumerate(a)); lo, hi = (s, hi) if d < d0 else (lo, s)
    return t * s, t * (1 - s)
B = lambda l: np.array(dom.buckets(l))
def loss(P, y): return -np.log(np.clip(P[np.arange(len(y)), y], 1e-9, 1))
def ci(d, g):
    u, k = np.unique(g, return_inverse=True); S, N = np.bincount(k, d), np.bincount(k); j = np.random.default_rng(1).integers(0, len(u), (4000, len(u)))
    return f'{d.mean():+.4f} [%+.4f, %+.4f]' % tuple(np.percentile(S[j].sum(1) / N[j].sum(1), [2.5, 97.5]))
def rep(name, K):
    """K = [(試合, 計算の平均得点2つ)]"""
    if len(K) < 10: return
    y = np.array([min(3, g) for r, _ in K for g in r['s90']]); g = np.array([str(r['t'].date()) for r, _ in K for _ in 'ha'])
    lo = np.array([x for r, _ in K for x in lam(r)]); lm = np.array([x for _, l in K for x in l]); M, O = np.array([B(x) for x in lm]), np.array([B(x) for x in lo])
    act = np.array([x for r, _ in K for x in r['s90']]); L = loss(M, y); hit = lambda P: f'{(P.argmax(1) == y).mean() * 100:.1f}%'
    print(f'■ {name} {len(K)}試合 {len(y)}枠  計算の損失 {L.mean():.4f} 的中 {hit(M)}  平均得点 計算{lm.mean():.2f} オッズ{lo.mean():.2f} 実際{act.mean():.2f}')
    for n, P in (('オッズだけ', O), ('オッズ5＋計算5', .5 * O + .5 * M)): print(f'  {n}: {ci(L - loss(P, y), g)} 的中 {hit(P)}')
    fav = np.array([l[i] == max(l) and max(l) > 1.6 * min(l) for _, l in K for i in (0, 1)])
    if fav.sum() > 9: print(f'  計算で差が大きい試合の強いほう {fav.sum()}枠: 平均得点 計算{lm[fav].mean():.2f} オッズ{lo[fav].mean():.2f} 実際{act[fav].mean():.2f}')
