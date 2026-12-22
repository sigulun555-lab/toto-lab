#!/usr/bin/env python3
"""J1 119試合: 本番エンジンの得点水準の確認と、J1の過去リーグ戦だけで学習した単純ポアソンとの比較。
設定（半減期480日・ridge 8）は以前の検証で選んだ値のまま。Usage: <j1_walk_out.json> <JPN.csv>"""
import csv, io, json, sys, datetime as dt, contextlib, runpy, numpy as np
sys.path[:0] = ['research/calibration_2026-12-22', 'scripts']
import engine_draw_fix as e, refresh_j1_team_records as r
dom = runpy.run_path('research/calibration_2026-12-22/domestic.py', run_name='x')
A = json.load(open(sys.argv[1])); R = []; O = {}
for q in csv.DictReader(open(sys.argv[2], encoding='utf-8-sig')):
    d = dt.datetime.strptime(q['Date'], '%d/%m/%Y').date()
    if d.year >= 2023 and q['HG'] and q['League'].strip() == 'J1 League':
        R.append((0, d.toordinal(), r.K.get(q['Home'], q['Home']), r.K.get(q['Away'], q['Away']), int(q['HG']), int(q['AG'])))
        if q['Season'] == '2026/2027': p = np.array([1 / float(q['AvgC' + k]) for k in 'HDA']); O[r.K[q['Home']], r.K[q['Away']]] = p / p.sum()
fits = {}; S_ = []; L_ = []
for x in A:
    d = dt.date.fromisoformat(x['date']).toordinal()
    if d not in fits: fits[d] = dom['fit']([q for q in R if q[1] < d - 1], d, 480, 8)
    p, lh, la = dom['pr'](fits[d], x['h'], x['a']); S_.append(p); L_.append((lh, la))
y = np.array([0 if x['g'][0] > x['g'][1] else 1 if x['g'][0] == x['g'][1] else 2 for x in A]); g = np.array([dt.date.fromisoformat(x['date']).toordinal() // 7 for x in A])
S_ = np.array(S_); B = np.array([O[x['h'], x['a']] for x in A]); E = np.array([x['lam']['0']['p'] for x in A]); l = np.array([x['lam']['0']['lam'][:2] for x in A]); G = np.array([x['g'] for x in A]); rng = np.random.default_rng(4)
print('平均得点 ホーム/アウェイ: エンジン', l.mean(0).round(2), '単純', np.array(L_).mean(0).round(2), '実際', G.mean(0).round(2), '| エンジンの合計が3.5点以上の試合', (l.sum(1) > 3.5).mean().round(2), '実際の合計', G.sum(1).mean().round(2))
f = G.mean(0) / l.mean(0)
sc = lambda m: np.array([e.out(*(z * m), *e.VAR['none']) for z in l])
D = {'engine now': E, 'simple J1 poisson': S_, 'avg engine+simple': (E + S_) / 2, 'odds(closing)': B}
e.report('モデルのみ', g, y, D, 'engine now', rng)
e.report('締切オッズ70%と混合', g, y, {'engine now': .3 * E + .7 * B, 'simple J1 poisson': .3 * S_ + .7 * B, 'odds only': B}, 'engine now', rng)
e.report('参考（同じデータで倍率を決めたので甘い）', g, y, {'engine now': E, 'level fixed, no draw fix': sc(f)}, 'engine now', rng)
