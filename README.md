# bounty-pipeline

A skill for running bug bounty operations across many programs over
many days: discovery from legitimate sources, Fase 0 vetting before
any testing, expected-value ranking, one focused hunt at a time,
independent validation, operator-gated submission, and persistent
state so nothing is processed twice or forgotten between sessions.

It is an orchestrator. Per-target methodology — reconnaissance,
source auditing, proof of concept, validation, reporting — lives in
the companion exploit-researcher skill, which this skill invokes for
every hunt.

## Layout

- `SKILL.md` — the operating loop and hard gates, in brief.
- `references/` — core loop, vetting, ranking, state, and gates in
  detail.
- `templates/` — daily digest, program queue, and vetting record.
- `examples/` — a fictional filled-in daily digest.
- `scripts/validate_skill.py` — structural validation; run it after
  any edit.

## Principles

Vet before hunting. Rank by expected value, not headline reward.
Validate independently and label honestly, including zero results.
The operator approves authorization for off-platform targets and
sends every submission. Lessons are generalized, disclosure-audited,
and synced between the repository and the active skill copy before
the next target starts.

Operator eligibility and reward preferences are applied at ranking,
supplied privately through local configuration that is never
committed. See `.gitignore` for the paths reserved for it.

## License

MIT. See [LICENSE](LICENSE).
