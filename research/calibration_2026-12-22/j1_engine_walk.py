#!/usr/bin/env python3
"""本番エンジンをJ1の過去試合で動かした結果の採点。Usage: j1_engine_walk.py <j1_walk_out.json> <JPN.csv>
注意: 選手・GK・守備力・対戦成績などの固定値は12月時点のもの（全方式に共通）。市場は使わないモデルのみ。"""
import csv, json, sys, datetime as dt, numpy as np
sys.path[:0] = ['research/calibration_2026-12-22', 'scripts']
import engine_draw_fix as e, refresh_j1_team_records as r
A = json.load(open(sys.argv[1])); y = np.array([0 if x['g'][0] > x['g'][1] else 1 if x['g'][0] == x['g'][1] else 2 for x in A]); g = np.array([dt.date.fromisoformat(x['date']).toordinal() // 7 for x in A])
O = {}
for q in csv.DictReader(open(sys.argv[2], encoding='utf-8-sig')):
    if q['Season'] == '2026/2027':
        p = np.array([1 / float(q['AvgC' + k]) for k in 'HDA']); O[r.K[q['Home']], r.K[q['Away']]] = p / p.sum()
B = np.array([O[x['h'], x['a']] for x in A]); rng = np.random.default_rng(2)
err = max(abs(e.out(*x['lam'][l]['lam'][:2], -.1, .3, .2, x['lam'][l]['lam'][2]) - x['lam'][l]['p']).max() for x in A for l in ('0', '14', '28')); print('エンジンの式との一致 最大誤差', err)
P = lambda l, v: np.array([e.out(*x['lam'][l]['lam'][:2], *e.VAR[v], x['lam'][l]['lam'][2]) for x in A]); cur = 'current(rho-.10,+20)'
e.report('引き分け補正（最新データ）', g, y, {k: P('0', k) for k in e.VAR}, cur, rng)
e.report('データの古さ（現行の補正）', g, y, {'fresh': P('0', cur), '2週遅れ': P('14', cur), '4週遅れ': P('28', cur)}, 'fresh', rng)
e.report('データの古さ（補正なし）', g, y, {'fresh': P('0', 'none'), '2週遅れ': P('14', 'none'), '4週遅れ': P('28', 'none')}, 'fresh', rng)
e.report('締切オッズ70%と混合', g, y, {cur: .3 * P('0', cur) + .7 * B, 'none': .3 * P('0', 'none') + .7 * B, 'odds only': B}, cur, rng)
