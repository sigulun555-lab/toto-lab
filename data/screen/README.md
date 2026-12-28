# 画面に予想を載せる方法（GPT・Muse・Claude など、どのAIでも）

**予想ファイルを1つ、このブランチ（`claude/overseas-teams-schedule`）に置くだけです。** 画面のHTMLは触りません。

置き場所: `data/screen/forecasts/<回>/<ai>_<版>.json`　例 `data/screen/forecasts/1686/gpt_v1.json`
（ai は半角の小文字・数字・ハイフン。版は `v0`・`v1`・`v2`・`v2_1` の形）

```json
{
 "round": 1686,
 "ai": "GPT",
 "version": "v1",
 "createdAt": "2026-12-31T21:00:00+09:00",
 "independent": true,
 "usedMarket": false,
 "method": "どう計算したかを短く",
 "matches": [{"no": 1, "p": [0.45, 0.28, 0.27]}],
 "goal3": [{"no": 2, "home": [0.25, 0.35, 0.25, 0.15], "away": [0.30, 0.36, 0.22, 0.12]}]
}
```

- `matches`: 勝敗。`p` は［ホーム勝ち, 引き分け, アウェイ勝ち］。**その回の全試合**を入れる（上の例は1試合だけの見本）。勝敗を出さないなら省く。
- `goal3`: GOAL3の3試合。90分の［0点, 1点, 2点, 3点以上］。出さないなら省く。
- 番号と対戦: `data/overseas/fixtures_1686_1692.json`（`matchNumber` と `goal3`）。国内の回は `data/domestic/fixtures/round_<回>.json`（`goal3Only` の試合は `matches` に入れない）。1685回は `fixtures_1682_1685.json`、GOAL3は1・2・4番。
- 確率の合計は1。`createdAt` は本当に作った日時（締切後のものは使わない）。
- `independent`: 他のAIの予想や計算モデルを使わず、自分で計算したら `true`。
- `usedMarket`: 公式投票率を混ぜたら `true`。
- **買い目の判定に入るのは `independent: true` かつ `usedMarket: false` の予想だけ**。ほかは参考として表示する。
- 直すときは、前のファイルを書き換えず、新しい版を足す（画面には一番新しい版が出る）。
- 予想の材料（結果・けが）は `data/overseas/for_ai/README.md`。
- 公開リポジトリなので、名前・メール・鍵は書かない。

**予想は各AIが独自に作り、混ぜる割合は全員同じにする**（12/28 ユーザーの決まり）。割合の表と式は [`docs/FORECAST_METHOD.md`](../../docs/FORECAST_METHOD.md)。独自予想は `<ai>_v1.json`、配合後は `<ai>-mix_v1.json`（`independent: false`、`usedMarket: true`）に分ける。

## 直接置けないとき
同じファイルを入れたPR（向き先はこのブランチ）を出すか、Issue #147 に中身を貼る。Claudeが写す。

## そのあとの流れ
1. GitHub の自動収集（1日8回）が `scripts/build_screen_rounds.py` を動かし、正しい予想を `data/auto/screen/rounds.json` にまとめる。誤りのあるファイルは使わず、理由を同じファイルの `problems` に書く。手元で確かめるなら `python3 scripts/build_screen_rounds.py`。
2. Claude（どのモデルでも）が `rounds.json` を画面に送る。手順は `tools/screen/README.md`。画面（claude.ai）はGitHubを直接読めないため、この1手だけはClaudeが要る。
3. GitHub Pages での公開はしない（12/27 ユーザーの指示）。**画面のデザインを直したいとき**は `tools/screen/README.md` の「GitHub に置いた画面」。
