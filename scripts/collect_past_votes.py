#!/usr/bin/env python3
"""過去の回の公式投票率（販売終了時点）と結果を集める。1件ずつ間隔をあけ、拒否されたら止まる。途中から再開できる。
使い方: collect_past_votes.py <開始回> <終了回> <出力jsonl>"""
import json, os, sys, time
sys.path.insert(0, os.path.dirname(__file__))
import auto_collect as a
s, e, out = int(sys.argv[1]), int(sys.argv[2]), sys.argv[3]
done = {json.loads(l)['round'] for l in open(out, encoding='utf-8')} if os.path.exists(out) else set()
with open(out, 'a', encoding='utf-8') as f:
    for r in range(s, e - 1, -1):
        if r in done: continue
        d = {'round': r, 'votes': {}, 'results': []}
        try:
            d['results'] = [x for x in a.parse_results(a.get(f'{a.RAK}/result/{r}/')) if x]
        except RuntimeError as x:
            if 'HTTP 404' not in str(x): sys.exit(f'stop {r}: {x}')
        except (ValueError, IndexError) as x: d['resultError'] = str(x)
        time.sleep(.7)
        if d['results']:
            for p, (c, w) in a.PRODUCTS.items():
                v, at, bad = a.parse_votes(a.get(a.VOTE.format(c=c, r=r)), w)
                if v: d['votes'][p] = {'at': at, 'issues': bad, 'counts': [x['votes'] for x in v]}
                time.sleep(.7)
        f.write(json.dumps(d, ensure_ascii=False) + '\n'); f.flush()
