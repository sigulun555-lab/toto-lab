#!/usr/bin/env python3
"""単純な計算（J1〜J3の公式結果、半減期480日・引き寄せ6）の得点水準を、2025年以降のリーグ戦で確かめる。毎週、前の週までの結果だけで計算。Usage: goals_level.py <JPN.csv>"""
import sys, collections, datetime as dt, numpy as np
exec(open('research/domestic_final_2026-12-27/combos.py').read().rsplit("if __name__ == '__main__':", 1)[0])
def wk(d):
    At, De, mh, ma = R.fit([(*m[:5], None) for m in M if m[0] < d], d, 480, 6)
    return [(m[5], mh * At[m[1]] * De[m[2]], ma * At[m[2]] * De[m[1]], m[3], m[4]) for m in M if d <= m[0] < d + dt.timedelta(7)]
if __name__ == '__main__':
    W = sorted({m[0] - dt.timedelta(m[0].weekday()) for m in M if m[0].year >= 2025})
    with ProcessPoolExecutor(4) as ex: Z = [z for o in ex.map(wk, W) for z in o]
    for l in ('j1', 'j2', 'j3', 'j1s'):
        q = np.array([z[1:] for z in Z if z[0] == l]); print(l, len(q), '計算', q[:, :2].mean(0).round(2), '実際', q[:, 2:].mean(0).round(2))
