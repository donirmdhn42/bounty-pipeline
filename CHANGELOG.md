# Changelog

## 0.3.1 — 2026-12-27

- Stage-ownership map, small-batch backlog discipline,
  deterministic-script policing, append-only candidate ledger,
  and parallel docs/code/community feed tracking in core loop.

## 0.3.0 — 2026-12-26

- Standard-library scripts: `check_tools.py` (tool groups +
  companion preflight), `queue.py` (JSON state, dedupe,
  state-machine transitions, stats, prune/archive), `digest.py`
  (operator decisions first, ack/embargo flags), `discover.py`
  (verified read-only sources, saved searches, queue import),
  `approvals.py` (pending-approval queue; resolve records only).
- Scheduling reference: trigger options, single-instance lock,
  startup sequence, cooldowns, zero-finding days, pause
  kill-switch (`state/PAUSED`), resilience and failure handling.
- Discovery made actionable: concrete verified entry points per
  source (including Bugcrowd and YesWeHack JSON endpoints fetched
  live 2026-12-26), candidate JSON format, saved searches, no
  guessed policy URLs.
- Self-use rule: loading this skill (plus companions) is mandatory
  at the start of any bounty session; ad-hoc work without it is a
  recorded process failure. Lessons integrate into the correct
  skill with repository/active sync, reload, identical check, and
  validation.
- Post-submission lifecycle reference: acknowledgement SLA,
  embargo handling, reply cases (detail request, duplicate,
  severity dispute, acceptance/payout, silence), closing record.
- Analytics reference: acceptance rate, findings funnel, time and
  reward per hunt hour, responsiveness, rejection reasons, ranking
  retune with sample-size honesty.
- Companion preflight in the loop and in `check_tools.py
  --preflight`: exploit-researcher required, solana-move-security
  when the platform fits.
- Continuous operation: startup sequence, cooldowns, and
  zero-finding procedure in the scheduling reference.
- Verified external references page with a maintenance rule: a
  dead link or endpoint is fixed in docs and `discover.py` in the
  same change, or removed.
- Approval queue: pending operator decisions in state, surfaced
  first in the digest with age; automation never auto-submits or
  auto-authorizes.
- Machine-readable state schema (`references/state-schema.json`)
  and a full status state machine with evidence required per
  transition.
- Queue hygiene: dedupe on add, prune closed/skipped entries to
  an archive, archive-aware dedupe.

## 0.2.0 — 2026-12-26

- Program discovery reference: legitimate platform, contest, and VDP
  sources; daily/weekly/monthly cadence; dedupe against queue state;
  paused-status cross-check against the program's own page; rate
  limit and politeness rules. Operator preferences stay private —
  the reference documents the pre-filter without its values.
  Fictional example included.
- Discovery step in the skill and core loop now links the reference.

## 0.1.0 — 2026-12-26

Initial release.

- Daily operations loop: discovery, pre-filter, Fase 0 vetting,
  expected-value ranking, single-target hunt via exploit-researcher,
  independent validation, operator-gated submission, retro, log.
- References for the core loop, vetting checklist, ranking factors,
  persistent state, and hard gates (authorization, submission,
  safety floor).
- Templates for the daily digest, program queue, and vetting record,
  plus a fictional example digest.
- Structural validator in `scripts/validate_skill.py`.
