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

## Concrete entry points

Verified live 2026-12-26; re-verify before relying on any of them,
and see [further-reading.md](further-reading.md) for notes.
`scripts/discover.py --list-sources` prints this registry.

| Source | Entry point | Form | How it is read |
| --- | --- | --- | --- |
| HackerOne | https://hackerone.com/directory/programs | HTML directory | Manual or browser read; the API (https://api.hackerone.com/use-cases/) is authenticated and program-scoped, not an open feed |
| Bugcrowd | https://bugcrowd.com/engagements.json | Public JSON | `discover.py fetch --source bugcrowd`; brief page at https://bugcrowd.com/programs is the policy |
| Intigriti | https://www.intigriti.com/programs | HTML list | Manual or browser read; distinguishes bounty from disclosure-only |
| YesWeHack | https://api.yeswehack.com/programs | Public JSON | `discover.py fetch --source yeswehack`; list page https://yeswehack.com/programs |
| Cantina | https://cantina.xyz/competitions | HTML list | Manual read; contest windows and pools on the page |
| Sherlock | https://audits.sherlock.xyz | HTML list | Manual read; confirm current format and entry requirements |
| disclose.io | https://directory.disclose.io | HTML database | Lead source only; trace to the program's own policy |

Rules for every entry point: read-only, official pages and APIs
only, platform terms respected, one pass per sweep. A JSON listing
is a lead with a name and a pointer; it is never scope evidence.
Where a listing gives no policy URL, the candidate is recorded
with the name and source and the policy URL is filled in at
vetting from the program's own page — never constructed by
guessing a URL pattern.

## Saved searches

The daily sweep applies the operation's standing filters, kept in
`state/saved-searches.json`:

```json
{"keywords": ["vault", "bridge"], "categories": ["contracts", "api"]}
```

Keywords match candidate names and taglines; categories match the
queue category vocabulary. `discover.py --saved` applies them
client-side after a fetch. Saved searches narrow attention; they
are not the pre-filter. Operator eligibility and reward
preferences stay in private configuration and are applied later,
per the private-preferences section below — they are never encoded
in saved searches that could be shared.

## Candidate output format

Discovery produces candidates in one shape, whether from
`discover.py` or by hand:

```json
[{"name": "ExampleSwap", "source": "bugcrowd",
  "policy_url": "https://bugcrowd.com/engagements/exampleswap",
  "found_at": "2026-03-14", "reason": "new listing, contracts in scope"}]
```

`discover.py --add` feeds this into the queue as `candidate`
entries with dedupe against queue and archive, reporting what was
added and what was already known. Nothing in discovery authorizes
testing; candidates wait for pre-filter and Fase 0 vetting.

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
