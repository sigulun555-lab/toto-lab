#!/usr/bin/env python3
"""海外回（1682〜1685など）の予想を作る（研究用・汎用版）。

使い方: python3 scripts/overseas_predict_round.py <回番号> <出力JSON> [市場JSON]
- 対戦カード: data/overseas/fixtures_1682_1685.json の rounds[<回番号>]（試合ごとに home_jp / away_jp）
- チーム名簿: data/overseas/teams_overseas.json（英語名と大会）
- 市場JSON（任意）: {"matches":[{"matchNumber":1,"homePct":..,"drawPct":..,"awayPct":..}, ...]} 。あれば、モデル30%＋市場70%の「市場込み」も出す。
- GOAL3: 予想得点（λ）からポアソンで 0/1/2/3点以上 の4区分も出す。
出力は研究用。モデルは scripts/overseas_poisson_1678.py の fit/predict（結果ファイルの全試合）を使う。
"""
import datetime as dt
import json
import math
import os
import sys

sys.path.insert(0, os.path.dirname(__file__))
import overseas_poisson_1678 as m  # noqa: E402

ROOT = os.path.join(os.path.dirname(__file__), '..', 'data', 'overseas')


def key(s):
    return s.replace(' ', '').replace('　', '')


def buckets(lam):
    p = [math.exp(-lam) * lam ** k / math.factorial(k) for k in range(3)]
    return [round(x, 4) for x in p + [1 - sum(p)]]


def main():
    rnd, out = sys.argv[1], sys.argv[2]
    mk = {}
    if len(sys.argv) > 3:
        mk = {x['matchNumber']: x for x in json.load(open(sys.argv[3], encoding='utf-8'))['matches']}
    teams = json.load(open(f'{ROOT}/teams_overseas.json', encoding='utf-8'))['clubs']
    jp = {}
    for c in teams:
        for a in [c['canonical_jp_as_shown_on_toto']] + c['aliases_jp']:
            jp[key(a)] = c
    fx = json.load(open(f'{ROOT}/fixtures_1682_1685.json', encoding='utf-8'))['rounds'][rnd]
    now = dt.datetime.now(dt.timezone.utc)
    model = m.fit(m.load_matches(), now)
    res = []
    for x in fx:
        h, a = jp.get(key(x['home_jp'])), jp.get(key(x['away_jp']))
        row = {'matchNumber': x['matchNumber'], 'home_jp': x['home_jp'], 'away_jp': x['away_jp']}
        if not h or not a:
            row['error'] = '名簿に無い'
            res.append(row)
            continue
        comp = 'bl1_2026' if h['league'] == 'Bundesliga' else 'pl_2026'
        r = m.predict(model, m.norm(h['canonical_en']), m.norm(a['canonical_en']), comp)
        if r is None:
            row['error'] = 'モデルに無い'
            res.append(row)
            continue
        (ph, pd, pa), (lh, la) = r
        row.update(home_en=h['canonical_en'], away_en=a['canonical_en'], expectedGoals={'home': round(lh, 2), 'away': round(la, 2)},
                   model={'home': round(ph, 4), 'draw': round(pd, 4), 'away': round(pa, 4)},
                   goal3={'home': buckets(lh), 'away': buckets(la)})
        if x['matchNumber'] in mk:
            q = mk[x['matchNumber']]
            mkt = (q['homePct'] / 100, q['drawPct'] / 100, q['awayPct'] / 100)
            bl = [0.3 * u + 0.7 * v for u, v in zip((ph, pd, pa), mkt)]
            row['market'] = dict(zip(('home', 'draw', 'away'), mkt))
            row['blend_30model_70market'] = dict(zip(('home', 'draw', 'away'), [round(v, 4) for v in bl]))
        res.append(row)
    doc = {'round': int(rnd), 'kind': 'research (not official prediction)', 'generatedAtUTC': now.isoformat(timespec='seconds'),
           'notes': ['負傷・出場停止・先発は未反映（プレミアの負傷は injuries/ に別保存）', 'xGは未使用'], 'matches': res}
    json.dump(doc, open(out, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    bad = [r for r in res if 'error' in r]
    print(out, len(res), 'matches,', len(bad), 'errors', [(r['matchNumber'], r['error']) for r in bad])


if __name__ == '__main__':
    main()
