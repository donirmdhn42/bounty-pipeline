# Vetting (Fase 0)

Vetting answers one question: may this program be worked, and is it
worth working? It happens before any active testing, from the
program's own live policy. Aggregator listings and old write-ups are
leads, not evidence.

## Checklist

Read the live policy page and record, with the date read:

- **Active status.** Program open now, not paused, expired, or
  superseded. Cross-check status across sources; when sources
  disagree, the program's own page wins and the conflict is recorded.
- **Scope.** Assets in scope and explicitly out. Note version pins:
  deployed contracts, tagged releases, named hosts.
- **Rules.** Rate limits, prohibited techniques, test-account rules,
  disclosure and embargo terms, safe-harbor language.
- **Reward.** Structure, ranges, currency, payment conditions, and
  whether severity is judged by the program or fixed by table.
- **Identity requirements.** What the program asks of reporters at
  submission and at payout.
- **Automation clauses.** Any prohibition or restriction on automated
  tooling or AI-assisted research. A prohibition means flag to the
  operator and do not touch.
- **Revocation signals.** Headers, notices, or page text that deny
  testing authorization, especially where they conflict with the
  published policy. A conflict makes scope uncertain: stop, record,
  escalate to the operator. Written clarification from the program
  resolves it; assumptions do not.
- **Known issues.** Published known-issues lists, audit reports, and
  accepted-risk notes, read before auditing so known behavior is not
  rediscovered as a finding.
- **Submission requirements.** Any prerequisites for submitting,
  recorded plainly for the ranking step.

## Outcomes

- **Pass** — enters ranking with a vetting record.
- **Skip** — recorded with the specific reason: paused, expired,
  scope too narrow, automation prohibited, authorization conflict,
  economics do not work, or any other concrete cause.
- **Escalate** — scope or authorization genuinely uncertain; operator
  decides. Nothing is tested while escalated.

## Evidence discipline

Quote or link the policy text relied on, with the date. If a fact
could not be verified from a primary source, label it unverified in
the record rather than smoothing it over. Vetting records are
re-read before a hunt starts; a stale record is re-vetted, not
trusted.

A bounty page that predates a protocol sunset or major incident is
not evidence the program still pays. Re-confirm active status after
any wind-down announcement before auditing. Scope that names all
deployed contracts without package IDs or public source is a coverage
gap, not an auditable surface.
