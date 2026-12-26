# bounty-pipeline

A skill for running bug bounty operations across many programs over
many days: discovery from legitimate sources, Fase 0 vetting before
any testing, expected-value ranking, one focused hunt at a time,
independent validation, operator-gated submission, post-submission
lifecycle tracking, and persistent state so nothing is processed
twice or forgotten between sessions.

It is an orchestrator. Per-target methodology — reconnaissance,
source auditing, proof of concept, validation, reporting — lives in
the companion exploit-researcher skill, which this skill invokes for
every hunt; Solana/Move targets additionally use the
solana-move-security companion.

## Self-use rule

Using this skill for bounty work is mandatory, not optional
("pake skill itu wajib"). The first action of any bounty session is
loading bounty-pipeline plus exploit-researcher (and
solana-move-security when the platform fits). Working ad hoc without
the skill loaded is a process failure and gets recorded in the daily
log. Lessons from each finished target are integrated into the
correct skill, then the repository and the active skill copy are
synced, reloaded, verified identical, and validated before the next
target starts.

## Layout

- `SKILL.md` — the operating loop and hard gates, in brief.
- `references/` — core loop, discovery, vetting, ranking, state,
  gates, scheduling, post-submission lifecycle, analytics, and
  verified external references in detail.
  `references/state-schema.json` is the machine-readable state
  schema.
- `templates/` — daily digest, program queue, and vetting record.
- `examples/` — fictional filled-in digest and queue state.
- `scripts/` — standard-library-only Python tooling:
  - `check_tools.py` — tool availability and companion-skill
    preflight (`--preflight`).
  - `queue.py` — JSON queue state: init, add (dedupe), list, show,
    update (state-machine checked), validate, stats, prune.
  - `digest.py` — render the daily digest from state, operator
    decisions first.
  - `discover.py` — read-only discovery from verified public
    sources; never submits or authorizes anything.
  - `approvals.py` — the pending-approval queue; resolving records
    the operator's decision and executes nothing.
  - `validate_skill.py` — structural validation; run it after any
    edit.

## Principles

Vet before hunting. Rank by expected value, not headline reward.
Validate independently and label honestly, including zero results.
The operator approves authorization for off-platform targets and
sends every submission; automation never auto-submits and never
auto-authorizes. Submitted is not acknowledged, triaging is not
accepted, and accepted is not paid — each state is tracked with its
own SLA and embargo. A `state/PAUSED` flag halts discovery and
hunting immediately (kill-switch). Lessons are generalized,
disclosure-audited, and synced between the repository and the
active skill copy before the next target starts.

Operator eligibility and reward preferences are applied at ranking,
supplied privately through local configuration that is never
committed. See `.gitignore` for the paths reserved for it.

## License

MIT. See [LICENSE](LICENSE).
