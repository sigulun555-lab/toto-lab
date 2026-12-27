# 画面（totoGOAL 究極予想エンジン）の更新手順

画面は2つある。
| 画面 | 場所 | だれが直せるか |
|---|---|---|
| GitHub に置いた画面（**GitHub Pages では公開しない。12/27 ユーザーの指示**） | `docs/index.html` | どのAIでも |
| claude.ai（今使っている画面） | 下の「claude.ai の画面」 | ユーザーのClaudeだけ |

## GitHub に置いた画面（`docs/index.html`）
- **1つのファイルで渡す**: `python3 tools/screen/make_single_file.py <保存先.html>`（予想データ入り。使い方は [`SINGLE_FILE_GUIDE.md`](SINGLE_FILE_GUIDE.md)）。
- **予想の数字**: `data/screen/forecasts/` にファイルを置き（[`data/screen/README.md`](../../data/screen/README.md)）、`python3 scripts/build_screen_rounds.py` のあとに上のコマンドで作り直す。HTMLは触らない。
- **デザイン**: `docs/index.html` を直す。
  1. このブランチ（`claude/overseas-teams-schedule`）から新しいブランチを作り、`docs/index.html` だけを直して、このブランチ向きのPRを出す（PRを出せないときは Issue #147 に直したい所を書く）。
  2. 確認: `NODE_PATH=$(npm root -g) node tools/screen/check_site.js`（要 Playwright）。PRでは自動で動く。全部の回が両方のタブに出るか、エラーやおかしな値が無いか、スマホの幅（390）で横にはみ出さないかを見る。
  3. **確認が通り、ユーザーが了承してから取り込む。** 確認を通すために、確認の中身を弱めない。
- 残すもの: id の `mainTabBtn13cmp`・`mainTabBtnGoal3`・`t13Title`・`t13Matches`・`t13Note`・`g3Matches`、属性の `data-t13round`・`data-g3round`・`data-rounds-status`、買い目の判定（`t13Buy()`・`g3Buy()`）、「参考」「仮予想」などの注意書き。的中率を大きく見せる言葉は入れない。
- 公開の画面なので、名前・メール・鍵・外部への送信や計測の仕組みを入れない。

# claude.ai の画面

画面: https://claude.ai/artifact/6ZfEqc4Wrz2trdG7nG8wP9（slug `2d0d0f2e-aece-437a-9bac-ea829805d7c4`、公開）

## 第1685回から: 数字は `rounds.json` だけを差し替える（HTMLは触らない）
**予想の置き方（GPT・Museなど、どのAIでも）は [`data/screen/README.md`](../../data/screen/README.md)。** 画面はGitHubを直接読めない（claude.ai の制限）ので、下の4だけはClaude（どのモデルでも可）が行う。
1. Claudeの予想は `make_round_forecast.py`（v1・v2）か `make_v0.py` で保存する。Opus総合・Muse・GPTは `data/screen/forecasts/<回>/<ai>_<版>.json` に置く（Opus総合は `independent: false`、共有モデルのMuseも `false`、投票率を混ぜたGPTは `usedMarket: true`）。PRやIssueで届いた予想は、中身を変えずに同じ形へ写す。
2. `python3 scripts/build_screen_rounds.py` で `data/auto/screen/rounds.json` を作る。「使えないファイル」が出たら直す（`problems` は空にする）。commit・push する。
3. 確認: 画面のHTMLを `engine.html`、`rounds.json` を同じフォルダに置き、`NODE_PATH=$(npm root -g) node check_rounds.js`。errs が空、NaN が false、w が390。HTMLは claude-artifacts の `read_file` に `paths: ["index.html"]` を渡すと、中身を読み込まずにファイルで保存される。
4. claude-artifacts の `publish_files` で `rounds.json` だけを送る（`files: [{as: "rounds.json", path: …}]`、`slug`、`base_version` は直前の版、`shared_live: "public"`、`artifact_title: "totoGOAL 究極予想エンジン"`）。ほかのファイルは残る。
5. 締切前でいちばん近い回が自動で最初に出る。終わった回は、画面の文字を `data/screen_archive/` に保存してから、`build_screen_rounds.py` の `FIRST` を上げて外す。

HTMLの中に残る第1685回の数字は、`rounds.json` を読めないときの控え（v1・計算だけ）。

## 画面のHTML（見た目・しくみ）を変えるとき、第1684回まで
1. claude-artifacts の `get_artifact` で今の版を確かめ、`read_artifact` で HTML を読む（約460KB。回のデータは `"1684": `〔GOAL3 = g3Rounds〕と `'1684': `〔勝敗 = t13Rounds〕の行。行番号を `offset`/`limit` で絞ると軽い）。
2. 手元に `engine.html` として置き、変える所だけの置き換え（old_text は1回だけ出る文字列）を作る。例: `example_1684_v2_edits.py`（v2の数字）、`example_1684_gpt_edits.py`（GPTの差し替え）。パスは当時の作業場所なので、そのままは動かない。
3. 確認: `engine.html` のあるフォルダで `NODE_PATH=$(npm root -g) node check_goal3.js`、`check_mini.js`。エラー配列が空で、本命・口数・金額が保存した予想と合うこと。横幅が390を超えないこと。
4. `edit_version` で更新する（`shared_live: "public"`、`artifact_title: "totoGOAL 究極予想エンジン"`、`base_version` は直前の版）。小さな置き換えだけにする。拒否されたら最新版を読み直して、自分の変更だけ重ねる。
5. ユーザーに「更新した」と伝え、共有リンクで見る場合は「共有→更新」を案内する。**スクリーンショットは送らず、リンクだけ**でよい。

項目: `market` 投票率、`claude` 配合後、`claudeModel` 計算だけ、`muse`/`museInd`、`gpt`/`gptInd`、`adv` Opus総合（判定に入れない）。`museInd:false` のMuseと、`gptInd` が無いGPTは買い目の判定に入らない。
締切が過ぎた回は、画面の文字を `data/screen_archive/` に保存してから外す。締切前の回が複数あれば全部残し、最初に出すのは締切が一番近い回。
小さな残り: ダブルが0試合のとき、口数の説明が「ダブル 0試合（第）」と出る。
