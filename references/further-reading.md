# Further reading

External sources the operation relies on. Every link below was
fetched and confirmed live on 2026-12-26. Platforms move pages and
change endpoints; re-verify before relying on any of them, and
record the date checked in the daily log when one stops working.

## Program directories and discovery entry points

- HackerOne program directory —
  <https://hackerone.com/directory/programs>. Public programs with
  launch dates and bounty ranges. The directory page is the entry
  point; each program's own policy page is the evidence.
- HackerOne API documentation — <https://api.hackerone.com/use-cases/>.
  The API is authenticated and program-scoped; it is for working
  with programs the account can access, not an open discovery
  feed. Read the current docs before scripting against it.
- Bugcrowd engagements — <https://bugcrowd.com/programs>, with a
  public JSON listing at <https://bugcrowd.com/engagements.json>
  (name, brief URL, reward summary, access status). The JSON is
  what `scripts/discover.py` reads; the brief page is the policy.
- Intigriti public programs — <https://www.intigriti.com/programs>.
  Server-rendered list distinguishing bug bounty programs from
  responsible-disclosure-only programs.
- YesWeHack public programs — <https://yeswehack.com/programs>,
  with a public JSON API at <https://api.yeswehack.com/programs>
  (title, slug, reward range, last update). Note the host: the
  `www` variant of the programs page did not resolve to the list
  when checked.
- Cantina competitions — <https://cantina.xyz/competitions>.
  Time-boxed audit competitions with published pools.
- Sherlock contests — <https://audits.sherlock.xyz>. Contest and
  bounty listings; check the current format and participation
  requirements on the page before assuming a contest is open to
  enter.
- disclose.io directory — <https://directory.disclose.io>.
  Community-maintained database of disclosure and bounty programs
  with safe-harbor maturity levels. A lead source: trace every
  entry back to the program's own policy before queueing it.

## Platform rules worth reading before hunting

- Immunefi rules — <https://immunefi.com/rules/>. Platform-wide
  prohibited behavior that applies on top of each program's own
  page, including testing restrictions and disclosure limits.
  Read the current version before working any program there;
  rules change without notice.

## Disclosure practice

- CERT Guide to Coordinated Vulnerability Disclosure —
  <https://certcc.github.io/CERT-Guide-to-CVD/tutorials/terms/cvd/>.
  The reference text for coordinated disclosure roles, process,
  and timelines. Embargo defaults in
  [lifecycle.md](lifecycle.md) follow this practice; a program's
  own published window always wins.

## Maintenance

When a link dies or an endpoint changes shape, fix it here and in
`scripts/discover.py` in the same change, and note the date. A
discovery source that cannot be verified live is removed from the
registry, not left as a hopeful guess.
