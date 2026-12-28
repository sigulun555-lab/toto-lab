#!/usr/bin/env python3
"""オッズから各チームの平均得点を逆算する（12/28 ユーザー承認。検証は research/goal3_odds_2026-12-28/）。標準ライブラリのみ。
「合計が線（2.5点など）より多い」の確率から合計を、「勝ち−負け」の差から配分を決める（独立ポアソン。引き分けは合わせない）。"""
import math


def pois(l, n=16):
    return [math.exp(-l) * l ** g / math.factorial(g) for g in range(n)]


def total(over, line):
    """over = 線より多い側の確率（線と同点のときは返金なので、その分を除いた割合）。"""
    assert 0 < over < 1 and line * 2 == int(line * 2), (over, line)  # 2.25 のような分割の線は使わない
    lo, hi = .2, 10.
    for _ in range(50):
        t = (lo + hi) / 2; p = pois(t, 30)
        o, u = 1 - sum(p[:math.floor(line) + 1]), sum(p[:math.ceil(line)])
        lo, hi = (t, hi) if o / (o + u) < over else (lo, t)
    return t


def goals(prob, over, line):
    """(ホーム, アウェイ) の平均得点。prob = 勝・分・負の確率。"""
    t = total(over, line); lo, hi = .02, .98
    for _ in range(40):
        s = (lo + hi) / 2; h, a = pois(t * s), pois(t * (1 - s))
        d = sum(x * y * ((i > j) - (i < j)) for i, x in enumerate(h) for j, y in enumerate(a))
        lo, hi = (s, hi) if d < prob[0] - prob[2] else (lo, s)
    return t * s, t * (1 - s)
