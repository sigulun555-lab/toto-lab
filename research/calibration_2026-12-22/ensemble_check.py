#!/usr/bin/env python3
"""エンジンと単純ポアソンの平均（50/50、係数は調整しない）を、totoの保存済み予想で確認。J1の検証と重なる試合は分けて表示。"""
import contextlib, io, runpy, sys, numpy as np
sys.path.insert(0, 'research/calibration_2026-12-22'); import engine_draw_fix as e
with contextlib.redirect_stdout(io.StringIO()): c = runpy.run_path('research/calibration_2026-12-22/compare.py')
J1 = {'FC東京', '横浜FM', '浦和', '名古屋', '神戸', 'C大阪', '京都', '広島', '川崎F', '鹿島', '柏', '福岡', '岡山', '清水', '東京V', 'G大阪', '町田', '水戸', '千葉', '長崎'}
K, E, P, M, y, S = (c[k] for k in ('K', 'E', 'P', 'MK', 'y', 'S')); rng = np.random.default_rng(6)
j = lambda k: S[k]['home'] in J1 and S[k]['away'] in J1
print('J1判定', sum(map(j, K)), '/', len(K))
for n, ks in (('モデルのみ 全部', K), ('モデルのみ J1同士以外', [k for k in K if not j(k)]), ('モデルのみ J1同士', [k for k in K if j(k)])):
    a = lambda d: np.array([d[k] for k in ks]); e.report(n, [k[0] for k in ks], [y[k] for k in ks], {'engine': a(E), 'simple': a(P), 'average': (a(E) + a(P)) / 2}, 'engine', rng)
ks = [k for k in K if k in M]; a = lambda d: np.array([d[k] for k in ks])
e.report('30%＋投票70%', [k[0] for k in ks], [y[k] for k in ks], {'engine': .3 * a(E) + .7 * a(M), 'simple': .3 * a(P) + .7 * a(M), 'average': .15 * (a(E) + a(P)) + .7 * a(M), 'votes only': a(M)}, 'engine', rng)
