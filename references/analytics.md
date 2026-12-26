# Operations analytics

Lessons capture methodology. Analytics capture whether the
operation itself is pointed at the right programs. The numbers come
from queue state — `scripts/queue.py stats` computes them — never
from memory or impression.

## What is tracked

Per program entry, recorded as work happens:

- Source and category (platform, contest, VDP; web, contracts,
  API, and so on).
- Dates: found, vetted, hunt start and end, submitted, each triage
  transition, closed.
- Hunt hours, honestly estimated at close.
- Findings funnel: suspected candidates, confirmed after
  validation, submitted, accepted, rejected.
- Outcome: reward amount and currency, or the rejection reason.

## Metrics that matter

- **Acceptance rate** — accepted divided by accepted plus
  rejected, overall and per source and category. Small samples are
  labelled as such; three reports prove nothing.
- **Funnel ratios** — suspected to confirmed shows validation
  discipline; confirmed to accepted shows report quality and
  program fit. A funnel that leaks at validation means hypotheses
  are weak; a funnel that leaks at acceptance means targeting or
  framing is wrong.
- **Time per target** — hunt hours against outcome. A category
  that eats days and returns rejections is mis-ranked, whatever
  its headline rewards.
- **Reward per hunt hour**, by category and source, using only
  amounts actually received. Promised or accepted-but-unpaid
  amounts are reported separately, never blended in.
- **Responsiveness** — days to first reply and to verdict, per
  program. Slow programs carry a real cost: embargo clocks and
  operator attention.
- **Rejection reasons**, counted. Duplicate-heavy categories are
  picked over; intended-behavior rejections suggest the surface
  was misread at vetting.

## Tuning ranking with analytics

Analytics feed [ranking.md](ranking.md) as evidence, not as a
formula that overrides judgment:

- Acceptance odds for a category start from its measured rate once
  the sample is meaningful, adjusted for program age and audit
  history as before.
- Fit scores drop for categories where hunt hours per confirmed
  finding keep rising.
- A source whose programs repeatedly pause, go silent, or reject
  on unstated rules loses scope-cleanliness credit.
- Review monthly, alongside queue housekeeping. Record ranking
  changes and the metric that drove them in the daily log, so a
  later session can tell a deliberate retune from drift.

## Honesty rules

- No metric is reported without its sample size.
- Zero is reported as zero. An operation with no accepted reports
  yet has an acceptance rate of "no data", not a hopeful estimate.
- Analytics never contain operator preference values. Categories
  and outcomes are operational facts; why a program was filtered
  out at pre-filter stays private, recorded only as "pre-filter".
