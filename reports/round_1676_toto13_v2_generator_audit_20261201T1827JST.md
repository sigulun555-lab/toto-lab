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
