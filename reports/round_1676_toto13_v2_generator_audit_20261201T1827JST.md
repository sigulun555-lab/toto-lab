# Round 1676 toto13 V2 generator preparation — updated 2026-12-01 19:05 JST; 18:49 note superseded by URL correction (filename retains initial 18:27 tag)

## Scope and safety

- Product: ordinary toto13 only; round 1676; 13 matches; outcomes 1/X/2.
- This change adds a guarded V2 generator and tests only.
- No V2 prediction rows were generated or written. The V2 output file remains absent.
- No mini toto A/B or totoGOAL3 prediction was generated; Claude's latest Issue #147 response says no round-1676 prediction files were supplied.
- No main, production model, market weight, existing prediction log, or shadow artifact was changed. PR #146 remains open and draft.

## Correction to the prior V2 availability audit

The earlier PR #146 audit said no reusable V2 generator existed. That statement was too broad: PR #136 contains a round-1674 V2 generator and a reusable probability-level blend helper on its unmerged draft branch.

- Source PR: https://github.com/sigulun555-lab/toto-lab/pull/136
- Source commit: f7df672459d585cee4b0aaf3073f654224e7c5ca
- Source helper: scripts/round_1674_toto13_v2_blend.js
- Source helper blob: 01e0f2ee7207deb85910af56db7994670cac6571
- Source generator blob: 981984402f442682bcb0eb581a5c53f35f6cab0e
- Source PR Validate run #908: https://github.com/sigulun555-lab/toto-lab/actions/runs/45539306249 (SUCCESS; source PR remains draft/unmerged)

The round-1676 helper is copied byte-for-byte from the PR #136 helper. The new round-specific wrapper uses that exact 30% V1 / 70% official displayed vote-share formula; it does not use scripts/claude_v2_logic.js.

## Round 1676 V1 integrity

The three V1 files on the PR #146 branch contain 39 rows: 13 rows each, three revisions per match. Prediction IDs are unique; all 13 revision chains are continuous; latest rows are the 2026-11-30 09:38:19 JST revision. All 13 match/team pairs align with the official market snapshot.

## Official market snapshot and why V2 is not generated

Saved official snapshot:
- File: reports/round_1676_toto13_official_market_snapshot_20261201T155722JST.json
- Blob: 9abce498f9e0a26c95505a3ee6746176c02a21d0
- Page display time: 2026-12-01 15:56:00 JST
- Retrieval time: 2026-12-01 15:57:22 JST
- Capture age at retrieval: 82 seconds
- At 2026-12-01 18:49:57 JST, page-display age was 10,437 seconds and retrieval age was 10,355 seconds, both beyond the 300-second generation gate.

A direct open of the official page did not return a live page (cache miss). Search snippets did not expose a trustworthy current display timestamp. Therefore no fresh official snapshot is available and no V2 prediction is generated.

The saved snapshot has 13 matches, 147,859 votes per match, vote counts consistent across all rows, and displayed percentages summing to 100.00 for all 13 rows. Five rows differ by 0.01 percentage point from a recomputation over integer vote counts (match 3 away, match 5 home, match 7 draw, match 9 home, match 10 home). The generator therefore preserves the official displayed percentages exactly rather than recalculating them from counts.

## Generator safeguards

- Requires exact official toto13 round-1676 URL, product, round, 13 match rows, 1/X/2 outcome order, 13/13 team alignment, count reconciliation, and displayed percentages summing to 100.
- Checks page display time and retrieval time against the 300-second gate at actual generation time, not only at capture time.
- Selects the latest V1 revision per match and validates the complete revision chain.
- Creates 13 new V2 rows with actual generation time and revisionOf pointing to the latest V1 row.
- Writes to a separate V2 JSONL path with exclusive-create semantics; it refuses to overwrite an existing output.
- No injury/lineup adjustment is inferred.

## Tests

Local Node test run: 7/7 passing. GitHub Actions validation is triggered by this branch update and remains pending until the run is inspected.


## URL provenance correction — 2026-12-01 19:05 JST

A live open of the official toto13 vote page confirmed the exact endpoint is:

`https://store.toto-dream.com/dcs/subos/screen/pi09/spin003/PGSPIN00301InitVoteRate.form?commodityId=01&holdCntId=1676`

The prior round-1676 wrapper constant and older report strings contained malformed `PGSSIN/PGSSPIN` variants. That would reject the actual official endpoint (or fail to prove the exact source). The wrapper constant and test fixture now use the exact `PGSPIN00301` path, and a new regression test rejects the malformed `PGSSPIN00301` path. The earlier market observation file is retained unchanged; a new observation file is appended.

New report:
- `reports/round_1676_toto13_official_market_snapshot_20261201T190513JST.json`
- commit: `84fc38c326a9d661cd1d9e7bf939006544761def`
- exact official URL above
- page display: 2026-12-01 18:30:00 JST
- retrieved: 2026-12-01 19:05:13 JST
- age: 2,113 seconds; the page says it refreshes every five minutes
- 13/13 rows have 155,770 votes each; total 2,025,010; all displayed 1/X/2 percentages sum to 100.00

The snapshot is stale by the 300-second generation gate. No V2 row was generated; no V1 row was revised. The default V2 input path now points to this latest report, so the generator must reject it as stale rather than silently falling back to the older, malformed-URL observation.

The prior run #1016 and V1 reproduction #54 were successful on the pre-correction head `c38a48475b8cb69b9e6fcb3db75eb0c587dfb8c3`. The URL-correction commit requires fresh latest-head CI; its result is pending until inspected. No local Node test result is claimed for the corrected head.


## Latest-head verification and team-news recheck — 2026-12-01 19:12 JST

### URL correction CI outcome

The first URL-correction validation run #1019 (head `e0013c4a9813b7052a82ad544723a4d86208da42`) failed because the newly inserted test contained literal backslash-n sequences and therefore produced a JavaScript `SyntaxError`. This was a test-file formatting defect, not a generator runtime failure. It was fixed in commit `307bb48c0c18fb1e3fa6fc9dcd5f947dda255955`.

On that corrected head:
- Validate run #1020 / ID `46623589757`: SUCCESS; `npm test` and `npm run check:teams` both succeeded.
- V1 reproduction run #59 / ID `46623578216`: SUCCESS; the original 13-row V1 was reproduced from the pinned GPT model and 540-row input, with `savedV1Verified=true`; no new V1 commit was needed.
- Revision-2 workflow run #3 / ID `46330065013`: SUCCESS; artifact ZIP SHA-256 `994f9e445f016f4a181f982039cb52e1f6346b93441b3f7b16e8c530e7316524`; its prediction JSONL SHA-256 `ab9b109c384f74cbfca8cd7dd2633a7f97008ab6495d3941fbefa41158ecc452` matches the revision-2 manifest.
- The current branch contains 39 V1 rows (13 matches x 3 snapshots), 39 unique predictionIds, 0 missing revisionOf links, and all home/away/toto13 probability vectors sum to 1 within 1e-8.

The latest V1 revision-2 input has 567 history matches (latest result date 2026-11-29). GPT main's current 567-row history has the same match content when `fetchedAt` is ignored, and `model.js` is byte-identical (blob `20cde0fc85016db3ef7abac7d2bb485510ba4e22`). No new V1 revision is justified by history changes.

### Current official observations (observation-only)

- Official round-1676 card page: display 2026-12-01 18:55 JST, retrieved 19:05:13 JST. It confirms 13 toto13 fixtures, toto13/mini-A/GOAL3 network deadline 2026-12-05 12:50 JST, mini-B deadline 13:50 JST, and GOAL3's separate 3 fixtures / 6 team-side mapping.
- Official toto13 vote page: display 18:30 JST, retrieved 19:05:13 JST, age 2,113 seconds; above the 300-second V2 gate. The corrected observation is stored at `reports/round_1676_toto13_official_market_snapshot_20261201T190513JST.json`; no V2 was generated.
- Official GOAL3 vote page: display 18:59 JST, retrieved 19:05:13 JST, age 373 seconds; above the same 300-second gate. This is a separate 6-target / four-category GOAL3 market observation, not a toto13 1/X/2 input. No GOAL3 market blend or shadow was generated.

### Official team-news addendum

New report: `reports/round_1676_toto13_team_news_recheck_20261201T190513JST.json` (commit `88f9408c3616f8bf86879e385008a923d8dcdca7`).

The 13 fixture-pair searches covered all 26 clubs. Official J.League notice (published 2026-11-30 18:30 JST) confirms:
- 新井悠太 / 東京ヴェルディ: J1(b), two-match suspension including 12/05 vs 京都 (match 3).
- 長井一真 / ブラウブリッツ秋田: J2(a), one-match suspension including 12/05 vs 藤枝 (match 11).

Gamba Osaka's official 2026-11-30 injury notice reports 三浦弦太 with a left gastrocnemius strain (injury date 11/21); return date and round-1676 availability are not stated. Official lineups were not published/found at retrieval. The other 24 clubs are not certified available. No injury/suspension adjustment was applied to V1 and no V1 revision was created.

### Current branch and pending verification

The team-news addendum was appended after run #1020 / #59. The branch head is now `88f9408c3616f8bf86879e385008a923d8dcdca7`; fresh latest-head Validate and V1 reproduction results must be checked before this newer head is called CI-verified. No V2 output file exists.


## Later official market recheck — 2026-12-01 19:15:34 JST

A second direct open of the corrected official toto13 endpoint returned a newer display:
- exact official URL: `https://store.toto-dream.com/dcs/subos/screen/pi09/spin003/PGSPIN00301InitVoteRate.form?commodityId=01&holdCntId=1676`
- page display: 2026-12-01 19:03 JST
- retrieval: 2026-12-01 19:15:34 JST
- age: 754 seconds, exceeding the 300-second V2 gate
- 13/13 matches each show 158,330 votes; total 2,058,290; all 13 displayed 1/X/2 percentage rows sum to 100.00.

The new append-only observation is:
`reports/round_1676_toto13_official_market_snapshot_20261201T191534JST.json`
(commit `f3a965f086f0cb814aa8cca0ddbc9fb2728f652c`).

The V2 wrapper default input now points to this latest report. It remains stale, so a run must reject it; no V2 was generated and no V1 revision was created. The earlier 19:05 observation is retained unchanged.

The GOAL3 page was also re-opened at 19:15:34 JST; it still displayed 18:59 JST (394 seconds old), also beyond the 300-second gate. It remains a separate 6-target / four-category observation, with no GOAL3 market blend or shadow.

The 19:15:34 observation and wrapper-path change were appended after latest-head CI #1022 / V1 reproduction #61. A new latest-head Validate and V1 reproduction run must complete before this newer head is called CI-verified.


## Timestamp arithmetic correction — 2026-12-01 19:17:46 JST

The prior 19:15:34 note described the GOAL3 display age as 394 seconds. That arithmetic was incorrect: 19:15:34 minus 18:59:00 is **994 seconds**. A second direct open at 19:17:46 still displayed 18:59 JST, making the latest observed age **1,126 seconds**. It remains well outside the 300-second gate.

The toto13 page was also re-opened at 19:17:46 and still displayed 19:03 JST; its age was 886 seconds. Its values were unchanged from the 19:15:34 observation, so no duplicate market file was added. The existing 19:15:34 report remains the latest appended observation and is already marked stale (754 seconds at its own retrieval time).
