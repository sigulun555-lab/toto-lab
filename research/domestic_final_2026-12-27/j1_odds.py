#!/usr/bin/env python3
"""J1（2024年〜、百年構想リーグを含む）で、発売時・締切のオッズと、投票・計算の組み合わせを比べる。日付とチーム名で照合し、試合を除かない。
Usage: j1_odds.py <JPN.csv> <espn_j1.json>"""
import sys, json, collections, datetime as dt
src = open('research/domestic_final_2026-12-27/combos.py').read().rsplit("if __name__ == '__main__':", 1)[0]; exec(src)
EJ = json.load(open(sys.argv[2]))
def jd(e): return (dt.datetime.fromisoformat(e['ko'].replace('Z', '+00:00')) + dt.timedelta(hours=9)).date()
# 名前の対応は、同じ日・同じスコアになった回数が一番多い相手で決める
vote = collections.defaultdict(collections.Counter); Md = collections.defaultdict(list)
for m in M:
    if m[5] in ('j1', 'j1s'): Md[m[0], m[3], m[4]].append(m)
for e in EJ:
    for m in Md.get((jd(e), *e['g']), []): vote[e['home']][m[1]] += 1; vote[e['away']][m[2]] += 1
NM = {k: v.most_common(1)[0][0] for k, v in vote.items()}
assert len(set(NM.values())) == len(NM), 'チーム名の対応が重なった'
def av(e, k):
    c = set(e['o'].get('open', {})) & set(e['o'].get('close', {}))
    if not c: return None
    p = np.mean([e['o'][k][n] for n in c], 0); return p / p.sum()
OD = {(jd(e), NM[e['home']], NM[e['away']]): (av(e, 'open'), av(e, 'close')) for e in EJ if av(e, 'open') is not None}
if __name__ == '__main__':
    print('対応の弱い名前', {k: v.most_common(2) for k, v in vote.items() if len(v) > 1 and v.most_common(2)[1][1] > .5 * v.most_common(1)[0][1]})
    J = [i for i, s in enumerate(S) if s[1] in ('j1', 'j1s')]; q = [i for i in J if (S[i][2][0], *S[i][2][1:3]) in OD]; print('toto内のJ1', len(J), 'オッズあり', len(q))
    G = collections.defaultdict(list)
    for i in q: G[S[i][2][0] - dt.timedelta(S[i][2][0].weekday())].append(i)
    with ProcessPoolExecutor(4) as ex: PR = {i: p for o in ex.map(job, [((480, 6), d, ix) for d, ix in G.items()]) for _, i, p in o}
    I = sorted(PR); P = np.array([PR[i] for i in I]); S = [S[i] for i in I]; V = np.array([s[3] for s in S]); C = np.array([a.vote_fix(v) for v in V]); op, cl = (np.array([OD[(s[2][0], *s[2][1:3])][k] for s in S]) for k in (0, 1))
    y = np.array([0 if s[2][3] > s[2][4] else 1 if s[2][3] == s[2][4] else 2 for s in S]); r = np.array([s[0] for s in S]); lg = np.array([s[1] for s in S]); n = np.arange(len(y)); ll = lambda p: -np.log(p[n, y]); rng = np.random.default_rng(5); b = '計算3+票7'
    X = {b: .3 * P + .7 * V, '投票だけ': V, '計算だけ': P, '計算3+補正票7': .3 * P + .7 * C, '発売時オッズ5+票5': .5 * op + .5 * V, '締切オッズ5+票5': .5 * cl + .5 * V, '発売時オッズ5+補正票5': .5 * op + .5 * C, '締切オッズ5+補正票5': .5 * cl + .5 * C, '発売時オッズだけ': op, '締切オッズだけ': cl}
    for nm, k in (('全部', r > 0), ('1528回まで', r < 1529), ('1529回〜', r >= 1529), ('J1リーグ戦', lg == 'j1'), ('百年構想', lg == 'j1s'), ('1665回〜', r >= 1665)):
        if k.sum() < 30: print('==', nm, k.sum(), '少なすぎ'); continue
        u = np.unique(r[k]); B = rng.integers(0, len(u), (4000, len(u))); c = np.array([(r[k] == z).sum() for z in u]); print('==', nm, k.sum(), '試合', len(u), '回 実際', (np.bincount(y[k], minlength=3) / k.sum()).round(3))
        for m_, p in X.items():
            e = (ll(X[b]) - ll(p))[k]; s = np.array([e[r[k] == z].sum() for z in u]); print(f'  {m_}: {ll(p)[k].mean():.4f} 差 {e.mean():+.4f} {np.percentile(s[B].sum(1) / c[B].sum(1), [2.5, 97.5]).round(4)} 的中 {(p.argmax(1) == y)[k].mean():.3f}')
