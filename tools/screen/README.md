# 画面（totoGOAL 究極予想エンジン）の更新手順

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
