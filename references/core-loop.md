# Core loop

One cycle per operating day, continuous across days. The loop is a
pipeline with gates, not a scanning schedule: most days are discovery,
vetting, and one focused hunt.

## 0. Startup

Before the loop, every cycle: check the pause flag, load the
skills (bounty-pipeline, exploit-researcher, and
solana-move-security when the target platform fits), run the
companion pre-flight, read queue state and pending approvals, and
surface operator decisions first. The full sequence, trigger
options, cooldowns, and failure handling are in
[scheduling.md](scheduling.md). A cycle that cannot complete
startup does not improvise; it records why and stops.

## 1. Discovery

Legitimate public sources only: established bounty platforms, audit
contests, and public VDPs with a published scope. Read-only. Every
candidate is deduped against the program queue and vetting history
before it enters the pipeline; a program already vetted or hunted is
not rediscovered as new. Sources, cadence, rate limits, and the
paused-status cross-check are specified in
[program-discovery.md](program-discovery.md).

Record for each candidate: name, source, policy URL, date found, and
the one-line reason it might fit.

## 2. Pre-filter

Apply operator eligibility and reward preferences, supplied privately,
before spending effort on deep vetting. Preferences live in local
operator configuration, never in this repository and never in logs
that leave the operator's machine. A candidate that fails the
pre-filter is recorded as skipped with a neutral reason.

An operator may override the pre-filter for a specific target they
supply directly; the override is recorded in the queue entry.

## 3. Vetting (Fase 0)

Full procedure in [vetting.md](vetting.md). No hunt starts on an
unvetted program. Vetting failure means skip with a recorded reason.

## 4. Ranking

Expected value across vetted programs, per [ranking.md](ranking.md).
Re-rank when new programs pass vetting or when a hunt closes.

## 5. Hunt

Pre-flight first: `scripts/check_tools.py --preflight` must confirm
exploit-researcher is installed and loaded (and
solana-move-security for Solana or Move targets). If a companion
skill is missing, the hunt step stops and the operator is told;
discovery and queue work may continue.

Work the top-ranked program through the exploit-researcher skill:
scope analysis, attack-surface mapping, hypothesis-driven testing,
proof of concept. Conservative rates, program limits respected, own
accounts and own data only. One target at a time; parallel lanes
inside a target are fine, parallel targets are not.

## 6. Independent validation

Every candidate finding, before it is called a finding:

- Mechanism confirmed from primary evidence, not scanner output.
- Reproduced at least twice in clean conditions.
- An independent validator, tasked with killing the claim, reviews
  candidates that survive.
- Duplicate, known-issue, and successor-fix checks: audit reports,
  known-issues files, changelogs, and whether a newer version already
  removed the bug class or the vulnerable version was retired because
  of it.
- Severity follows demonstrated impact. No overclaiming; caveats are
  stated, not buried.

## 7. Report and submit gate

Write the report in natural language with caveats up front: what was
proven, what was not, and what could make the program reject it. Then
stop at the submit gate — the operator reviews and sends. See
[gates.md](gates.md).

## 8. Retro

Capture lessons as they are learned, generalized with no target
detail. Integrate them when a target closes: disclosure audit,
validator pass, then sync repository and active skill copies,
reload, and verify the two are identical. Reconcile any drift between
the copies before integrating.

## 9. Post-submission tracking

Submitted reports keep moving through triage, acceptance, and
payment on their own timers. Each cycle checks acknowledgement
and embargo clocks, records replies, and surfaces anything needing
an operator decision. Procedure in [lifecycle.md](lifecycle.md).

## 10. Log and continue

Close the day with a digest generated from state by
`scripts/digest.py` (template:
[../templates/daily-digest.md](../templates/daily-digest.md)),
operator decisions first. Update the queue, respect rate limits
and cooldowns, and leave the next cycle a resume point in state,
not in memory. A long run of zero-finding days triggers the
re-rank and widening procedure in [scheduling.md](scheduling.md),
informed by [analytics.md](analytics.md).
