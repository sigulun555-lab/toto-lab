"""使い方: cl.py <W>（<W>/cup/cup.json は fetch.py）"""
import sys, json, re, datetime as dt
W = sys.argv[1]; sys.argv = ['x', W + '/cup', 'ext']; sys.path.insert(0, 'research/cup_goal3_2026-12-28')
exec(open('research/cup_odds_2026-12-27/cl_test.py').read().split("if __name__=='__main__':")[0])
import common as C, difflib
S = lambda x, z: difflib.SequenceMatcher(None, nm(x), nm(z)).ratio()
def main():
    days = sorted({r[1].date() for r in ROWS if r[2] == 'UCL' and r[1].date() >= dt.date(2026, 1, 1)})
    with ProcessPoolExecutor(4) as ex: pr = [z for o in ex.map(job, days) for z in o]
    cup = [r for r in R if r['league'] == 'uefa.champions' and r['s90'] and r['odds'] and r['tot']]; J = {}; miss = 0
    for d, h, w, gh, ga, p, l in pr:
        c = sorted(((S(h, r['home']) + S(w, r['away']), r['id'], r) for r in cup if abs((r['t'].date() - d).days) <= 1 and r['s90'] == (gh, ga)), key=lambda z: -z[0])
        if c and c[0][0] > .95: J[c[0][1]] = (c[0][2], l)
        else: miss += 1
    J = list(J.values()); print('CL 予想', len(pr), '照合', len(J), '照合できず', miss); Y = dt.datetime(2026, 8, 1, tzinfo=dt.timezone.utc)
    C.rep('CL 2026年1月〜（主）', J); C.rep('  今季 9〜12月', [j for j in J if j[0]['t'] >= Y]); C.rep('  昨季 1〜5月', [j for j in J if j[0]['t'] < Y])
    # オッズの得点が合っているか（計算は使わない、2021年〜）
    lo = np.array([x for r in cup for x in C.lam(r)]); y = np.array([min(3, g) for r in cup for g in r['s90']]); P = np.array([C.B(x) for x in lo]); g = np.array([str(r['t'].date()) for r in cup for _ in 'ha'])
    b = np.bincount(y, minlength=4) / len(y); print(f'CL 2021年〜 {len(cup)}試合: オッズの確率', P.mean(0).round(3), '実際', b.round(3), '全試合同じ割合との差', C.ci(C.loss(np.tile(b, (len(y), 1)), y) - C.loss(P, y), g))
    # totoのGOAL3に入ったCL（票つき、とても少ない）
    T = json.load(open('data/overseas/teams_overseas.json'))['clubs']; E = {a.key(n): c['canonical_en'] for c in T for n in [c['canonical_jp_as_shown_on_toto']] + c['aliases_jp']}
    Z = []
    for line in open('data/history/official_votes_results.jsonl'):
        d = json.loads(line)
        if d['round'] not in (1605, 1611, 1615, 1662, 1678): continue
        t = d['results'][-1]; v = d['votes']['totoGOAL3']['counts']; day = dt.date(*map(int, re.match(r'(\d+)年(\d+)月(\d+)日', d['votes']['totoGOAL3']['at']).groups()))
        for k in range(3):
            q = t[2 * k:2 * k + 2]; en = [E.get(a.key(x['team']), '') for x in q]
            c = sorted(((S(en[0], j[0]['home']) + S(en[1], j[0]['away']), i, j) for i, j in enumerate(J) if 0 <= (j[0]['t'].date() - day).days <= 3 and list(j[0]['s90']) == [x['goals'] for x in q]), key=lambda z: -z[0])
            if c and c[0][0] > .95: Z += [(c[0][2][1][i], C.lam(c[0][2][0])[i], np.array(v[2 * k + i]) / sum(v[2 * k + i]), min(3, q[i]['goals']), d['round']) for i in (0, 1)]
    if Z:
        y = np.array([z[3] for z in Z]); M, O, V = (np.array(x) for x in ([C.B(z[0]) for z in Z], [C.B(z[1]) for z in Z], [z[2] for z in Z])); g = np.array([z[4] for z in Z]); base = .6 * M + .4 * V
        print(f'totoのGOAL3に入ったCL {len(y)}枠（参考）今の仮の配合 {C.loss(base, y).mean():.4f}')
        for n, P in (('オッズ60＋投票40', .6 * O + .4 * V), ('従来 計算30＋投票70', .3 * M + .7 * V), ('オッズ30＋投票70', .3 * O + .7 * V)): print(' ', n, C.ci(C.loss(base, y) - C.loss(P, y), g))
if __name__ == '__main__': main()
