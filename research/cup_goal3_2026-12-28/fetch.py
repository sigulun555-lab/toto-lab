"""CL・FA杯(3回戦〜)の過去の試合を、勝敗と合計点の締切前オッズつきで集める（ESPN公開データ。保存先は一時フォルダ、再配布しない）。
../cup_odds_2026-12-27/fetch_cup.py と同じ決まり: 試合中・終了後の値（ID 2000、Live）は除く。使い方: fetch.py <W>/cup"""
import re,sys,json
s=open('research/cup_odds_2026-12-27/fetch_cup.py').read()
def r(a,b):
    global s
    assert s.count(a)==1,a; s=s.replace(a,b)
r("    books={}\n","    books={}; tot={}\n")
r("        s=sum(1/x for x in v)\n        if 1<s<1.25: books[n]=[1/x/s for x in v]\n","""        s=sum(1/x for x in v)
        if not 1<s<1.25: continue
        books[n]=[1/x/s for x in v]
        try:
            g=float(o['overUnder']); w=[dec(o['overOdds']),dec(o['underOdds'])]; q=sum(1/x for x in w)
            if 1<q<1.25 and g*2==int(g*2): tot[n]=[g,1/w[0]/q]
        except Exception: pass
""")
r("ls=ls,books=books,","ls=ls,books=books,tot=tot,")
r("ThreadPoolExecutor(4)","ThreadPoolExecutor(10)")
r("bool(r['books'])) for r in R)","bool(r['books']),bool(r['tot'])) for r in R)")
exec(s)
