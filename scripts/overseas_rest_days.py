#!/usr/bin/env python3
"""1678回の対象26クラブの、直近の試合日・休養日数・直近14日の試合数を計算する（追加取得なし）。
使い方: python3 scripts/overseas_rest_days.py <基準のUTC日時 例 2026-12-07T13:00> <出力パス>
"""
import datetime
import glob
import json
import sys

KEYS = {'Bayern Munich': 'Bayern', 'Aston Villa': 'Aston Villa', 'Paris Saint-Germain': 'Paris', 'Liverpool': 'Liverpool', 'FC Porto': 'Porto',
        'PSV Eindhoven': 'PSV', 'Atlético Madrid': 'Atl', 'VfB Stuttgart': 'Stuttgart', 'LOSC Lille': 'Lille', 'Feyenoord': 'Feyenoord',
        'FC Barcelona': 'Barcelona', 'Manchester City': 'City', 'Arsenal': 'Arsenal', 'Real Madrid': 'Real Madrid', 'Borussia Dortmund': 'Dortmund',
        'Inter Milan': 'Inter', 'Manchester United': 'Man', 'RB Leipzig': 'Leipzig', 'AS Roma': 'Roma', 'Sporting CP': 'Sporting',
        'Real Betis': 'Betis', 'Como 1907': 'Como', 'SSC Napoli': 'Napoli', 'Club Brugge': 'Brugge', 'Viking FK': 'Viking', 'Slavia Prague': 'Slavia'}
# 'City' は Manchester City 以外（Hull City等）に当たらないよう、別処理
def main():
    now = datetime.datetime.fromisoformat(sys.argv[1]).replace(tzinfo=datetime.timezone.utc)
    events = []
    for f in glob.glob('data/overseas/results/*.json'):
        d = json.load(open(f, encoding='utf-8'))
        for m in d['matches']:
            if not m.get('finished'):
                continue
            t = m.get('kickoffUTC')
            if not t:
                continue
            try:
                ts = datetime.datetime.fromisoformat(t.replace('Z', '+00:00'))
            except ValueError:
                continue
            if ts.tzinfo is None:
                ts = ts.replace(tzinfo=datetime.timezone.utc)
            events.append((ts, str(m.get('home')), str(m.get('away'))))
    out = {}
    for en, k in KEYS.items():
        def hit(n):
            n = n.lower()
            if en == 'Manchester City':
                return 'manchester city' in n
            if en == 'Manchester United':
                return 'manchester united' in n
            return k.lower() in n
        played = sorted({e for e in events if (hit(e[1]) or hit(e[2])) and e[0] <= now})
        if not played:
            out[en] = {'last': None, 'days_since': None, 'games_last_14d': 0}
            continue
        last = played[-1][0]
        out[en] = {'last': last.strftime('%Y-%m-%d'), 'days_since': (now - last).days,
                   'games_last_14d': sum(1 for p in played if (now - p[0]).days <= 14)}
    doc = {'asOfUTC': now.isoformat(), 'note': '結果ファイルの日付から計算。取得できているリーグの試合のみ（スラヴィアは国内未取得）。',
           'clubs': out}
    json.dump(doc, open(sys.argv[2], 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    for en, v in out.items():
        print(f'{en:22s} {v}')

if __name__ == '__main__':
    main()
