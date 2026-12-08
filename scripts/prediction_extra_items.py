#!/usr/bin/env python3
"""Museの定義書（docs/prediction-data-items-spec-2026-12-08.md）の追加項目を、海外1678回形式の予想ファイルから計算する。
元の予想ファイルは変更せず、別ファイルに出力する（追記のみの方針）。
使い方: python3 scripts/prediction_extra_items.py <予想JSON> <出力パス>

定義（2026-12-08 改訂、GPTのレビュー #7510310693 を受けて、モデル単独と提出（30%モデル＋70%市場）を分けて出力）:
- バリュー差分（正式）＝ モデル単独の本命の枠で、モデル単独の確率 − 市場（同じ枠）。Muse推奨の定義。
- 確信ギャップ・確信度帯・引き分け期待値は、モデル単独と提出（ブレンド）の両方を、名前を分けて出力する。
"""
import json
import sys

KEYS = ['home', 'draw', 'away']

def band(p):
    return '60%以上' if p >= 0.60 else ('50〜60%' if p >= 0.50 else ('40〜50%' if p >= 0.40 else '40%未満'))

def gap(v):
    s = sorted(v, reverse=True)
    return round((s[0] - s[1]) * 100, 1)

def main():
    src = json.load(open(sys.argv[1], encoding='utf-8'))
    rows = []
    for m in src['matches']:
        if 'error' in m:
            continue
        bl = [m['blend_30model_70market'][k] for k in KEYS]
        md = [m['model'][k] for k in KEYS]
        mk = [m['market'][k] for k in KEYS]
        im = max(range(3), key=lambda j: md[j])   # モデル単独の本命
        ib = max(range(3), key=lambda j: bl[j])   # 提出（ブレンド）の本命
        lam = m['expectedGoals']['home'] + m['expectedGoals']['away']
        rows.append({
            'matchNumber': m['matchNumber'], 'home': m['home'], 'away': m['away'],
            'modelOnly': {'probPct': {k: round(v * 100, 1) for k, v in zip(KEYS, md)}, 'favorite': KEYS[im],
                          'confidenceGap_pt': gap(md), 'confidenceBand': band(max(md))},
            'submitted': {'probPct': {k: round(v * 100, 1) for k, v in zip(KEYS, bl)}, 'favorite': KEYS[ib],
                          'confidenceGap_pt': gap(bl), 'confidenceBand': band(max(bl))},
            'marketPct': {k: round(v * 100, 1) for k, v in zip(KEYS, mk)},
            'valueDiff_pt': round((md[im] - mk[im]) * 100, 1),                       # 正式：モデル単独の本命の枠、モデル単独−市場
            'valueDiff_submitted_pt_reference': round((bl[ib] - mk[ib]) * 100, 1),   # 参考：提出の本命の枠、提出−市場
            'lambdaTotal': round(lam, 2),
        })
    summary = {
        'expectedDraws_modelOnly': round(sum(r['modelOnly']['probPct']['draw'] for r in rows) / 100, 2),
        'expectedDraws_submitted': round(sum(r['submitted']['probPct']['draw'] for r in rows) / 100, 2),
        'lambdaTotalMean': round(sum(r['lambdaTotal'] for r in rows) / len(rows), 2),
        'carryOver': '未確認',
        'valueDiffPlus10': [r['matchNumber'] for r in rows if r['valueDiff_pt'] >= 10],
        'valueDiffPlus10_submitted_reference': [r['matchNumber'] for r in rows if r['valueDiff_submitted_pt_reference'] >= 10],
    }
    doc = {'round': src['round'], 'source': sys.argv[1].split('/')[-1], 'spec': 'docs/prediction-data-items-spec-2026-12-08.md (Muse)',
           'note': 'バリュー差分の正式定義は、モデル単独の本命の枠での「モデル単独の確率−市場」。提出（モデル30%＋市場70%）側は参考として別名で併記。',
           'matches': rows, 'summary': summary}
    json.dump(doc, open(sys.argv[2], 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print(json.dumps(summary, ensure_ascii=False))

if __name__ == '__main__':
    main()
