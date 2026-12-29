#!/usr/bin/env python3
"""v1・v2のときに、その回のチームのけが・出場停止を調べて保存する（標準ライブラリのみ）。予想の数字は変えない。
使い方: python3 scripts/check_absences.py <回> <v1|v2>            自動で取れる分を取り、data/absences/round_<回>_<版>.json に保存
        python3 scripts/check_absences.py <回> <v1|v2> --add x.json  人が確かめた分を足す（形は docs/FORECAST_METHOD.md）
        python3 scripts/check_absences.py <回> <v1|v2> --check       まだ調べていないチームと、試合ごとの一覧を出す
自動: プレミア＝FPL公式（けが・出場停止）、国内＝Jリーグ公式「出場停止選手のお知らせ」（出場停止だけ。けがは手で）
手で: ブンデス・CL・プレミア以外のクラブ・国内のけが。取り先は SOURCES。推測で埋めない。分からないチームは「未確認」のまま残す"""
import datetime as dt, html, json, os, re, sys, unicodedata
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import auto_collect as a, collect_extra as x, domestic_model as dom
SOURCES = {
    'Bundesliga': ['https://www.dfb.de/ueber-uns/verbandsrecht/sperren （出場停止・公式）', 'https://www.sportsgambler.com/injuries/football/germany-bundesliga （けが・非公式）'],
    'UCL': ['UEFA公式の Booking List（PDF。「BookingList_UCL before LP MD <節>」で検索。出場停止）', 'https://www.sportsgambler.com/injuries/football/uefa-champions-league （けが・非公式）'],
    'FA Cup': ['クラブ公式の試合前の発表（プレミアのクラブはFPLで自動）'],
    '国内': ['https://www.jleague.jp/j1/news/ （「負傷を発表」。j2・j3も同じ形）']}
FPL_NAME = {'Man Utd': 'Manchester United', 'Man City': 'Manchester City', "Nott'm Forest": 'Nottingham Forest', 'Spurs': 'Tottenham Hotspur', 'Newcastle': 'Newcastle United', 'Brighton': 'Brighton & Hove Albion',
            'Leeds': 'Leeds United', 'Bournemouth': 'AFC Bournemouth', 'Wolves': 'Wolverhampton Wanderers', 'West Ham': 'West Ham United'}
KIND = {'i': 'けが', 's': '出場停止', 'd': '出場微妙', 'u': '登録外・移籍など', 'n': '出場不可'}
nk = lambda s: unicodedata.normalize('NFKC', s).strip()


def clubs():
    c = json.load(open('data/overseas/teams_overseas.json', encoding='utf-8'))['clubs']
    return {a.key(n): q['canonical_en'] for q in c for n in [q['canonical_jp_as_shown_on_toto']] + q['aliases_jp']}


def fpl():
    d = json.loads(a.get(x.FPL)); t = {q['id']: FPL_NAME.get(q['name'], q['name']) for q in d['teams']}; out = {n: [] for n in t.values()}
    for e in d['elements']:
        if e['status'] in 'disn' and e['minutes'] > 0:
            out[t[e['team']]].append({'player': e['web_name'], 'kind': KIND[e['status']], 'detail': e['news'], 'minutes': e['minutes'], 'chance': e['chance_of_playing_next_round'], 'sourceUrl': x.FPL})
    return out


def parse_suspensions(page):
    """Jリーグ公式のお知らせ1件 → [(選手, チーム, 種別, [停止試合])]。役員の表は使わない。2試合以上は行が続く。"""
    i = page.find('出場停止試合'); assert i > 0, 'お知らせの形が変わった可能性'
    body = page[page.index('<tbody', i):]; body = body[:body.index('</tbody>')]; out = []
    for tr in re.findall(r'<tr.*?</tr>', body, re.S):
        c = [nk(html.unescape(re.sub(r'<!--.*?-->|<[^>]+>', '', z))) for z in re.findall(r'<td.*?</td>', tr, re.S)]
        if len(c) >= 5 and c[0]:
            out.append((c[0], c[1], c[3], [c[4]]))
        elif out and c and c[-1]:
            out[-1][3].append(c[-1])
    return out


def jleague(now, days=21):
    ids = {}
    for j in ('j1', 'j2', 'j3'):
        t = a.get(f'https://www.jleague.jp/{j}/news/')
        for m in re.finditer(r'/news/article/(\d+)(?:(?!/news/article/).){0,1500}?出場停止選手のお知らせ（(\d{4}/\d+/\d+)）', t, re.S):
            ids[m[1]] = m[2]
    out = []
    for i, day in sorted(ids.items(), key=lambda z: int(z[0])):
        if (now.date() - dt.date(*map(int, day.split('/')))).days <= days:
            u = f'https://www.jleague.jp/news/article/{i}'
            out += [(*r, day, u) for r in parse_suspensions(a.get(u))]
    return ids, out


def main():
    rnd, ver = sys.argv[1], sys.argv[2]; assert re.fullmatch(r'v[12](_update_\d{8}(_\d)?)?', ver), ver
    f = f'data/absences/round_{rnd}_{ver}.json'; now = dt.datetime.now(dt.timezone.utc)
    if '--add' in sys.argv:
        d = json.load(open(f, encoding='utf-8')); T = {s['team']: s for m in d['matches'] for s in (m['home'], m['away'])}
        for r in json.load(open(sys.argv[sys.argv.index('--add') + 1], encoding='utf-8')):
            assert r['team'] in T, ('この回にいないチーム', r['team']); assert r['sourceUrl'] and r['checkedAt'], r
            for p in r['absences']:
                assert p['player'] and p['kind'] in KIND.values(), p
            t = T[r['team']]
            t['absences'] = [p for p in t['absences'] if p['sourceUrl'] != r['sourceUrl']] + [{**p, 'sourceUrl': r['sourceUrl']} for p in r['absences']]
            t['checked'] = sorted(set(t['checked']) | set(r['covers'])); assert set(t['checked']) <= {'けが', '出場停止'}
        json.dump(d, open(f, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    elif '--check' not in sys.argv:
        assert not os.path.exists(f), f'{f} はもうある（書き換えない）。足すときは --add'
        S = [p for p in a.parse_schedule(a.get(f'{a.RAK}/schedule/{rnd}/')) if p['product'] in a.PRODUCTS]; assert S, '日程を読めない'
        dl = min(p['deadline'] for p in S); assert now < dl, f'締切後（{dl}）なので作らない'
        M = {(m['home'], m['away']): m['date'] for p in S for m in p['matches']}; cm = clubs(); warn = []
        try:
            over = {(m['home_jp'], m['away_jp']): m['competition'] for m in json.load(open('data/overseas/fixtures_1686_1692.json', encoding='utf-8'))['rounds'][rnd]['matches']}
        except KeyError:
            over = {}
        domestic = not all(cm.get(a.key(t)) for k in M for t in k); F, J, ids = {}, [], {}
        try:
            if domestic:
                ids, J = jleague(now)
                if not ids:
                    warn.append('Jリーグの出場停止のお知らせが見つからない')
            else:
                F = fpl()
        except Exception as e:
            warn.append(f'自動の取得に失敗: {e!r}')
        teams = dom.load() if domestic else None

        def side(t, date):
            en = None if domestic else cm[a.key(t)]
            if domestic:
                mine = [r for r in J if nk(r[1]) == nk(t)]; mmdd = '%02d/%02d' % tuple(map(int, re.findall(r'\d+', date)[:2]))
                return {'team': t, 'checked': ['出場停止'] if ids else [], 'absences': [{'player': p, 'kind': '出場停止', 'detail': f'{code} {g}', 'thisMatch': mmdd in g, 'sourceUrl': u} for p, _, code, gs, day, u in mine for g in gs]}
            return {'team': t, 'team_en': en, 'checked': ['けが', '出場停止'] if en in F else [], 'absences': F.get(en, [])}
        d = {'round': int(rnd), 'version': ver, 'savedAt': now.isoformat(timespec='seconds'), 'note': '参考の記録。予想の数字と配合には使っていない', 'warnings': warn,
             'matches': [{'no': i + 1, 'date': q, 'competition': '国内' if domestic else over.get(k), 'home': side(k[0], q), 'away': side(k[1], q)} for i, (k, q) in enumerate(M.items())]}
        os.makedirs('data/absences', exist_ok=True); json.dump(d, open(f, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    d = json.load(open(f, encoding='utf-8')); left = {}
    for m in d['matches']:
        print(m['no'], m['date'], m['competition'] or '')
        for s in (m['home'], m['away']):
            miss = [z for z in ('けが', '出場停止') if z not in s['checked']]
            if miss:
                left.setdefault(m['competition'] or '不明', []).append(f"{s['team']}（{'・'.join(miss)}）")
            P = sorted((p for p in s['absences'] if p.get('thisMatch', True)), key=lambda p: -(p.get('minutes') or 0))
            print('  ', s['team'], f"{len(P)}人" if s['checked'] else '未確認', '、'.join(f"{p['player']}[{p['kind']}{' ' + str(p['chance']) + '%' if p.get('chance') else ''}]" for p in P[:6]), '※未確認: ' + '・'.join(miss) if miss and s['checked'] else '')
    for c, t in left.items():
        print('【未確認】', c, '、'.join(dict.fromkeys(t)), '\n   取り先:', ' / '.join(SOURCES.get(c, [])))
    print('警告', d['warnings'] or 'なし')


if __name__ == '__main__':
    main()
