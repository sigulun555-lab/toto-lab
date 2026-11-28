# Round 1676 toto13 V1 revision plan — 2026-11-29 07:04 JST

- Existing V1 remains preserved: 13 rows, generated 2026-11-28 19:20:30.046 JST, pinned to GPT commit 38d03bcf8e42b22b26ec16de9886848a00f95fb7.
- GPT main now has 544 history rows versus 540 in the saved V1 input. Four new 2026-11-28 results were added; no old history keys were removed:
  - 神戸 3-1 千葉
  - 鹿島 1-1 岡山
  - 柏 3-1 広島
  - 大宮 3-2 今治
- The model.js, team_aliases.json and scripts/auto_pipeline.js Git blob SHAs are unchanged from the original V1 input. A branch-only revision will rerun the actual exported predict(history, fixture) function on the refreshed 544-row history and link each new row to its original predictionId with revisionOf.
- J.LEAGUE official J2 schedule page independently confirms toto13 matches 10-13 for 2026-12-05/06. J1 matches 1-9 were already cross-checked in the original schedule manifest.
- Official J.LEAGUE suspension notice published 2026-11-26 confirms 新井悠太 (東京ヴェルディ) is suspended for 2026-12-05, affecting toto13 match 3. The audit is incomplete across all 26 clubs; official starting lineups are not yet published. No availability adjustment is applied to this baseline V1.
- Official toto13 vote-status page displayed 03:39 JST and was retrieved at 07:04:42 JST (12,342 seconds old). This exceeds the 300-second freshness gate. No V2 market blend is generated.
- The revision is append-only and is saved on this existing dedicated PR branch. The original 13-row V1 file and manifest are not overwritten.
- No mini toto A/B or totoGOAL3 independent prediction is generated in this run because no new Claude completion trigger was present. The existing totoGOAL3 sync remains a separate 3-fixture / 6-team-side product.
- No main, production model, market weight, existing prediction log or shadow artifact is changed by this revision work.
