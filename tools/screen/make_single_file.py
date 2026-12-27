#!/usr/bin/env python3
"""画面を1つのHTMLファイルにまとめる（予想データをHTMLの中に入れる）。どこに置いても、開くだけで動く。

使い方（リポジトリの一番上で）: python3 tools/screen/make_single_file.py <保存先.html> [rounds.json の場所]"""
import json, sys
out, src = sys.argv[1], (sys.argv[2:] or ['data/auto/screen/rounds.json'])[0]
d = json.load(open(src, encoding='utf-8'))
esc = lambda v: json.dumps(v, ensure_ascii=False, separators=(',', ':')).replace('<', '\\u003c')
rows = ',\n'.join(f'{esc(no)}:{esc(r)}' for no, r in d['rounds'].items())
block = f'''
    <!-- ▼▼▼ 予想データ ここから ▼▼▼ 更新するときは、下の {{ から }} までを新しい rounds.json の中身に入れ替えるだけ。ほかは触らない -->
    <script type="application/json" id="roundsData">
{{"rounds":{{
{rows}
}}}}
    </script>
    <!-- ▲▲▲ 予想データ ここまで ▲▲▲ -->
'''
html = open('docs/index.html', encoding='utf-8', newline='').read()
assert html.count('<body>') == 1 and 'id="roundsData">' not in html
open(out, 'w', encoding='utf-8', newline='').write(html.replace('<body>', '<body>' + block, 1))
