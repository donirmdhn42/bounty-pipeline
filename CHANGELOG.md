# Changelog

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
