# 全GitHub作業 引き継ぎ書（別AI向け・toto以外を含む）

- 作成日: 2026-12-26（JST）
- 状態基準: 2026-12-26 13:14 JST前後にGitHub APIで確認
- 目的: totoだけでなく、ユーザーがGitHub経由で依頼した全プロジェクトの過去作業・現在状態・安全制約・次の作業を、新しいAI/開発者が誤解せず引き継ぐための記録
- 対象リポジトリ調査: 2026-12-26にsigulun555-lab所有のインストール済みリポジトリを検索し、claude / gpt / toto-lab / win5-lab / job_workの5件を確認。以下はtoto以外の作業も含む。
- この文書自体は記録のみ。本番モデル・予測・既存ログを変更しない。

> **重要:** この文書の「現在」は上記確認時点のスナップショット。着手時には必ずGitHubのmain、PR、Issue、Actionsを再取得すること。古い状態を現在状態として扱わない。

---

## 0. 最重要ガードレール

1. 本番モデル・本番予測・アプリUI・市場重みを、ユーザーの明示承認なしに変更しない。
2. mainへ直接pushしない。専用branch→PR→CI確認→ユーザー判断の順で行う。
3. 既存のpredictions/*.jsonl、結果ログ、市場スナップショットは上書き・削除・再構成しない。追記専用。修正は新しいpredictionIdと正しいrevisionOfを持つ別レコードで保存。
4. 予測時刻を遡及させない。締切後に締切前予測を作り直さない。欠損した締切前データを後日の値で埋めない。
5. 公式投票率は公式サイトを直接取得した場合のみ「公式」と記録。二次ソースは二次ソースと明記。投票率は投票参加割合であり、校正済みの結果確率と同一視しない。
6. 取得できない情報は「未取得」「未確認」と明記。「該当情報なし」と断定しない。
7. Claude/Muse/GPTの予測を混ぜる場合は、入力・モデル・重み・生成時刻・対象商品を明示。実験的な重みを本番設定と混同しない。
8. PRがopen/mergeableでも、CI失敗やレビュー未完了なら採用済みと扱わない。自動マージしない。
9. toto13（13試合1/X/2）、mini toto A/B（各5試合1/X/2）、totoGOAL3（3試合×両チームの0/1/2/3+）、totoGOAL2は別商品・別スキーマ。相互に混ぜない。
10. APIキー、Secrets、トークンをコード・Issue・PR・ログへ書かない。

## 1. リポジトリの役割

### sigulun555-lab/gpt
- GPT側の予測アプリ、model.js、自動データ更新、data/status.json、data/predictions.json、GitHub Pages。
- 現行workflow: .github/workflows/update-predictions.yml
- 現行構成: npm test → npm run update → artifact保存 → 成功時にdata/をcommit/pushしてmain更新 → Pages deploy。
- scheduleはUTC cron 17 */6 * * *（6時間ごと、分17）。
- **重要な未解決安全課題:** PR #28は定期更新をPR-onlyに変更し、直接main pushとこのworkflowからのPages deployを除く提案。2026-12-26確認時点でOPEN/UNMERGED。main上の現行workflowは依然として直接push構成。PR #28をレビューし、ユーザー承認なしにmergeしない。PR本文ではmain branch protectionの確認は未了。
- GPT main確認時SHA: 751e1a66eaa6a969521c2cfb5ed00401e7bd2a90。

### sigulun555-lab/toto-lab
- GPT/Claude/Museの比較・予測ログ・結果ログ・スキーマ・採点・チーム名辞書・市場スナップショット・共同研究ボード。
- READMEではルート直下が正式基盤。旧toto_compare/は重複系統で、既存機能はルートへ統合済み。旧toto_compare/を主系統として使わない。
- 公式チーム名辞書はdata/teams.json（60クラブ）。曖昧な略称を推測で解決しない。
- toto-lab main確認時SHA: d52f4f74427f90ba1f76ba234295aa42c022a68b。直近main commitはClaudeによる第1684回mini toto V1/GOAL3 V1の記録（2026-12-25T13:11:02Z）。
- main branch API表示はprotected=false。保護設定を前提にしない。

### sigulun555-lab/win5-lab
- WIN5予測・B2研究・レースデータ監査・共同検証。
- main確認時SHA: 1d535880b3b1c460252422200a358f3635faedbf（2026-10-31時点のmain commit情報）。
- B2検証は実験専用。本番Bモデル・購入判定を無断変更しない。

### sigulun555-lab/job_work
- GitHub上で確認できたREADMEは「副業」のみ。今回のtoto/WIN5作業の主要リポジトリではない。

---

## 2. toto-labのデータ構造

### 通常toto13 / mini toto
- スキーマ: schemas/prediction.schema.json
- 1レコード＝1試合。確率キーは"1"=ホーム勝ち、"0"=引き分け、"2"=アウェイ勝ち。
- 通常toto13は13試合。mini toto A組/B組は対象カードの5試合を分けて保存。
- 保存入口: scripts/save_prediction.js。内部でvalidate_prediction.jsを利用し、スキーマ・締切・predictionId重複・チーム名解決を確認して追記。
- 採点: scripts/score_predictions.js。結果はresults/*.jsonlに別保存。
- Brierは3クラス二乗誤差合計（除算なし）。brierConventionはsum-of-3-squares (no division)。他のBrier定義と直接比較しない。

### totoGOAL3
- スキーマ: schemas/prediction_goal3.schema.json
- 1レコード＝1試合の片側チーム。1試合につきhome/awayの2レコード。3試合なら6レコード。
- 確率キーは"0","1","2","3"（3点以上を3にまとめる）。
- team/opponent/isHomeを使用。状況キーはteamStatus/opponentStatus。
- 保存: scripts/save_prediction_goal3.js、検証: scripts/validate_prediction_goal3.js、採点: scripts/score_predictions_goal3.js。
- GOAL3のBrierは4クラス二乗誤差合計（除算なし）。1X2と同じ数値定義ではない。
- 結果は1X2と同じresults/*.jsonlを共用。GOAL3専用結果ログは作らない。
- 共通テスト: npm test、チーム辞書テスト: npm run check:teams。

### 追記・revision
- predictionConfirmedAt、deadlineAtはUTC ISO8601。
- predictionConfirmedAt >= deadlineAtは締切後なので保存拒否。
- predictionId重複は拒否。
- 修正時は新規ID＋revisionOfで元記録を参照し、古い行を残す。
- 市場スナップショットも時刻ごとの別ファイル・別行で保存。過去値を更新しない。

---

## 3. totoGOAL3 第1668回の過去監査

第1668回は締切済み。**締切前予測を再計算・再生成しない。** この節は監査履歴として扱う。

### GPT→toto-lab同期
- PR #47: GPT mainの第1668回スナップショット（2026-10-30T12:52:09.651Z、2026-10-30T22:17:02.481Z）を追記同期。mainにあった30行を保持し12行追加、42行、重複IDなし、最新6チームの確率一致を確認。PR #47は2026-11-03にMERGED。
- PR #52: round1668の未解決予測数をモデル別に検証するテスト修正案。2026-11-03にCLOSEDだがMERGED=false。現在のmainテストはその後更新されているため、PR #52を現在の修正済みコードとみなさない。
- PR #56: 通常toto13のGPT V1/V2 13試合ずつの記録。2026-11-12にMERGED。
- PR #57: 第1668回チームニュースを用いたV1/V2 revision。2026-11-12にMERGED。手動xG差分は未校正ヒューリスティック。過去記録の存在は本番採用を意味しない。公式先発が未確認だった時点の暫定改訂。
- PR #81: 精度改善の共同検証・研究報告。2026-11-04にMERGED。PR本文には本番変更を含まないと記載。マージ済み＝本番モデル採用ではない。
- PR #82: GPT→toto-lab同期PR。2026-11-04にMERGED。
- PR #55: 公式GOAL3投票率スナップショットのアーカイブ。2026-12-26確認時点でOPEN/UNMERGED。
  - 公式ページ表示05:30 JST、実取得06:23:17 JST（53分17秒差）
  - 公式ページ表示06:54 JST、実取得07:23:38 JST（29分38秒差）
  - 6チームの投票数合計114,116／117,086、各割合合計100%
  - 表示時刻と取得時刻に差があるため、取得時点のライブ値とは扱わない。
  - PR #55のスナップショットはPRブランチ上。mainに入ったと断定しない。二次ソースを公式値にしない。
- 第1668回GPT V1のmainログはpredictions/round_1668_ChatGPT_goal3.jsonl。確認時点で6レコードのpre-deadline Poisson baseline（predictionConfirmedAt 2026-10-28T22:33:30.811Z）を確認。
- 旧ログの履歴・市場データ欠損は後知恵で補完しない。

### round1666採点・テスト
- mainのtests/test_round_1666_goal3_score.jsはround1666の採点値を固定比較するほか、round1668のモデル別6 team-side snapshot・revision chain・結果カバレッジを検証。
- 現行テストのround1666期待値:
  - gpt-poisson-goal-dist-v1: n=6, accuracy=0.5, Brier=0.8260656687725119, LogLoss=1.6533149956306354
  - shrinkage-poisson-lambda10-2026only-v1: n=6, accuracy=0.5, Brier=0.7929294583333334, LogLoss=1.533323409593429
- 現行テストのround1668はactive model/versionごとに6レコードを要求。GPT V1、GPT V2 market-blend、Claude V1の3系列・計18 active team-side recordsを前提とするコメントがある。
- 過去のCIエラー12 !== 6は、複数モデルの12件を単一モデル6件として数えた古いテストの問題だった。PR #52は修正案としてcloseされたが未merge。現行mainのテストは別途改訂されている。
- 最新同期workflowの失敗がこの古い12 !== 6と同じ原因だと断定しない。実際の失敗ログを取り、失敗したassertionを特定すること。

### GOAL3シュリンケージ研究（本番未採用）
- 2026-11-04時点の固定λ=10検証:
  - 2026 only n=760: shrinkage MLE Brier 0.759448 / LogLoss 1.411676、empirical Brier 0.751571 / LogLoss 1.387367。
  - 2025+2026 n=760: shrinkage Brier 0.736243 / LogLoss 1.362961、league mean Brier 0.736577 / LogLoss 1.361040、empirical Brier 0.737987 / LogLoss 1.362939。
  - 固定λ=10の優位は未確立。
- nested expanding-window外側3foldはλ=100/30/10と変動。fold別選択候補のpooled 382 team-side Brier 0.723133 / LogLoss 1.329414だが、固定λ=10結果ではなく信頼区間未算出。
- 研究用V0候補はshrinkage-MLE λ=10固定。本番Poisson・市場重み・保存済み予測を変更しない。
- GPT PR #20はk=6 vs k=10の前向きshadow比較でOPEN/UNMERGED。事前登録protocolに従い、所定の件数・95% CI条件を満たすまで優劣を断定しない。

---

## 4. toto-labの同期自動化・現在の障害（2026-12-26確認）

### workflow
- ファイル: .github/workflows/sync-gpt-goal3.yml
- schedule: 17 * * * *（毎時17分）
- workflow_dispatchも有効。
- GPT mainのdata/predictions.jsonをcheckoutし、toto-labの既存同期PR branchを復元してからappend-only同期。同期テスト→npm test→npm run check:teams→PR作成/更新の順。
- 同期PR branch: automation/sync-gpt-goal3
- PR #103: sync: latest GPT totoGOAL3 forecast、OPEN/UNMERGED。最後のPR commitは2026-12-18T09:46:02Z。2026-12-26時点でPR #103に第1684回GPT記録が含まれることは未確認。新しいround1684同期がmainに入っていないことは、mainの予測ディレクトリにChatGPT round1684 GOAL3ファイルが無いことから確認。
- 2026-10-31の手動実行#1（13秒成功）は定期schedule成功とは区別する。

### 直近Actions
- 最新確認 run #177 / ID 51876156659（2026-12-26T01:15:25Z、JST 10:15:25）: FAILURE。
  - checkout、既存PR snapshot復元、GPT source checkout、同期処理、同期専用テストは成功。
  - Run repository regression tests on synchronized data（npm test）がFAILURE。
  - npm run check:teamsとPR作成/更新はSKIPPED。
  - 失敗assertionの全文はこの監査で未取得。ログを取得して原因を確定すること。
- 直前run #51844488852（12/25 20:36Z）、#51802397509（12/25 14:50Z）、#51738249432（12/25 06:17Z）も同じstep 8で失敗。各回でsync専用テストは成功し、npm testで止まっている。
- したがって「同期完了」と報告しない。同期step成功と回帰テスト/PR更新成功は別。
- PR #103の最新head/check statusを毎回確認。新しいroundのsnapshotを入れる場合、6 team-side probability vector、旧行保持、predictionId重複、revisionOf、CIを検証。
- PR #103のmergeはユーザー承認なしに行わない。

---

## 5. 最新の開催回（第1684回）— 引き継ぎ時点の重要事項

2026-12-26 13:14 JST前後の実ファイル確認。

### 商品と締切
- toto-lab main上のClaude記録は「第1684回 mini toto A/B + totoGOAL3」。通常toto13の開催回として扱わない（Claudeの記録notesにも「通常toto13の開催なし」と明記）。
- deadlineAt: 2026-12-26T10:00:00Z = 2026-12-26 19:00 JST。
- Claude main commit: d52f4f74427f90ba1f76ba234295aa42c022a68b。
- Claude mini toto V1: predictions/round_1684_Claude.jsonl 10行（A/B合計10試合）、blob SHA 50d2190f4c696a046be25600bdd6622a00c4a18c。
- Claude GOAL3 V1: predictions/round_1684_Claude_goal3.jsonl 6行（3試合×home/away）、blob SHA a2cb51cf5074784fa92f5d39c125815c5083a818。
- 両方のpredictionConfirmedAtは2026-12-25T13:08:47Z（2026-12-25 22:08:47 JST）、締切前。Claude notesはapp predictScore()出力と記録。
- GPT側mini totoの第1684回予測ログはmainのpredictions/に見当たらない（2026-12-26確認時点）。GPTのmini A/B V1/V2を作成するなら、既存のcanonical関数・実行環境・入力・保存スキーマを先に確認し、代替ロジックで正式V1と称さない。

### GPT GOAL3の現行snapshot
- GPT main data/status.jsonとdata/predictions.json:
  - round=1684
  - generatedAt=2026-12-25T22:51:31.563Z（2026-12-26 07:51:31.563 JST）
  - deadline=2026-12-26T19:00:00+09:00
  - 3 fixtures / 6 team-side targets
  - lastError=null
  - warning: 負傷・欠場・出場停止情報は未取得。baseline modelで的中保証なし。
  - source history total=636 matchesだが、今回の海外6 team-sideそれぞれのhistoryHomeMatches/historyAwayMatchesは0。
  - 6 sideの確率ベクトルはhome側1種類・away側1種類の計2種類のみで、3試合すべて同じhome vector、同じaway vectorが繰り返されている。チーム別履歴0件のfallback挙動とみられるが、理由はソースコードを追って確定する。
- GPT main最新workflow run #51860103326（2026-12-25T22:51:22Z）ではupdate jobとdeploy jobの両方がSUCCESS。GPT mainのデータ更新自体は成功。
- toto-lab mainにpredictions/round_1684_ChatGPT_goal3.jsonlは未確認（ファイル不存在）。toto-lab同期workflowが失敗しているため未同期。
- GPTのこのroundのV1をClaude V1と比較する際、同じベクトルが3試合に反復される点と、各チームの履歴0件を重大な制約として明示する。これをチーム別に学習した予測と説明しない。
- injury/suspension/availability/official XIは未取得。確認済みと表現しない。

### bookmaker odds提案（Issue #90）
- Claudeが2026-12-22に海外mini toto向け「得点モデル30%をbookmaker oddsへ置換、公式投票率70%」を提案。
- その後Claude自身が再検証し、第1684/1685回への適用提案を撤回。両回は全試合Premier Leagueで、Premier Leagueではodds優位を確認できなかったため。
- 911試合の広い欧州リーグ比較はodds優位が示唆されたが、Premier League限定では改善が確定していない。
- **第1684/1685回へbookmaker oddsを採用しない。** 並行研究を行う場合もユーザー承認と事前登録が必要。市場重みや本番V1を変更しない。
- Issue #90はOPEN、67 comments、最新更新2026-12-22。

---

## 6. toto-lab共同研究・未完了Issue

### Issue #147 — 予想改善 共同ボード（2026-11-30〜）
- URL: https://github.com/sigulun555-lab/toto-lab/issues/147
- OPEN、2026-12-24更新、176 comments。
- PR #81はMERGED済みのため、共同ボード上でも今後の作業はIssue #147で管理。
- 本番予想・モデル・市場重み変更なし。mainへ直接pushなし。予測ログは追記のみ。PRのmerge/close/本番採用はユーザー判断。
- toto13研究候補: 市場の結合方法・重み、負傷欠場係数、λの縮小、引分補正、リーグ別得点ベースライン、Window-20 shadow、チームニュース由来xG補正、温度補正・時間減衰。
- GOAL3研究候補: k=6 vs k=10、k=0 shadow、市場情報の前方保存・market blend、チーム名/結果データ正規化、Poisson残差/negative binomial等の代替分布。
- ボード記載時点で本番採用0件。k=6/k=10/k=0の有効締切前record件数は監査未確定で、推測して件数を埋めない。
- 95% CIでペア差上限が0未満の場合のみ改善と判定。LogLoss/Brierは別々に評価。母集団・件数・開催回を明記。

### Issue #23 — GPT単独作業ログ・Claude確認事項
- URL: https://github.com/sigulun555-lab/toto-lab/issues/23
- OPEN、最新更新2026-12-12。
- GOAL3過去結果・予測・市場snapshotのデータ不足、モデルの定義、公式市場値の保存方法、Claudeとの仕様照合の記録。
- Claude返信は内容と対象質問を確認してから「回答済み」とする。コメントがあるだけで全論点解決としない。

### Issue #90 — Claude/GPT/Muse共同議論
- URL: https://github.com/sigulun555-lab/toto-lab/issues/90
- OPEN、67 comments。odds提案の撤回を確認済み（上記）。
- Jリーグ公式xG/xGAの節別保存案、Dixon-Coles・較正の検証分担なども記録。Claude側は公式累計xG/xGAを保存していないと回答。Muse側の取得URL/項目案はあるが、取得可否・更新時刻・実際の保存は別途確認する。

---

## 7. toto-labの現在OPENなPR（2026-12-26確認）

- #103 sync: latest GPT totoGOAL3 forecast — OPEN/UNMERGED。自動同期用。scheduleのnpm test失敗でPR更新stepがskipされる状態。main直接書き込みなし。
- #55 data: archive official round 1668 GOAL3 vote snapshots — OPEN/UNMERGED。古い公式表示時刻のsnapshot。live data扱いしない。
- #164 第1681回 mini toto選択予想のarchive — OPEN/UNMERGED。選択と暫定確率の文書で、採点用JSONLではない。
- #166 第1682回 GPT toto13 provisional V1 — OPEN/UNMERGED。canonical predictorの正式出力ではなく、研究用Poisson暫定再現。負傷・先発未確認。
- #167 第1682回 ChatGPT GOAL3 V2 — OPEN/UNMERGED。Claude V1 70%＋公式市場30%。GOAL3市場weight未校正。
- #168 第1682回 mini toto A/B ChatGPT V1/V2 — OPEN/UNMERGED。GPT V1はprovisional Poisson、Claude V1 20%＋市場30%等の実験的blend。重み未校正。
- #169 第1682回 Claude V1 + official market V2 — OPEN/UNMERGED。toto13/mini A/B/GOAL3を含む。toto13 match 7はClaude recordなしのためmarket-onlyと明記。70/30はheuristic。
- #170 第1683回 ChatGPT independent GOAL3 V1 — OPEN/UNMERGED。6 records、source GPT generatedAt 2026-12-23 08:03:05 JST。branch gpt/round-1683-goal3-v1-20261223T005411Z。CI validate FAILURE（run #51213233227、job #158184827199）。PR本文の記録ではhistory 636 rows through 2026-12-19、community mirror。チーム別injury/lineupは未取得。mainへ未反映。
- PR #47はMERGED済み。#52はCLOSED/UNMERGED。#56/#57/#81/#82はMERGED済み。

PRがOPENであることは採用・正しさを意味しない。CI・差分・依存PR・mainとの競合を再取得してから判断する。

---

## 8. GPTリポジトリの主要OPEN PR（2026-12-26確認）

以下は検索時点でOPEN。実際に作業する前に各PRの最新head・checks・依存関係・差分を再取得する。

- #28 safety: scheduled toto refreshをPR-only workflowへ変更（main直pushをやめる重要な安全PR。未merge）。
- #20 GOAL3 prospective shadow: k=6 vs k=10（本番Poissonとは別の研究runner。protocol条件を維持）。
- #35 Draft independent GPT toto V2 regularized model。
- #34 Draft research-only regularized GPT V1 candidate。
- #33 totoGOAL2を自動pipelineへ追加。
- #31 / #30 toto13 Window-20 shadow（#31 OPEN、#30 CLOSED）。
- #18 isolated toto13 shadow runner。
- #29 separate toto13 Window-20 shadow protocol。
- #24 GOAL3 prospective scoring provenance。
- #25 non-destructive prediction ledger v1 adapter。
- #27 fail-closed prediction integrity guards。
- #26 runtime data-quality/probability/provenance guards。
- #23 guarded GOAL3 prospective shadow dispatch。
- #19 GOAL3 shrinkage penalty k-sweep validation。
- #17 league-adaptive shrinkage V1 vs V0 experiment。
- #16 competition-shrinkage benchmark for toto1668。
- #13 GOAL3 V2 market-blend helper（production未接続）。
- #5 GOAL3 fixture parsing/prediction-free fixture feed。
- #3 historical data extension/model benchmark、#2 reproducible data-quality audit/model benchmark。

完了済みとして確認できるPRには、#15 official GOAL3 feed/failed refresh guard、#14 GOAL3 nested validation、#12/#11 nested validation、#10/#9 backtest verification、#8 UI regression tests、#7 leakage-safe backtest、#6 fixture parsing separation、#4 fixture count derived from round、#1 team aliases/shared score ratesなどがある。各PRのmerge stateは作業開始時に再確認。

### GPT mainの現行workflowと直近状態
- .github/workflows/update-predictions.yml schedule 17 */6 * * *、Node 22、テスト後にnpm run update、成功時はmainへdata commit/push、Pages deploy。
- 最新成功run #51860103326（2026-12-25T22:51:22Z）updateとdeployの両jobがSUCCESS。
- 直近10run中、#51457844499（2026-12-23T22:53:57Z）はFAILURE。他の後続runは成功。失敗理由の詳細はこの引き継ぎ監査では未取得。
- 予測データの取得元はk-addtimes/jleague_open_dataのcommunity mirror。official toto target pageは別sourceとして記録。community mirrorをJリーグ公式データと呼ばない。

---

## 9. WIN5-lab / B2研究の引き継ぎ

### B2 cache/performance
- PR #1（2026-10-29 MERGED）: conditional-logit fittingのvectorize。事前登録grid/objective/regularization/foldsは維持。Python race loopをvectorize。
- PR #3（2026-10-30 MERGED）: default branchから手動B2 benchmark workflowを起動できるようにした。
- PR #4（2026-10-30 MERGED）: 同一run・同一pinned dataset/runnerでcached vs uncached fitを比較するworkflow。NumPy/SciPy version・single-thread環境を固定。これは比較workflowであり、production B model変更ではない。
- PR #2 perf: cache B2 fit designs and expose grid progress — OPEN/UNMERGED。
  - cache identityはordered race IDs/candidate spec/kのSHA256。cache arrayはread-only。capacity 24。
  - 以前の6-entry cacheの実測は参考値のみ。
  - 旧full fitは完了したが、旧comparatorの浮動小数差（約1e-10〜1e-9）で失敗。現在の比較許容差は1e-8。input hash、row count、fold structure、key equalityは緩和していない。
  - **現行24-entry実装での新しいfull historical benchmarkが必要。** これが終わるまで最終性能/等価性を断定しない。
  - B2予測性能改善や本番採用は証明されていない。
- PR #13 WIN5 market-edge adjusted recent speed index experiment — OPEN、研究文書のみ。
- PR #14 2026-12-13 WIN5 race-card checkpoint — OPEN。73頭の全過去4走/馬番/枠/ペース等が未確認のため、独立GPT予測・買い目は含まない。
- 過去のWIN5 B2監視期限は2026-10-30 23:59 JST。以後のB2監視タスクは終了扱い。再開依頼があった場合のみ、現在のmain/Actions/artifactsを再取得する。
- PR #2/#13/#14などのmergeを無断で行わない。

---

## 10. 現在の自動タスクと監視方針

- 2026-12-26時点で、ChatGPT側の有効自動タスクとして記録されているのは「toto予測・同期監視」（Task ID 6ae15a0e88e081918e662f00dc7dfbd3）。毎時13分（JST）にGitHubを確認し、意味のある進捗・障害・ユーザー操作が必要な場合だけ報告する設定。
- このChatGPTタスクとGitHub Actionsは別物。GitHub Actionsはgpt repoで6時間ごと、toto-lab同期workflowで毎時17分。
- WIN5 B2監視は期限終了済み。
- 監視は実際のGitHubデータを毎回再取得する。前回の要約・この文書だけを根拠に「現在も成功」「現在も失敗」と断定しない。
- 「何も変化なし」の時はユーザーに不要な通知を出さない。
- この引き継ぎ資料作成作業は一回限り。文書・PRを完成・検証したら終了し、引き継ぎ文書作成用の新しい定期タスクは作らない。既存toto監視タスクはユーザーの別途指示なしに停止しない。

---

## 11. 次のAIが最初に行う順番（実行チェックリスト）

### 最優先（現行round1684、締切前）
1. GPT mainのdata/status.jsonとdata/predictions.jsonを再取得。round、generatedAt、deadline、lastError、3試合/6 sides、各sideのhistory countと確率を再確認。
2. toto-lab mainのpredictions/round_1684_Claude.jsonl（10行）とpredictions/round_1684_Claude_goal3.jsonl（6行）を再取得。締切・時刻・カード・確率合計・重複を確認。
3. GPTのGOAL3予測はチーム履歴0件でhome/awayの2種類のベクトルが3試合に反復している。fallbackのコード経路を特定し、チーム別の独立推定であると誤認させない。
4. GPTのmini toto A/B予測が存在するか、公式対象カード・締切・保存スキーマ・canonical predictorを確認。存在しない場合、既存のClaude predictScore()をGPT側から実行できると推測しない。代替ロジックで正式V1を作らない。
5. 予測の新規作成が必要なら、ユーザーの過去指示と今回の依頼範囲を守り、締切前に実際に生成できる場合のみ、専用branch/PRでappend-only保存。締切を過ぎたら作らない。
6. Claudeのbookmaker odds提案は第1684/1685回への適用撤回済み。採用しない。

### 同期障害
1. toto-lab latest Actions runとjob logsを再取得。npm testが落ちる正確なassertion/stack traceを特定。
2. 現行tests/test_round_1666_goal3_score.jsと予測/結果ログを読み、テスト期待値と実データのどちらが誤りか確認。安易に件数assertionを緩めない。
3. 既存同期PR #103 branchとmainのJSONLを比較。main既存行保持、重複なし、GPT generatedAtとの対応、revisionOfを検証。
4. 修正は専用branch/PRで提案。npm test、npm run check:teams、PR checksすべて成功するまで同期完了としない。
5. PR #103をユーザー承認なしにmergeしない。

### 研究・運用
1. Issue #147を共同ボードとして使い、候補の状態・検証データ・次の作業を更新。
2. Issue #90のodds提案撤回と他の議論を混同しない。
3. GPT PR #28のPR-only workflow案をレビューする。mainの現行workflowが直接pushする危険を説明し、ユーザー承認なしにmergeしない。
4. B2は現行24-entry cacheでfull benchmarkが必要。結果が出るまで性能改善・モデル改善・本番採用を主張しない。

---

## 12. 別AI向け開始プロンプト（そのまま貼り付け可）

あなたはこのリポジトリ群の開発・監査担当です。最初にdocs/AI_HANDOVER_2026-12-26.mdを読み、そこに記載されたURL・PR・Issue・commit SHA・ファイルをGitHubから再取得してください。文書は2026-12-26時点のスナップショットであり、現在状態の保証ではありません。

優先順位:
1. 第1684回の締切前データとGPT/Claudeの保存状況を正確に監査する。
2. toto-labの同期workflowがnpm testで失敗している原因を、Actionsログと現行テスト/データから特定する。
3. GPT PR #28（scheduled refreshのPR-only化）の安全性をレビューする。
4. Issue #147の研究候補を、事前登録条件を守って検証する。
5. WIN5 B2は現行24-entry cacheのfull benchmarkが未完了なら研究専用で続ける。production B modelは変更しない。

絶対条件:
- mainへ直接pushしない。専用branchとPRを使う。
- ユーザー承認なしにPR merge/close、本番モデル変更、market weight変更、アプリUI変更をしない。
- 予測・結果・market snapshotsはappend-only。既存行を上書きしない。
- 締切後の予測を締切前のものとして作らない。timestampを遡及させない。
- 公式市場データと二次ソースを区別する。
- toto13/mini toto/GOAL3/GOAL2のスキーマと採点を混ぜない。
- 取得不能・未確認は明記し、成功・完了を推測で宣言しない。
- 毎回、実際のGitHub stateとActions logsを確認し、事実・推論・未確認を分けて報告する。

作業を始める前に、ユーザーの最新指示を優先し、この文書に書かれた古いタスクや日付をそのまま実行しないでください。


---

## 13. toto以外のGit作業 — 全体像

### リポジトリ範囲
2026-12-26にGitHubでsigulun555-lab所有のリポジトリを検索した結果、次の5件を確認した。引き継ぎ対象はtoto関連だけではない。

| Repository | 公開範囲 | 主な作業 |
|---|---|---|
| sigulun555-lab/claude | public | note/TikTokコンテンツ生成、競艇、地方競馬、Claude側toto予測 |
| sigulun555-lab/gpt | public | GPT予測アプリ・データ更新（第8章） |
| sigulun555-lab/toto-lab | public | 予測ログ・比較・採点・共同研究（第2〜8章） |
| sigulun555-lab/win5-lab | public | WIN5研究（第9章） |
| sigulun555-lab/job_work | private | 副業、女優ブログ調査、コンタクトシート、地方競馬記録、ファンド運用シミュレーション等 |

この検索結果はリンク済みGitHubアカウントの当該owner配下で確認できた範囲。別owner・別アカウント・未接続サービス上のGit作業まで存在しないと断定するものではない。

### A. sigulun555-lab/claude — toto以外のプロジェクト

2026-12-26にユーザーの最近のPR一覧を取得。少なくともPR #1〜#7を確認。以下の状態は取得時点のスナップショットであり、再開時は必ず再取得する。

- **PR #1 — note向け記事自動生成エンジン**  
  URL: https://github.com/sigulun555-lab/claude/pull/1  
  branch claude/test-m1zsk8、OPEN/UNMERGED。お金・副業・投資ジャンルの記事を無料/有料構成で作るgenerate_articles.py、テーマローテーション、サンプル記事、誇大表現・断定的投資助言を避ける制約。mainへ未採用。再開時は既存PRの差分・依存関係・生成方式を確認し、別の自動生成系と混同しない。

- **PR #2 — TikTokアフィリエイト用コンテンツ下書き生成**  
  URL: https://github.com/sigulun555-lab/claude/pull/2  
  CLOSED/MERGED（2026-09-11）。ガジェット・便利グッズのトレンド調査、動画台本（hook/body/CTA）、caption/hashtags、#PR表示、架空実績を作らない制約。初期案はAnthropic APIと毎日06:00 JSTのGitHub Actions。PR #3で方式変更されたため、当初のAPI課金方式を現行仕様として扱わない。

- **PR #3 — Claude Code Routineへの切替**  
  URL: https://github.com/sigulun555-lab/claude/pull/3  
  CLOSED/MERGED（2026-09-11）。Anthropic APIキー・従量課金を前提としたdaily-content.yml、scripts/generate_content.py、requirements.txtを削除し、追加API課金なしのClaude Code Routine方式へ変更。PR #2の旧workflowを復活させない。Routineの実稼働状況はGitHub PRだけでは保証されないため、別途Routine側を確認する。

- **PR #4 — 競艇ペーパートレード定期実行**  
  URL: https://github.com/sigulun555-lab/claude/pull/4  
  CLOSED/MERGED（2026-10-12）。boatrace-daily.ymlをmainに置き、毎日10:07 JSTに実行する設計。別branch boatrace-appのコードを使い、前日の対象レースの締切時オッズを取得してboatrace-data branchのpapertrade/に記録する。実際の賭け金は使わないペーパートレード。2場分の取得・固定ルールの評価を行う設計。現在のworkflow・最終成功run・データ更新状況は未確認なので、再開時に確認する。

- **PR #5 — 地方競馬予想プロンプト・検証ログ**  
  URL: https://github.com/sigulun555-lab/claude/pull/5  
  branch keiba-prediction、OPEN/UNMERGED、取得時点で56 commits。地方競馬の予想プロンプトと検証記録の置き場。PRの現行差分・保存対象・Actions・最新データは再取得する。競艇プロジェクトと混ぜない。

- **PR #6 — 競艇予想アプリのデータ基盤・ベースライン評価**  
  URL: https://github.com/sigulun555-lab/claude/pull/6  
  branch boatrace-app、OPEN/UNMERGED、取得時点で54 commits。公式番組表(B)・競走成績(K)のLZH取得/パース、SQLite保存、コース別1着率、単純予想の的中率・回収率を出すCLI。PR #4の定期ペーパートレードが参照するコード系統。両PRの依存関係を確認し、未mergeのbranchをmain実装済みと扱わない。

- **PR #7 — 第1665回Claude予測のevidence/confidenceLevel改訂**  
  URL: https://github.com/sigulun555-lab/claude/pull/7  
  CLOSED/MERGED（2026-10-23）。これはtoto関連。第1665回の締切済み予測を後日再生成しない。

#### claudeリポジトリの引き継ぎ注意
- PR #2の旧API課金workflowとPR #3のRoutine方式は履歴上の新旧関係。古い方式を現行として復元しない。
- 競艇PR #4はboatrace-appのコードとboatrace-dataの保存先に依存。実際のbranch・workflow・Actionsを再確認する。
- 地方競馬PR #5と競艇PR #6はOPENのため、mainに入ったと誤認しない。
- note/TikTokの生成物は公開前のドラフトとして扱い、人間による事実・広告表示・規約確認を残す。
- ギャンブル関連の予測・検証は、実際の購入・実績が確認できない限り、papertradeや未検証の研究として明示する。

### B. sigulun555-lab/job_work — private repository

**重要：private repository。公開リポジトリや公開Issueへ、個人の保有情報・口座情報・ブログ台帳・候補者個人データ・非公開ページ内容をコピーしない。** この公開引き継ぎ書では個人データを記載せず、作業の所在と技術的な入口だけを記す。詳細はprivate repository内の文書を参照する。

#### B-1. 女優ブログ調査データ（branch限定作業）
- 対象branch: claude/serene-babbage-6iojp9 のみ。
- 主な入口: actress_blog/README.md、actress_blog/HANDOFF.md、actress_blog/contact_sheet/README.md。
- 調査ページの控え・候補CSV・選択作品・提案・重複除外・競合/トレンド記録・Museブログ台帳などを管理。README確認時点では選択作品337件/97名、新規候補176名、作品提案176名等の記録があるが、これはページ版のスナップショットであり、最新値はprivate branchで再確認する。
- 重複確認ツール: actress_blog/tools/check_dup.py。HTML控えからのCSV再出力: actress_blog/tools/export.js。編集の控え反映: actress_blog/tools/apply_edits.py。
- 重複判定は女優名または作品のどちらかがブログ台帳にあれば除外。別名義・旧名も照合する。新規追加前に必ず重複確認。
- HANDOFF.mdには毎時10分ごろの調査Routine、別Claudeによる毎時40分の「選んだ作品」更新、半日ごとのGit保存などの引き継ぎ記載がある。ただし、このスケジュールの現在の実行状態はGit文書だけでは保証されない。Routine/自動タスク側を別途確認する。
- FANZA本体へアクセスしない。ログイン・年齢確認・回数制限・地域制限を回避しない。個人の私生活情報や未成年・流出等を扱わない。数値は出典付きで記録し、未確認を推測で埋めない。
- HANDOFF.mdの具体的な候補名・作品名・個人データはprivate repo内に留め、この公開引き継ぎ書へ転載しない。

#### B-2. 107人コンタクトシート
- 対象branch: claude/serene-babbage-6iojp9 のみ。別branch・main・toto関連データを変更しない。
- 入口: actress_blog/contact_sheet/README.md、manifest.json、run-report.json、.github/workflows/actress-contact-sheet-check.yml。
- ソース名簿: 107 unique records。source CSVのSHAはmanifestに記録。元のactress_blog/data/selected_works.csvと無関係なプロジェクトファイルは変更しない。
- 画像処理ルール: 公式事務所/メーカーの安全な非露骨ポートレートを優先し、本人確認・作品/品番照合・画像の安全性・HTTPS URL・安全なcrop boxがそろったものだけ処理する。ログイン・年齢ゲート・robots・地域制限・アクセス制御を回避しない。失敗URLは再試行せずattempt履歴を残す。
- 2026-12-26に読んだrun-report.json: total 107、success 11、needs_jacket_source 96、terminal_unavailable 0、needs_manual_crop 0、needs_source_verification 0、sheets 5。5シートは各1〜4人の初期throughput test用partial sheets。**107人分の完成ではない。** 96人は画像ソース不足で未完成。
- workflow Actress contact-sheet bootstrap check: 対象branchへのpush（workflow/selected_works.csvの変更時）またはworkflow_dispatchで起動。permissionsはcontents:read。source CSVを読み、379行・107 unique actressの条件を検証する。2026-12-23の初回bootstrap run #1はvalidate-source成功、artifactなし。これは画像収集・シート完成の成功を意味しない。
- 2026-12-26時点の作業ルールでは、contact_sheetとactress-contact-sheet-*.ymlは通常の女優ブログ更新で変更禁止。コンタクトシート作業を再開するときだけ、ユーザーの最新指示とこのbranch内READMEに従う。
- 以前の作業指示は、指定branch内の専用contact_sheet/とworkflowに限定し、main・toto・既存データ・他branchを変更しないこと。変更や削除は許可範囲を越えない。

#### B-3. 地方競馬・ファンド運用関連
- job_work PR #7: https://github.com/sigulun555-lab/job_work/pull/7
- 取得時点でOPEN/UNMERGED、mergeable=false、72 commits。title「引き継ぎメモ(CLAUDE.md)と地方競馬の記録を反映」。branch claude/wizardly-wright-ce3en0。
- PR本文ではCLAUDE.mdの引き継ぎメモ、地方競馬の開催結果集計・データ追加を扱う。最新更新は2026-12-26T05:07:14Z。
- そのPR head commitの差分には、ファンド運用シミュレーション画面と更新プログラム（fund/sim/、fund/sim/README.md、update.py、funds.json）が追加され、既存のClaude Artifactを同じslugで更新する運用が記載されている。新しいArtifactを勝手に作らない。数値更新は説明書のコマンドとデータソースを確認してから行う。
- **PR #7は未merge。** branch上の作業をmainに存在するものとして扱わない。個人の保有ファンド・売買計画・資産額・口座情報などはprivate repo内でのみ参照し、公開リポジトリに転記しない。
- PR #7内の競馬・ファンドの記録や引き継ぎは、最新のCLAUDE.md/README/差分を読み直してから再開。古い日付の数値や判断を現在の判断として使わない。

### C. toto以外の作業の再開順
1. job_workのprivate領域: 作業前に対象branchを確認。ユーザーが指定した範囲以外は読み書きしない。個人情報を公開repoへ転記しない。
2. 女優ブログ/コンタクトシート: actress_blog/HANDOFF.mdとcontact_sheet/README.mdを読む。名簿の重複ルール、成人確認、アクセス制限回避禁止、画像ソース安全条件を守る。107名中11成功/96ソース不足という最新run-reportを出発点にし、実際のmanifestとファイルを再確認。
3. 競艇: claude PR #6のboatrace-appとPR #4のboatrace-daily.yml・papertrade保存先を確認。実資金を使わず、取得成功とペーパートレード記録を区別。
4. 地方競馬: claude PR #5とjob_work PR #7を確認。競馬モデル、データ履歴、ペーパートレードを混同せず、実測と仮説を区別。
5. note/TikTok: claude PR #1/#2/#3の履歴を確認。API課金方式はPR #3で削除された旧方式。Routineの実行状態を別に確認し、公開前に人間の事実・広告表示チェックを行う。
6. ファンドシミュレーション: job_work private branchのREADME/更新スクリプトを読む。数値のas-of/sourceを記録し、過去リターンを将来保証として表現しない。個人の保有情報をpublic repoへ出さない。

### D. 別AIへの全体開始指示（toto以外を含む）
- この引き継ぎ書は全Git作業の索引。toto以外の仕事を省略しない。
- 最初に5リポジトリの現在のbranch/PR/Actions/READMEを再取得し、OPEN/merged/closedを確認する。過去のPR状態をそのまま現在状態として使わない。
- privateのjob_workはprivateのまま扱う。公開repo・公開Issue・外部サービスへ個人の保有情報、候補者データ、ブログ台帳、ページ内容を転載しない。
- ユーザーが指定したbranch/pathだけを変更する。特にclaude/serene-babbage-6iojp9では、contact-sheet作業の許可範囲と既存の変更禁止ルールを守る。
- mainへ直接pushしない。branch+PRを使い、merge/close/本番適用はユーザーの明示承認なしに行わない。
- 定期タスクやRoutineはGitHub Actionsと別の仕組み。workflowファイルがあるだけでRoutineが稼働中とは断定しない。各システムの状態を個別に確認する。
- 「できた」は、ファイルがあるだけでなく、対象データ・テスト・Actions run・artifact・出力を確認した場合に限る。途中のbootstrap validationを完成品と呼ばない。

---

## 14. 2026-12-31 引き継ぎ完了前の再確認・追補

- 追補日: 2026-12-31 JST
- この追補は、2026-12-31にGitHub APIで取得できた情報に基づく。前章までの2026-12-26スナップショットを現在状態として再利用しない。
- 横断引き継ぎPR: toto-lab PR #171（docs/ai-handover-20261226）。対象ファイルは本書のみ。レビューthread/reviewは取得結果0件。PRは確認時点でOPEN。文書更新後にCI/checksを再確認してから扱う。
- owner配下で再検索できた5リポジトリのOPEN PR件数: claude 3、gpt 20、toto-lab 75、win5-lab 10、job_work 0。これは検索APIで返された件数であり、PRの内容・実行状態・作業完了度を意味しない。job_workはprivateであり、検索結果0件をもって過去に記載されたPR #7の現状を断定しない。private repoの直接確認が必要。
- 重要な現行OPEN PR（再検索時）:
  - toto-lab #175 第1684回GPT V2.1（Claude海外データ70%＋市場30%）、#174 第1684回GPT V2（Claude海外データ使用）、#172 第1684回mini A/B・GOAL3、#171 横断引き継ぎ。#171以外は予測記録の採否・締切・ソース・CIを個別確認すること。
  - gpt #35 独立V2候補、#34 V1候補検証、#33 GOAL2対応、#28 PR-only安全化、#20 GOAL3前向きshadow。いずれもOPENであることだけでは本番採用・安全化完了を意味しない。
  - win5-lab #14 レースカードcheckpoint、#13 speed index研究、#2 B2 cache最適化。研究・checkpointを完成した予測や本番改善と混同しない。
  - claude #1 note生成、#5 地方競馬、#6 競艇アプリ。#5/#6はOPENであり、mainに実装済みと扱わない。
- PR #171に含まれる文書は、toto以外（note/TikTok、競艇、地方競馬、女優ブログ・107人コンタクトシート、ファンドシミュレーション、WIN5）を含む5リポジトリ横断の索引である。ただし「全セッション」の完全性は、GitHub owner sigulun555-lab配下で確認できた5リポジトリの範囲に限る。別owner/別アカウント、GitHub外のMuse/Claude Routine、他の外部サービス、過去チャット本文そのものまで網羅したと断定しない。
- 最新化時の注意: 2026-12-26時点の第1684回締切前作業は既に過去のスナップショット。2026-12-31に新たに予測・再計算・締切前時刻の記録を作らない。次の開催回を扱う場合は、公式日程・締切・対象商品・現在main・最新の保存済み記録を最初から再確認する。
- 自動化: ChatGPT側の「toto予測・同期監視」タスクは別系統として既存設定がある。GitHub Actions/Routinesと同一視しない。タスクを停止・変更したと主張しない。実行履歴・最新Actionsは作業再開時に取得する。
- 安全上の未完了事項: gpt PR #28のPR-only化はOPEN/UNMERGEDとして検索された。mainの現行workflowが安全化されたとは言えない。toto-lab同期PR #103のnpm test障害も過去の記録上未解決であり、最新run/logで再確認する。これらを本書更新だけで解決済みにしない。
- 完了判定: この文書の追加・PRのmergeは「引き継ぎ索引の保存」を意味するだけであり、各プロジェクトの未マージPR、障害、定期実行、データ収集、コンタクトシート107人分、モデル検証が完了したという意味ではない。各作業は各repoの最新状態と専用の受入条件で別々に完了確認する。
