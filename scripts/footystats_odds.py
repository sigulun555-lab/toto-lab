#!/usr/bin/env python3
"""J2・J3の試合前オッズ（FootyStatsの無料公開ページ）を読む。標準ライブラリのみ。
この環境やGitHubの自動実行からは直接取れないので、Claudeが web_fetch（full_content）で下の2ページを取り、保存されたJSONを make_round_forecast.py に --jodds で渡す。
  https://footystats.org/japan/j2-league/odds   https://footystats.org/japan/j3-league/odds
「これからの試合」の欄だけを読む。終わった試合の欄（Past Odds）は使わない。ページの生データはリポジトリに置かない。
使い方（中身の確認）: python3 -I scripts/footystats_odds.py <JSON> [<JSON> ...]"""
import datetime as dt, json, re, sys

URL = {'j2-league/odds': 'J2', 'j3-league/odds': 'J3'}
START, END = 'Betting Odds For Next Fixtures', 'Past Odds'
NAME = dict(x.split('=') for x in (
    'Albirex Niigata=アルビレックス新潟|Biwako Shiga=レイラック滋賀FC|Blaublitz Akita=ブラウブリッツ秋田|Consadole Sapporo=北海道コンサドーレ札幌|Ehime=愛媛FC|Fujieda MYFC=藤枝MYFC|'
    'Fukushima United=福島ユナイテッドFC|Gainare Tottori=ガイナーレ鳥取|Gifu=FC岐阜|Giravanz Kitakyushu=ギラヴァンツ北九州|Imabari=FC今治|Iwaki=いわきFC|Jubilo Iwata=ジュビロ磐田|'
    'Kagoshima United=鹿児島ユナイテッドFC|Kamatamare Sanuki=カマタマーレ讃岐|Kataller Toyama=カターレ富山|Kochi United=高知ユナイテッドSC|Matsumoto Yamaga=松本山雅FC|Montedio Yamagata=モンテディオ山形|'
    'Nara Club=奈良クラブ|Oita Trinita=大分トリニータ|Omiya Ardija=RB大宮アルディージャ|Osaka=FC大阪|Parceiro Nagano=AC長野パルセイロ|Renofa Yamaguchi=レノファ山口FC|Roasso Kumamoto=ロアッソ熊本|'
    'Ryūkyū=FC琉球|Sagamihara=SC相模原|Sagan Tosu=サガン鳥栖|Shonan Bellmare=湘南ベルマーレ|Tegevajaro Miyazaki=テゲバジャーロ宮崎|ThespaKusatsu Gunma=ザスパ群馬|Tochigi=栃木SC|Tochigi City=栃木シティ|'
    'Tokushima Vortis=徳島ヴォルティス|Vanraure Hachinohe=ヴァンラーレ八戸|Vegalta Sendai=ベガルタ仙台|Ventforet Kofu=ヴァンフォーレ甲府|Yokohama=横浜FC|Zweigen Kanazawa=ツエーゲン金沢').split('|'))


def parse(doc, today):
    """web_fetch の結果 → ({(リーグ, ホーム, アウェイ): オッズ}, 注意)。today より前の試合は捨てる。"""
    out, warn = {}, []
    for r in doc['results']:
        lg = next((v for k, v in URL.items() if k in r['url']), None)
        if not lg:
            continue
        t = (r.get('full_content') or '\n'.join(r.get('excerpts') or [])).replace('\\', '')
        if START not in t:
            warn.append(f'{lg}: オッズのページに「これからの試合」の欄が無い'); continue
        L = [x.strip() for x in t.split(START, 1)[1].split(END, 1)[0].split('\n') if x.strip()]
        got, n, day = str(r.get('acquired_at') or '')[:10], 0, None
        for i, x in enumerate(L):
            if re.fullmatch(r'[A-Z][a-z]+ \d+, 20\d\d', x):
                day = dt.datetime.strptime(x, '%B %d, %Y').date(); continue
            m = re.match(r'\[(.+?)(?: \d\.\d\d)? vs (?:\d\.\d\d )?(.+?)\]\(', x)
            if not m:
                continue
            o = [float(z) for z in L[i + 1:i + 4] if re.fullmatch(r'\d+(\.\d+)?', z)]
            s = sum(1 / z for z in o if z > 1)
            if m[1] not in NAME or m[2] not in NAME:
                warn.append(f'{lg} オッズのチーム名を照合できない: {m[1]}−{m[2]}')
            elif day is None or len(o) != 3 or min(o) <= 1 or not 1 < s < 1.25:
                warn.append(f'{lg} オッズを読めない: {m[1]}−{m[2]}')
            elif day >= today:
                out[lg, NAME[m[1]], NAME[m[2]]] = {'source': 'FootyStats', 'date': day.isoformat(), 'acquiredAt': got, 'odds': o, 'prob': [round(1 / z / s, 5) for z in o]}; n += 1
        if not n:
            warn.append(f'{lg}: これからの試合のオッズがまだ無い')
        elif not got or (today - dt.date.fromisoformat(got)).days > 2:
            warn.append(f'{lg}: オッズのページが古い（取得日 {got or "不明"}）。取り直すこと')
    return out, warn


if __name__ == '__main__':
    for f in sys.argv[1:]:
        o, w = parse(json.load(open(f, encoding='utf-8')), dt.datetime.now(dt.timezone(dt.timedelta(hours=9))).date())
        for k, v in o.items():
            print(*k, v['date'], v['odds'])
        print(len(o), '試合', '注意', w or 'なし')
