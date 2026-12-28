"""使い方: fa.py <W>（<W>/fa/lg は football-data のCSV。../cup_odds_2026-12-27/README.md）"""
import sys
W = sys.argv[1]; sys.path.insert(0, 'research/cup_goal3_2026-12-28'); sys.argv = ['x', W]
s = open('research/cup_odds_2026-12-27/fa_test.py').read().split("if __name__=='__main__':")[0]
assert s.count("out.append((r['id'],k[3:],p[0]))") == 1
exec(s.replace("out.append((r['id'],k[3:],p[0]))", "out.append((r['id'],k[3:],p[1]))"))
import common as C
if __name__ == '__main__':
    with ProcessPoolExecutor(4) as ex: Z = [z for o in ex.map(job2, sorted({r['t'].date() for r in R})) for z in o]
    I = {r['id']: r for r in R if r['s90'] and r['tot']}; Z = [z for z in Z if z[0] in I]
    for n, f in (('FA杯 1・2部同士（主）', lambda t: 1), ('  1部同士', lambda t: t == (1, 1)), ('  1部対2部', lambda t: t[0] != t[1]), ('  2部同士', lambda t: t == (2, 2))): C.rep(n, [(I[z[0]], z[2]) for z in Z if f(z[1])])
