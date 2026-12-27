#!/usr/bin/env python3
"""J2・J3百年構想リーグ（2026年2〜6月）の結果をJリーグ公式から集める。本番の計算は data/auto/jleague/ だけを読むので、別フォルダに置く。
Usage: python3 research/j2j3_100y_2026-12-27/fetch.py"""
import calendar, collections, datetime as dt, json, os, sys, time
sys.path.insert(0, 'scripts'); import auto_collect as a, collect_extra as c
OUT = 'data/history/j2j3_100y'
U = 'https://www.jleague.jp/j2/match/search-list/?category=j2j3&startdate={0}-01&enddate={0}-{1}&period=custom'
os.makedirs(OUT, exist_ok=True)
for m in range(1, 8):
    k = f'2026-{m:02}'
    ms = c.parse_jleague(a.get(U.format(k, calendar.monthrange(2026, m)[1]))); time.sleep(1)
    assert ms is not None, k
    ms = [{**x, 'league': 'j2j3'} for x in ms if x['date'][:7] == k and '百年構想' in x['leagueName']]
    print(k, len(ms), collections.Counter(x['state'] for x in ms))
    if ms:
        json.dump({'source': 'https://www.jleague.jp/', 'fetchedAtUTC': dt.datetime.now(dt.timezone.utc).isoformat(timespec='seconds'), 'matches': ms}, open(f'{OUT}/j2j3_{k}.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=0)
