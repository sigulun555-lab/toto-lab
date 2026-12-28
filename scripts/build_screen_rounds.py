#!/usr/bin/env python3
"""画面のデータ（data/auto/screen/rounds.json）を、リポジトリの予想ファイルから作る。

どのAIも data/screen/forecasts/<回>/<ai>_<版>.json を1つ置くだけでよい（書き方は data/screen/README.md）。
Claudeの本番の予想は data/overseas/predictions/round_<回>_Claude_<版>.json を読む。
正しくないファイルは使わず、理由を problems に書く。auto_collect.py の最後にも動く。

使い方: python3 scripts/build_screen_rounds.py"""
import datetime as dt, glob, json, os, re, sys
JST = dt.timezone(dt.timedelta(hours=9))
FIXTURES = ('data/overseas/fixtures_1682_1685.json', 'data/overseas/fixtures_1686_1692.json')
FIRST = 1685  # これより前の回は画面本体に直接入っている
EXTRA = {1685: {'deadlineJST': '2026-12-29T19:00:00+09:00', 'miniA': [1, 2, 3, 4, 5], 'miniB': [6, 7, 8, 9, 10], 'goal3': [1, 2, 4]}}  # 対戦表に無い項目
SHORT = {'ブライトンアンドホーヴアルビオ': 'ブライトン', 'マンチェスター ユナイテッド': 'マンチェスターU', 'マンチェスター シティ': 'マンチェスターC', 'ＡＦＣボーンマウス': 'ボーンマス', 'ボルシア メンヘングラードバッ': 'ボルシアMG',
         'アイントラハト フランクフルト': 'フランクフルト', 'バイエルン ミュンヘン': 'バイエルン', 'バイヤー レヴァークーゼン': 'レヴァークーゼン', 'ボルシア ドルトムント': 'ドルトムント', 'ヴェルダー ブレーメン': 'ブレーメン',
         'スロヴァン ブラティスラヴァ': 'スロヴァン', 'パリ サンジェルマン': 'パリSG', 'アトレティコ マドリード': 'アトレティコ', 'レアル マドリード': 'Rマドリード', 'PSVアイントホーフェン': 'PSV'}
CUT = (' シティ', ' ユナイテッド', ' タウン', ' ホットスパー', ' フォレスト', ' ワンダラーズ', ' ミラノ')


def short(n):
    if n in SHORT:
        return SHORT[n]
    for c in CUT:
        n = n.removesuffix(c)
    return n.replace(' ', '')


def version_key(v):
    """v0 < v1 < v1_update_20261228 < v2 < v2_1"""
    return [int(x) for x in re.findall(r'\d+', v)]


def probs(p, n):
    assert isinstance(p, list) and len(p) == n and all(type(x) in (int, float) and 0 <= x <= 1 for x in p), f'確率は0〜1の数字{n}個: {p}'
    assert abs(sum(p) - 1) < .006, f'合計が1でない: {p}'
    return [round(x / sum(p), 4) for x in p]


def check(d, rnd, ai, ver, info):
    """他のAIの予想ファイルを確かめ、画面用の形にする。合わなければ AssertionError。"""
    assert d.get('round') == rnd, 'round がフォルダの回と違う'
    assert str(d.get('ai', '')).strip() and len(d['ai']) <= 30, 'ai（名前、30字まで）が無い'
    assert d.get('version') == ver, f'version がファイル名（{ver}）と違う'
    at = dt.datetime.fromisoformat(d['createdAt'])
    assert at.tzinfo, 'createdAt に時差（+09:00 など）が無い'
    assert at < dt.datetime.fromisoformat(info['deadlineJST']), '締切後に作られた予想は使わない'
    assert type(d.get('independent')) is bool and type(d.get('usedMarket')) is bool, 'independent と usedMarket を true/false で書く'
    M, G = {}, {}
    for m in d.get('matches') or []:
        assert m['no'] not in M, f"{m['no']}番が2回ある"
        M[m['no']] = probs(m['p'], 3)
    assert set(M) in (set(), {m['matchNumber'] for m in info['matches'] if not m.get('goal3Only')}), f"matches は1〜{sum(not m.get('goal3Only') for m in info['matches'])}番を全部入れる"
    for g in d.get('goal3') or []:
        assert g['no'] not in G, f"GOAL3の{g['no']}番が2回ある"
        G[g['no']] = [probs(g['home'], 4), probs(g['away'], 4)]
    assert set(G) in (set(), set(info['goal3'])), f"goal3 は{info['goal3']}番を全部入れる"
    assert M or G, '予想が空'
    return {'ai': d['ai'].strip(), 'version': ver, 'createdAt': d['createdAt'], 'vote': d['independent'] and not d['usedMarket'], 'usedMarket': d['usedMarket'], 'method': str(d.get('method', ''))[:300], 'M': M, 'G': G}


def claude(rnd, root, info):
    """Claudeの一番新しい版。v0・古いv1は計算だけ、make_round_forecast.py の版は投票率と配合も入る。"""
    c = []
    for f in glob.glob(f'{root}/data/overseas/predictions/round_{rnd}_Claude_v*.json') + glob.glob(f'{root}/data/domestic/round_{rnd}/round_{rnd}_Claude_v*.json'):
        m = re.fullmatch(rf'round_{rnd}_Claude_(v[012](?:_update_\d{{8}}(?:_\d)?)?)\.json', os.path.basename(f))
        if m:
            c.append((version_key(m[1]), m[1], json.load(open(f, encoding='utf-8'))))
    if not c:
        return None
    _, ver, d = max(c, key=lambda x: x[0])
    out = {'version': ver, 'savedAt': d.get('savedAt') or d.get('generatedAtUTC'), 'method': d.get('method', ''), 'marketDisplayed': d.get('marketDisplayed'), 'M': {}, 'G': {}}
    pair = {(m['home_jp'], m['away_jp']): m['matchNumber'] for m in info['matches']}
    for i, m in enumerate(d['matches']):
        r = out['M'][i + 1] = {'claudeModel': probs([m['model'][k] for k in ('home', 'draw', 'away')], 3)}
        assert (m['home_jp'], m['away_jp']) == (info['matches'][i]['home_jp'], info['matches'][i]['away_jp']), f'{i + 1}番の対戦が違う'
        if m.get('market'):
            r.update(market=probs(m['market'], 3), claude=probs(m['claude'], 3), mix=m.get('mix', ''))
        o = m.get('bookmakerOdds')
        if o:
            r['odds'] = {'source': o['source'], 'p': probs(o['prob'], 3)}
        if m.get('goal3') and i + 1 in info['goal3']:
            out['G'][i + 1] = [{'claude': probs(m['goal3'][s], 4)} for s in ('home', 'away')]
    for g in (d.get('products') or {}).get('totoGOAL3', []):
        out['G'][pair[g['home_jp'], g['away_jp']]] = [{k: probs(g[s][k], 4) for k in ('market', 'claude')} for s in ('home', 'away')]
        if g.get('oddsGoals'):  # 参考の行として出す（買い目の判定には入らない）
            for s, side in zip(('home', 'away'), out['G'][pair[g['home_jp'], g['away_jp']]]):
                side['odds'] = probs(g['oddsGoals'][s], 4)
    return out


def fixtures(root):
    R = {}
    for f in FIXTURES:
        for r, x in json.load(open(f'{root}/{f}', encoding='utf-8'))['rounds'].items():
            x = x if isinstance(x, dict) else {'matches': x}
            if int(r) >= FIRST:
                R[int(r)] = {**x, **EXTRA.get(int(r), {})}
    for f in glob.glob(f'{root}/data/domestic/fixtures/round_*.json'):  # 国内の回（make_round_forecast.py が作る）
        R[int(re.search(r'(\d+)\.json$', f)[1])] = json.load(open(f, encoding='utf-8'))
    return R


def build(root='.'):
    out, bad = {}, []
    for rnd, info in sorted(fixtures(root).items()):
        c = claude(rnd, root, info); best = {}
        for f in sorted(glob.glob(f'{root}/data/screen/forecasts/{rnd}/*.json')):
            try:
                n = re.fullmatch(r'([a-z0-9-]+)_(v\d+(?:_\d+)?)\.json', os.path.basename(f))
                assert n, 'ファイル名は <ai>_<版>.json（例 gpt_v1.json）'
                x = check(json.load(open(f, encoding='utf-8')), rnd, n[1], n[2], info)
                if n[1] not in best or version_key(n[2]) > version_key(best[n[1]]['version']):
                    best[n[1]] = x
            except Exception as e:  # 1つの誤りで全体を止めない
                bad.append(f'{os.path.relpath(f, root)}: {type(e).__name__} {e}')
        if not c and not best:
            continue
        ex = list(best.values()); row = lambda x, p: {'ai': x['ai'], 'version': x['version'], 'vote': x['vote'], 'usedMarket': x['usedMarket'], 'p': p}
        ms = [{'no': m['matchNumber'], 'home': short(m['home_jp']), 'away': short(m['away_jp']), 'competition': m.get('competition') or 'Premier League', **(c['M'].get(m['matchNumber'], {}) if c else {}),
               'extra': [row(x, x['M'][m['matchNumber']]) for x in ex if x['M'] and m['matchNumber'] in x['M']]} for m in info['matches']]
        def side(n, i):
            d = dict(c['G'].get(n, [{}, {}])[i]) if c else {}; o = d.pop('odds', None)
            return {**d, 'extra': ([{'ai': 'オッズから出した得点', 'version': '', 'vote': False, 'usedMarket': False, 'p': o}] if o else []) + [row(x, x['G'][n][i]) for x in ex if x['G']]}
        g3 = [{'no': n, 'home': ms[n - 1]['home'], 'away': ms[n - 1]['away'], 'sides': [side(n, 0), side(n, 1)]} for n in info['goal3']]
        ms = [x for x, m in zip(ms, info['matches']) if not m.get('goal3Only')]  # toto・miniに無いGOAL3だけの試合は、勝敗の表に出さない
        out[str(rnd)] = {'deadlineJST': info['deadlineJST'], 'toto13': len(ms) == 13, 'miniA': info['miniA'], 'miniB': info['miniB'],
                         'claude': c and {k: c[k] for k in ('version', 'savedAt', 'method', 'marketDisplayed')}, 'others': [{k: x[k] for k in ('ai', 'version', 'createdAt', 'vote', 'usedMarket', 'method')} for x in ex], 'matches': ms, 'goal3': g3}
    return {'rounds': out, 'problems': bad}


def run(root='.'):
    d = build(root); f = f'{root}/data/auto/screen/rounds.json'
    os.makedirs(os.path.dirname(f), exist_ok=True)
    s = json.dumps(d, ensure_ascii=False, separators=(',', ':')).replace('"matches":[', '"matches":[\n').replace('},{"no"', '},\n{"no"') + '\n'
    json.loads(s)
    if not os.path.exists(f) or open(f, encoding='utf-8').read() != s:
        open(f, 'w', encoding='utf-8').write(s)
    return d


if __name__ == '__main__':
    d = run()
    for r, x in d['rounds'].items():
        print(r, 'Claude', x['claude'] and x['claude']['version'], '他', [f"{o['ai']} {o['version']}" for o in x['others']])
    for b in d['problems']:
        print('使えないファイル', b)
    sys.exit(bool(d['problems']))
