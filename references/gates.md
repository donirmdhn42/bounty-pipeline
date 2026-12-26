# Hard gates

Gates are where the loop stops and a human decides. They are not
bureaucracy; they are the difference between an operation and a
liability.

## Authorization gate

- **Official platforms.** Enrollment plus a published scope is
  authorization. Work inside the scope, at the stated rates, under
  the stated clauses, without asking again.
- **Off-platform programs and VDPs.** A standalone policy page, a
  security.txt, or a repository SECURITY file is a lead, not yet
  permission for active testing. The operator confirms authorization
  — ideally written confirmation from the program — before anything
  beyond read-only discovery.
- **Conflicting signals.** If a live response denies testing
  authorization while a policy page grants it, scope is uncertain.
  Stop contact, record both signals, escalate. Only the program's own
  written clarification or an operator decision resolves it.
- **Automation prohibitions.** A program that prohibits automated or
  AI-assisted research is flagged to the operator and left untouched
  unless the operator directs otherwise with full knowledge.

## Submit gate

The operator sends every submission. The loop prepares the final
text, shows it exactly as it will be sent, and waits. No
auto-submission, no sending on a stale approval, no duplicate sends:
before any submission, check the queue for an existing report on the
same issue.

## Safety floor

These hold regardless of program rules or operator enthusiasm:

- No exploitation against live systems beyond what a program
  explicitly authorizes for proof, and never against real user funds
  or data.
- Own accounts, own data. If real user data is encountered, stop at
  minimal proof, do not collect or spread it, and report.
- Nothing destructive: no deletion, no defacement, no persistence.
- No denial of service, no credential attacks, no social
  engineering.
- Rate limits and cooldowns are respected even when a program does
  not state them; conservative defaults apply.
- Eligibility, identity, and sanctions requirements of a program are
  followed as written. Ineligibility is a skip reason, not a problem
  to route around.

## Escalation format

When a gate stops the loop, record in the daily log: the gate, the
evidence, the decision needed, and what work continues meanwhile.
Other targets proceed; a blocked target never blocks the operation.

## Approval queue

Gates only work if the decision reaches the operator without the
operator having to watch the loop. Every gate stop creates an
entry in `state/pending-approvals.json` via
`scripts/approvals.py add`, with kind (`authorization`, `submit`,
or `decision`), program, the exact decision needed, and a
reference to the prepared material (final report text, vetting
record, evidence). Queue entries blocked on a decision also carry
an `approval_needed` marker.

Surfacing rules:

- The daily digest opens with pending approvals, before any other
  section. `scripts/approvals.py list` prints the same queue on
  demand.
- An approval stays pending, and keeps surfacing, until the
  operator resolves it. Age is shown; old approvals are a signal
  to re-present the decision more clearly, not to act on it.
- Resolving an entry records the operator's decision and date. It
  executes nothing: a resolved submit approval still means the
  operator sends; a resolved authorization still bounds testing
  to the confirmed scope.
- Automation prepares and surfaces. It never auto-submits, never
  auto-authorizes, and never treats silence, an old approval, or
  a similar past decision as approval for a new case.
