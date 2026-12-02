# Injury-status snapshot storage v2 (research-only)

## Purpose

This is an append-only evidence store for round-specific injury, suspension and availability checks. It does not generate predictions, calculate xG deltas, change market weights, or feed the production model.

The earlier injury_unknown_v1.md and scripts/injury_shadow_check.py remain unchanged. This v2 format is a separate immutable snapshot format.

## Storage path

One retrieval creates one new file:

data/injury_status/round_<round>/<retrievedAt-UTC>.json

The filename is derived from the top-level UTC retrievedAt value. The writer uses exclusive-create (wx): if the same timestamp/path already exists, it fails rather than overwriting or appending to an older snapshot.

## Required top-level fields

- schemaVersion: 2
- product: "toto13" (13 fixtures; not GOAL3 or mini toto)
- round, phase, deadlineAt, retrievedAt
- officialSchedule: official source URL, displayed time, retrieval time, and exactly 13 fixtures
- teamChecks: exactly 26 unique teams from those fixtures
- players: an array (empty when no player-specific notice was found)

phase is pre_deadline only when retrievedAt < deadlineAt; otherwise it must be post_deadline. A post-deadline snapshot is historical evidence and must not be used as pre-deadline input.

## Team check statuses

- notice_found: an official or secondary source page was retrieved and a relevant notice was found. The player record separately carries the evidence and status.
- no_notice: an official club or J.League source was successfully checked but no relevant notice was found. This does not mean no injuries, no suspensions, or confirmed availability.
- fetch_failed: the source could not be retrieved. attemptedUrl and error are required. It must never be converted to no_notice.

All 26 teams must appear exactly once in teamChecks; failed or missing checks are not silently omitted.

## Player statuses

- confirmed_out: absence/suspension is explicitly confirmed by an official club or J.League source.
- confirmed_available: return/availability is explicitly confirmed by an official club or J.League source.
- unknown: availability is not confirmed. Secondary reporting may be stored as context, but it remains unknown.

Confirmed statuses require HTTPS source URL, publication time, retrieval time and an explicit evidence note. unknown requires a reason and carries no numeric adjustment. Missing information is never imputed as confirmed_available.

## Time and product separation

- Top-level retrievedAt, teamChecks.checkedAt, and players.retrievedAt must be UTC timestamps ending in Z.
- Source publication/display times retain their original ISO-8601 offset.
- Each player must belong to the named home or away team for that official match number.
- The snapshot must contain 13 fixtures and 26 distinct teams.
- This schema is for ordinary toto13 1/X/2 team news only. It is not the GOAL3 3-fixture / 6-team-side / 4-category dataset and is not a mini toto prediction.

## Safety

The validator rejects prediction probabilities, market weights, xgDelta, xgAdjustment, and other model-output fields. No xG correction is produced. confirmed_out records are evidence only; any future research correction requires a separate pre-registered analysis and prospective evaluation.

The tests use synthetic in-memory fixtures only. This PR does not create a round-1675 sample or a round-1676 data snapshot. Real source data must be retrieved and timestamped at the time of checking.
