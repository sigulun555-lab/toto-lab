#!/usr/bin/env python3
"""締切前に保存した本番エンジンの予想（第1665回〜）で、計算の差し替えと投票の補正を比べる。Usage: engine_saved.py"""
import contextlib, io, runpy, sys, numpy as np
sys.path[:0] = ['research/calibration_2026-12-22', 'scripts']; import engine_draw_fix as e, auto_collect as a
with contextlib.redirect_stdout(io.StringIO()): c = runpy.run_path('research/calibration_2026-12-22/compare.py')
K, E, P, M, y = (c[k] for k in ('K', 'E', 'P', 'MK', 'y')); ks = [k for k in K if k in M]; g = lambda d: np.array([d[k] for k in ks]); rng = np.random.default_rng(6)
F = np.array([a.vote_fix(v / v.sum()) for v in g(M)]); en, si, v = g(E), g(P), g(M)
print('回', sorted({k[0] for k in ks}))
e.report('投票つき', [k[0] for k in ks], [y[k] for k in ks], {'本番 エンジン3+票7': .3 * en + .7 * v, 'エンジン3+補正票7': .3 * en + .7 * F, '単純3+票7': .3 * si + .7 * v, '単純3+補正票7': .3 * si + .7 * F, '平均3+補正票7': .15 * (en + si) + .7 * F}, '本番 エンジン3+票7', rng)
