#!/usr/bin/env python3
"""Museの定義書（docs/prediction-data-items-spec-2026-12-08.md）の追加項目を、海外1678回形式の予想ファイルから計算する。
元の予想ファイルは変更せず、別ファイルに出力する（追記のみの方針）。
使い方: python3 scripts/prediction_extra_items.py <予想JSON> <出力パス>
"""
import json
import sys

def band(p):
    return '60%以上' if p >= 0.60 else ('50〜60%' if p >= 0.50 else ('40〜50%' if p >= 0.40 else '40%未満'))

def main():
    src = json.load(open(sys.argv[1], encoding='utf-8'))
    rows = []
    for m in src['matches']:
        if 'error' in m:
            continue
        keys = ['home', 'draw', 'away']
        bl = [m['blend_30model_70market'][k] for k in keys]
        md = [m['model'][k] for k in keys]
        mk = [m['market'][k] for k in keys]
        i = max(range(3), key=lambda j: bl[j])  # 本命＝提出した確率（ブレンド）の最大
        srt = sorted(bl, reverse=True)
        lam = m['expectedGoals']['home'] + m['expectedGoals']['away']
        rows.append({
            'matchNumber': m['matchNumber'], 'home': m['home'], 'away': m['away'],
            'favorite': keys[i],
            'ownProbPct': {k: round(v * 100, 1) for k, v in zip(keys, bl)},
            'marketPct': {k: round(v * 100, 1) for k, v in zip(keys, mk)},
            'valueDiff_pt': round((bl[i] - mk[i]) * 100, 1),  # 定義書どおり：提出した確率（本命の枠）− 市場（同じ枠）
            'valueDiff_modelOnly_pt_reference': round((md[i] - mk[i]) * 100, 1),
            'lambdaTotal': round(lam, 2),
            'confidenceGap_pt': round((srt[0] - srt[1]) * 100, 1),
            'confidenceBand': band(srt[0]),
        })
    summary = {
        'expectedDraws': round(sum(r['ownProbPct']['draw'] for r in rows) / 100, 2),
        'lambdaTotalMean': round(sum(r['lambdaTotal'] for r in rows) / len(rows), 2),
        'carryOver': '未確認',
        'valueDiffPlus10_modelOnly_reference': [r['matchNumber'] for r in rows if r['valueDiff_modelOnly_pt_reference'] >= 10],
        'valueDiffPlus10': [r['matchNumber'] for r in rows if r['valueDiff_pt'] >= 10],
    }
    doc = {'round': src['round'], 'source': sys.argv[1].split('/')[-1], 'spec': 'docs/prediction-data-items-spec-2026-12-08.md (Muse)',
           'note': 'バリュー差分は定義書どおり「提出した確率（本命の枠）− 市場（同じ枠）」。モデル単独との差は参考として別項目に併記。市場は予想ファイルに記録された値。',
           'matches': rows, 'summary': summary}
    json.dump(doc, open(sys.argv[2], 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print(json.dumps(summary, ensure_ascii=False))
    for r in rows:
        print(r['matchNumber'], r['favorite'], r['valueDiff_pt'], r['valueDiff_modelOnly_pt_reference'], r['lambdaTotal'], r['confidenceGap_pt'], r['confidenceBand'])

if __name__ == '__main__':
    main()
