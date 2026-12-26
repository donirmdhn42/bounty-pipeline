# Persistent state

Operations span days, so state lives in files. Four records, each
with a template in `templates/`.

## Program queue

Every candidate ever considered, one entry each:

- Name, source, policy URL.
- Status: candidate, vetted, queued, hunting, submitted, closed,
  skipped.
- Score and the date it was scored.
- Reason for the current status, specific enough that a future
  session does not re-litigate it.
- History notes: vetting date, hunt dates, submission references,
  outcome.

The queue is the dedupe authority. Discovery checks it before adding
anything.

## Vetting records

One per program that reached Fase 0, following
[../templates/vetting-record.md](../templates/vetting-record.md).
The record carries the evidence and the outcome, so a skip decision
can be audited later.

## Lessons log

Generalized lessons captured the moment they are learned, with no
target detail, no identifiers, and no payloads. Integration into the
skills happens at target close, after a disclosure audit. A lesson
that cannot be generalized without naming a target stays local.

## Daily log

One digest per operating day, following
[../templates/daily-digest.md](../templates/daily-digest.md):
what was discovered, vetted, hunted, validated, submitted, and
closed, plus blockers and the next step. Honest zeros included.

## Storage rules

- State containing operator-private material stays in local,
  git-ignored configuration or private storage. Public repositories
  hold methodology and fictional examples only.
- Entries are dated. Corrections append; they do not rewrite history
  silently.
- Before each session, read the queue and the last daily log. Before
  ending, update both.
