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
import glob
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


EXTRA_ALIASES = {'Racing Club de Lens': 'RC Lens', 'RC Lens': 'RC Lens', 'Lens': 'RC Lens', 'LASK Linz': 'LASK', 'LASK': 'LASK',
                 'Bodø/Glimt': 'Bodo/Glimt', 'Bodo/Glimt': 'Bodo/Glimt', 'FK Bodö/Glimt': 'Bodo/Glimt',
                 'Liverpool FC': 'Liverpool', 'Aston Villa FC': 'Aston Villa', 'Manchester City FC': 'Manchester City', 'Arsenal FC': 'Arsenal', 'SSC Neapel': 'SSC Napoli',
                 'Juventus Turin': 'Juventus', 'Juventus FC': 'Juventus', 'Ajax Amsterdam': 'AFC Ajax', 'AFC Ajax': 'AFC Ajax', 'AEK Athens': 'AEK Athen', 'AEK Athen': 'AEK Athen'}
# norm() のあとに残る表記ゆれ（同じクラブ）
SAME = {'atalanta bergamo': 'atalanta bc', 'olympiakos piraus': 'olympiacos', 'lyon': 'olympique lyonnais', 'sl benfica': 'sport lisboa e benfica', 'kairat almaty': 'kairat'}


def extended_rows():
    """1686回以降だけ使う追加データ（2部・カップ戦・昨季プレミア・オーストリア・ノルウェー）を足した全試合。"""
    m.ALIAS_MAP.update(EXTRA_ALIASES)
    base = [(*r[:3], SAME.get(r[3], r[3]), SAME.get(r[4], r[4]), *r[5:]) for r in m.load_matches()]
    rows = {(r[1].date().isoformat(), r[3], r[4]): r for r in base}
    for f in sorted(glob.glob(f'{ROOT}/results_1686plus/*.json')):
        comp = os.path.basename(f)[:-5]
        for x in json.load(open(f, encoding='utf-8'))['matches']:
            if x.get('finished') and x.get('homeGoals') is not None:
                t = dt.datetime.fromisoformat(x['kickoffUTC'].replace('Z', '+00:00'))
                t = t if t.tzinfo else t.replace(tzinfo=dt.timezone.utc)
                h, a = (SAME.get(m.norm(x[k]), m.norm(x[k])) for k in ('home', 'away'))
                rows.setdefault((t.date().isoformat(), h, a), (None, t, comp, h, a, x['homeGoals'], x['awayGoals']))
    names = {t for r in rows.values() for t in r[3:5]}
    split = {t for t in names if t != t.lower() and t.lower() in names}
    assert not split, f'同じクラブが別名で分かれている: {split}'
    return list(rows.values())


def load_fixtures(rnd):
    if int(rnd) < 1686:
        return json.load(open(f'{ROOT}/fixtures_1682_1685.json', encoding='utf-8'))['rounds'][rnd]
    return json.load(open(f'{ROOT}/fixtures_1686_1692.json', encoding='utf-8'))['rounds'][rnd]['matches']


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
    fx = load_fixtures(rnd)
    now = dt.datetime.now(dt.timezone.utc)
    model = m.fit(m.load_matches(), now)
    ext = m.fit(extended_rows(), now) if int(rnd) >= 1686 else None
    # 成績が足りないクラブ（2部・ボデ・LASK・ランス・スロヴァン）の試合だけ、追加データ入りの計算を使う。ほかの試合は従来どおり
    need = {m.norm(c['canonical_en']) for c in teams if c['canonical_en'] in ('Bolton Wanderers', 'Burnley', 'Bristol City', 'Middlesbrough', 'Bodø/Glimt', 'LASK', 'RC Lens', 'Slovan Bratislava')}
    res = []
    for x in fx:
        h, a = jp.get(key(x['home_jp'])), jp.get(key(x['away_jp']))
        row = {'matchNumber': x['matchNumber'], 'home_jp': x['home_jp'], 'away_jp': x['away_jp']}
        if not h or not a:
            row['error'] = '名簿に無い'
            res.append(row)
            continue
        hn, an = m.norm(h['canonical_en']), m.norm(a['canonical_en'])
        comp = 'UCL' if x.get('competition') == 'UCL' else 'bl1_2026' if h['league'] == 'Bundesliga' else 'pl_2026'
        use = ext if ext and {hn, an} & need else model
        r = m.predict(use, hn, an, comp)
        if ext:
            row.update(competition=x['competition'], data='追加データ入り' if use is ext else '従来')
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
