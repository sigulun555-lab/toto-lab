# Injury and availability snapshot v1 (research record only)

## Scope

This format stores factual, time-stamped injury, suspension, availability, lineup, and recent squad-change checks for one ordinary toto13 round (13 matches / 26 clubs). It is not a prediction file and must not contain xG deltas, probabilities, market weights, or model outputs.

## Storage

Write one immutable JSON snapshot per retrieval:

data/injury_status/round_<round>/<retrievedAt UTC>.json

The UTC filename is derived from the actual retrievedAt value. The writer uses exclusive file creation (wx): an existing snapshot is never overwritten. Later checks create a new file; they do not edit, move, or replace older files.

## Team coverage and status semantics

Every snapshot must contain exactly 26 unique teamChecks mapped to the 13 official fixtures. Each check separates the result of looking for information from the availability conclusion:

- notice_found: a relevant source was found; availability may be confirmed_out, confirmed_available, or remain unknown if the notice does not settle match-day availability.
- no_notice: the checked official page/source showed no relevant notice; availability must remain unknown.
- fetch_failed: the source could not be retrieved; availability must remain unknown.

Absence of a notice is never proof that a player is available. A confirmed status requires a primary-source URL and publication/source time. Retrieval/check times are recorded separately.

## Lineups and member changes

Official starting lineups, predicted lineups, and recent member changes each have an explicit completion state. not_published, not_checked, and partial are not converted into a negative finding.

## Safety

- Product is toto13 only; mini toto A/B and totoGOAL3 use separate records and schemas.
- Findings are factual only. No xG adjustment or prediction change is performed by this writer.
- Existing data/injury_status/round_1672.jsonl remains untouched as a legacy record.
- Records captured after the betting deadline retain their real retrieval/recorded times and cannot be represented as pre-deadline evidence.
- Use the JSON schema and validator to validate and write snapshots.
