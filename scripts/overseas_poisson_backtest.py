#!/usr/bin/env python3
"""海外ポアソンモデルの当てはまり確認（追加取得なし・研究用）。

方法: 基準日より前の試合だけでモデルを作り、基準日以降の CL 2026/27 の試合を予想する。
指標: 対数損失（小さいほど良い）。基準（過去の勝ち・引き分け・負けの割合）と比べる。
"""
import datetime as dt
import math
import sys

import numpy as np

sys.path.insert(0, 'scripts')
import overseas_poisson_1678 as m  # noqa: E402


def outcome(hg, ag):
    return 0 if hg > ag else (1 if hg == ag else 2)


def evaluate(rows, cutoff, horizon_days, ridge, half_life):
    train = [r for r in rows if r[1] < cutoff]
    test = [r for r in rows if cutoff <= r[1] < cutoff + dt.timedelta(days=horizon_days) and r[2] == 'UCL'
            and r[1] >= dt.datetime(2026, 7, 1, tzinfo=dt.timezone.utc)]
    if not test:
        return None
    model = m.fit(train, cutoff, half_life=half_life, ridge=ridge)
    base = np.zeros(3)
    for r in train:
        base[outcome(r[5], r[6])] += 1
    base = base / base.sum()
    ll = ll_base = 0.0
    n = 0
    for r in test:
        p = m.predict(model, r[3], r[4])
        if p is None:
            continue
        (ph, pd, pa), _ = p
        k = outcome(r[5], r[6])
        ll += -math.log(max([ph, pd, pa][k], 1e-9))
        ll_base += -math.log(max(base[k], 1e-9))
        n += 1
    return (ll / n, ll_base / n, n) if n else None


def main():
    rows = m.load_matches()
    utc = dt.timezone.utc
    cutoffs = [dt.datetime(2026, 10, 1, tzinfo=utc), dt.datetime(2026, 11, 1, tzinfo=utc), dt.datetime(2026, 11, 20, tzinfo=utc)]
    print('ridge half_life | per cutoff: (model_logloss, base_logloss, n) | total')
    for hl in (120, 240, 480):
        for ridge in (2, 5, 10, 20, 40):
            tot = tb = nn = 0
            parts = []
            for c in cutoffs:
                r = evaluate(rows, c, 14, ridge, hl)
                if r is None:
                    parts.append('-')
                    continue
                parts.append(f'({r[0]:.3f},{r[1]:.3f},{r[2]})')
                tot += r[0] * r[2]; tb += r[1] * r[2]; nn += r[2]
            print(f'ridge={ridge:3d} hl={hl:3d}', ' '.join(parts), f'| model {tot / nn:.3f} base {tb / nn:.3f} n={nn}')


if __name__ == '__main__':
    main()
