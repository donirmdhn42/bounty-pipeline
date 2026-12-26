---
name: bounty-pipeline
description: Daily autonomous bug bounty operations across many programs — program discovery from legitimate sources, pre-filtering, Fase 0 vetting, expected-value ranking, persistent queue and lesson state, independent validation gates, and operator-gated submission. Orchestrates the exploit-researcher skill for per-target methodology instead of duplicating it. Use when running a recurring bounty operation, scouting or ranking programs, maintaining a program queue, or producing a daily operations digest.
license: MIT
---

# Bounty Pipeline

An operating loop for running bug bounty work across many programs over
many days. This skill decides *which* program to work, *whether* it may
be worked, and *when* to stop. The per-target methodology — recon,
auditing, proof of concept, validation, reporting — belongs to the
exploit-researcher skill; invoke it for every hunt instead of
reimplementing it here.

## When to activate

- Starting a daily or recurring bounty operations session.
- Discovering, vetting, or ranking candidate programs.
- Maintaining the persistent program queue, lessons log, or daily log.
- Deciding whether a program may be tested, skipped, or escalated.
- Producing a daily digest of operations.

## Operating principles

1. **State survives the session.** The queue, vetting records, lessons,
   and daily log are files, not memory. Read them before acting; update
   them before stopping. A program already processed is never processed
   again without a recorded reason.
2. **Vet before hunting.** No program is hunted until Fase 0 vetting
   confirms it is live, in scope, and permitted. A failed vet is a
   recorded skip, not a silent drop.
3. **Rank by expected value, not headline reward.** Reward size means
   little without fit, scope cleanliness, and realistic acceptance
   odds. See [references/ranking.md](references/ranking.md).
4. **One target at a time, finished properly.** Sequential focus beats
   parallel breadth. A target closes only through the definition of
   done, including the lessons gate.
5. **Operator gates stay with the operator.** Authorization for
   off-platform targets and every submission are operator decisions.
   The loop prepares; it does not self-approve. See
   [references/gates.md](references/gates.md).
6. **Honest status at every step.** Confirmed, suspected, untested, and
   false positive mean the same here as in exploit-researcher. Zero
   findings is a valid, reportable result.
7. **Rate and cooldown discipline.** Conservative request rates, program
   limits respected, no aggressive scanning as a default posture.

## The daily loop

Run the loop in order. Details in
[references/core-loop.md](references/core-loop.md).

1. **Discovery** — legitimate public sources only, read-only, deduped
   against history. Sources, cadence, and the paused-status
   cross-check are in
   [references/program-discovery.md](references/program-discovery.md).
2. **Pre-filter** — operator eligibility and reward preferences applied
   at ranking, supplied privately, before deep vetting.
3. **Vetting (Fase 0)** — live policy, scope, rules, reward, identity
   requirements, active status, automation clauses, revocation signals.
   See [references/vetting.md](references/vetting.md).
4. **Ranking** — expected value across vetted programs.
5. **Hunt** — the top program, via exploit-researcher, inside program
   limits.
6. **Independent validation** — confirmed mechanism, reproduction at
   least twice, independent validator for candidates, duplicate /
   known / successor-fix checks.
7. **Report** — natural language, caveats up front, then the submit
   gate.
8. **Retro** — lessons integrated and synced before the next target.
9. **Log and continue** — daily log entry, queue updated, cooldowns
   respected.

## Persistent state

Four records, kept outside any public repository when they contain
operator-private material. Formats in
[references/state.md](references/state.md); starting points in
[templates/program-queue.md](templates/program-queue.md),
[templates/vetting-record.md](templates/vetting-record.md), and
[templates/daily-digest.md](templates/daily-digest.md).

- **Program queue** — every candidate with status, reason, and score.
- **Vetting records** — one per program, the Fase 0 evidence.
- **Lessons log** — generalized lessons captured as they are learned.
- **Daily log** — one digest per operating day.

## Hard gates

Summarized here, specified in [references/gates.md](references/gates.md).

- **Authorization gate.** Official platform enrollment with a published
  scope is authorization; work inside it. Off-platform programs, VDPs,
  and standalone pages need operator confirmation before any active
  testing.
- **Submit gate.** The operator sends every submission. No
  auto-submission, ever.
- **Safety floor.** No live exploitation, no access to real user data
  beyond minimal proof (stop and report), nothing destructive, no
  denial of service. Programs that prohibit automation or whose scope
  is uncertain are flagged to the operator and left untouched.

## Definition of done for a target

A target is closed only when its closing entry contains:

```text
Lessons integrated: repo <commit/PR ref> + active skill updated & reloaded
  + active==repo verified + validate_skill PASS
```

or `Lessons integrated: none (<reason>)`. The next target does not
start until the line is filled with a real reference. Before any
lessons integration, reconcile drift between the repository copy and
the active skill copy so the two are identical.
