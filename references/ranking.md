# Ranking

Rank vetted programs by expected value, not by the largest number on
the policy page.

```text
EV = reward x fit x scope cleanliness x acceptance odds
```

Each factor is judged from the vetting record, not from marketing
copy.

## Factors

- **Reward.** Realistic payout for the severity classes actually
  reachable, not the critical ceiling. A fixed table beats a
  discretionary range of the same size; a small program that pays
  reliably beats a large one that rarely pays.
- **Fit.** How well the surface matches available methodology:
  open-source contracts or APIs that can be audited locally fit
  better than closed systems that need live probing. Tooling on hand
  counts; tooling that would need to be built is a cost.
- **Scope cleanliness.** Clear asset lists, current versions in
  scope, and a maintained known-issues list raise the score. Stale
  scope, version ambiguity, and retired components listed without
  comment lower it.
- **Acceptance odds.** Competition level, audit history, program age,
  response-time commitments, and how much of the surface is already
  picked over. A young program with a narrow scope often beats a
  famous one with a huge ceiling.

Operator eligibility and reward preferences, supplied privately, are
applied at this step as a filter and a weighting input. Their values
are never recorded in shared state.

## Queue discipline

- One active hunt at a time, in rank order.
- A program that fails vetting leaves the queue with its reason; it
  re-enters only on new evidence, recorded as such.
- Re-rank after each target closes and when new programs pass
  vetting. Scores are dated; an old score is a hint, not a decision.
- Ties break toward the cleaner scope and the shorter path to a
  validated result.

## Analytics input

Once the operation has outcome history, measured results adjust
the factors above: acceptance rate and responsiveness per source
and category, hunt hours per confirmed finding, reward actually
received per hunt hour. `scripts/queue.py stats` computes them
from state; [analytics.md](analytics.md) defines the metrics and
the monthly retune discipline. Analytics are evidence for
judgment, with sample sizes attached — never a formula that
silently overrides a vetting record.
