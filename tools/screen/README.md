# 画面（totoGOAL 究極予想エンジン）の更新手順

画面: https://claude.ai/artifact/6ZfEqc4Wrz2trdG7nG8wP9（slug `2d0d0f2e-aece-437a-9bac-ea829805d7c4`、公開）

1. claude-artifacts の `get_artifact` で今の版を確かめ、`read_artifact` で HTML を読む（約460KB。回のデータは `"1684": `〔GOAL3 = g3Rounds〕と `'1684': `〔勝敗 = t13Rounds〕の行。行番号を `offset`/`limit` で絞ると軽い）。
2. 手元に `engine.html` として置き、変える所だけの置き換え（old_text は1回だけ出る文字列）を作る。例: `example_1684_v2_edits.py`（v2の数字）、`example_1684_gpt_edits.py`（GPTの差し替え）。パスは当時の作業場所なので、そのままは動かない。
3. 確認: `engine.html` のあるフォルダで `NODE_PATH=$(npm root -g) node check_goal3.js`、`check_mini.js`。エラー配列が空で、本命・口数・金額が保存した予想と合うこと。横幅が390を超えないこと。
4. `edit_version` で更新する（`shared_live: "public"`、`artifact_title: "totoGOAL 究極予想エンジン"`、`base_version` は直前の版）。小さな置き換えだけにする。拒否されたら最新版を読み直して、自分の変更だけ重ねる。
5. ユーザーに「更新した」と伝え、共有リンクで見る場合は「共有→更新」を案内する。**スクリーンショットは送らず、リンクだけ**でよい。

項目: `market` 投票率、`claude` 配合後、`claudeModel` 計算だけ、`muse`/`museInd`、`gpt`/`gptInd`、`adv` Opus総合（判定に入れない）。`museInd:false` のMuseと、`gptInd` が無いGPTは買い目の判定に入らない。
締切が過ぎた回は、画面の文字を `data/screen_archive/` に保存してから外す。締切前の回が複数あれば全部残し、最初に出すのは締切が一番近い回。
小さな残り: ダブルが0試合のとき、口数の説明が「ダブル 0試合（第）」と出る。
