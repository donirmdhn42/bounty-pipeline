# Program discovery

Discovery keeps the queue fed without turning into scraping. It is
read-only, it runs on a schedule, and it stops at the queue: a
discovered program is a candidate, not permission to test anything.
Vetting decides that later, per [vetting.md](vetting.md).

## Legitimate sources

Use sources that publish programs on purpose:

- **Established bounty platforms** — public program directories and
  their official APIs or feeds (for example HackerOne, Bugcrowd,
  Intigriti, YesWeHack). Platform listings are leads; the program's
  own policy page is the evidence.
- **Audit contests** — contest platforms that announce scoped,
  time-boxed reviews with published rules and prize terms.
- **Public VDPs with a published scope** — a security policy page or
  `security.txt` that names in-scope assets and a reporting channel.
- **Program announcements** — the project's own site, docs, or
  repository `SECURITY.md`, found through the sources above or
  supplied by the operator.

Not sources: leaked or private program lists, aggregator pages that
republish scope without linking the original policy, search-engine
dorking for exposed assets, and anything that requires testing a
target to learn whether a program exists. If a listing cannot be
traced to a primary policy page, it does not enter the queue.

## Cadence

- **Daily, light.** Check platform feeds and saved searches for new
  or materially changed programs. This is a few read-only requests,
  not a crawl. Record what was checked, even when nothing is new.
- **Weekly, deep.** Re-read the directories for categories the
  operation works in, and re-check queued candidates whose vetting
  is stale.
- **Monthly, housekeeping.** Revisit skipped programs only where the
  skip reason could have changed — a paused program reopening, a
  scope expansion, new reward terms. A skip with a permanent reason
  stays skipped.
- **Event-driven.** An operator-supplied target enters the queue
  directly, marked as operator-supplied, and still goes through
  vetting before any hunt.

Discovery never pre-empts the hunt. If a target is active, discovery
runs at the daily-light level and new candidates wait in the queue.

## Dedupe against state

The program queue is the dedupe authority (see
[state.md](state.md)). Before adding a candidate:

1. Normalize the identity: program name, policy URL, and the
   organization behind it. The same program listed on two platforms,
   or under a product name and a company name, is one entry with
   both sources noted.
2. Check every queue status, not just active ones. A program closed,
   skipped, or already hunted is not rediscovered as new.
3. A known program re-enters only on a material change — reopened
   after a pause, new scope, changed reward or rules — and the
   change is recorded in its existing entry with the date. The
   history stays attached; it is not reset.
4. Record for each new candidate: name, source, policy URL, date
   found, and the one-line reason it might fit. Nothing else is
   needed at this stage; vetting collects the rest.

## Paused and status cross-check

Program status is where discovery most often goes wrong: an
aggregator or an old listing says a program is open while the
program itself has paused or ended it. Before a candidate leaves
discovery:

- Read the status on the program's own policy page, with its date.
  The program's page wins over any listing.
- Cross-check a second source when the first is an aggregator, a
  cached page, or undated. When sources disagree, record the
  conflict and treat the program as not yet vetted — never as open
  by default.
- Look for the quiet endings: submissions closed, rewards suspended,
  program superseded by a newer one, scope page removed, or an
  announcement with an end date that has passed.
- A paused or ended program is recorded as skipped with the evidence
  and date, so the next sweep does not rediscover it. It re-enters
  only through the monthly housekeeping check above.

## Rate limits and politeness

- Prefer official APIs and feeds over page scraping, and use
  conditional requests or caching where the source supports them.
- One sweep, one pass. Do not re-request a directory because a
  result looked interesting; note it and read the policy page once.
- Keep intervals conservative and respect each platform's published
  limits and terms. A `429` or an explicit block stops discovery
  from that source for the day; record it in the daily log instead
  of retrying around it.
- Discovery traffic identifies itself honestly where a source asks
  for a user agent or contact. No rotation tricks, no evasion.

## Private preferences stay private

Operator eligibility and reward preferences are applied at the
pre-filter step, after discovery and before deep vetting. The values
live in local operator configuration, supplied privately. They are
never written into this repository, the queue, vetting records, or
the daily digest — a candidate filtered out this way is recorded
with a neutral reason such as "pre-filter", with no detail. Anyone
reading the public methodology should learn that a pre-filter
exists, and nothing about what it contains.

## Fictional example

Northwind Ledger, a fictional payments project, appears in a
platform feed on the daily sweep. The queue has no entry under that
name, its policy URL, or its parent company, so it is added as a
candidate with source, policy URL, and date. The listing says the
program is open; the policy page, updated two months earlier, says
submissions are paused until further notice. The conflict is
recorded, the program is skipped as paused with that evidence, and
it will only be rechecked in monthly housekeeping. No preference
values, no testing, and no rediscovery next week.
