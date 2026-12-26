# Post-submission lifecycle

Submission is the middle of a report's life, not the end. This
reference covers tracking replies, the timers that govern follow-up
and disclosure, and how program answers are handled. The state
machine these steps move through is defined in
[state.md](state.md); the operator gates are in
[gates.md](gates.md).

## Status honesty

Four different facts, never conflated in the queue or the digest:

- **Submitted** — the operator sent it. Nothing is known yet.
- **Acknowledged / triaging** — the program replied or moved the
  report. Still no verdict.
- **Accepted** — the program confirmed the issue and a reward or
  credit decision exists.
- **Paid** — value actually received. An accepted report with no
  payment yet is not paid, and the digest says so.

Each transition is recorded with its date and evidence (reply
reference, platform status) in the queue entry's history.

## Timers

Two clocks start at submission. Both are recorded in the queue
entry's `submission` object when the report is sent.

- **Acknowledgement SLA.** If the program publishes a response
  commitment, `ack_due` is submission date plus that window. If it
  publishes none, use a conservative default of 14 days before the
  first polite follow-up. One follow-up per window, short, with
  the report reference and one specific question. After two
  unanswered follow-ups, stop chasing: mark the entry, note it in
  analytics as a responsiveness signal, and let the embargo clock
  govern what happens next.
- **Disclosure embargo.** `embargo_until` is submission date plus
  the program's disclosure window when one is published; otherwise
  90 days is the working default, matching common coordinated
  disclosure practice. Nothing about the report — not even its
  existence for a specific program, where the program's rules say
  so — is published before the embargo lifts or the program
  agrees in writing. An embargo expiring is surfaced to the
  operator as a decision, never acted on automatically.

`scripts/digest.py` flags submissions whose `ack_due` has passed
and embargoes expiring within the next 14 days, so timers are seen
without anyone remembering them.

## Handling program replies

Every substantive reply goes back to the operator before any
commitment is made. The loop drafts; the operator decides.

- **Request for more detail.** Draft the answer from the recorded
  evidence: reproduction steps, versions, impact bounds. Answer
  what was asked, concede points the program is right about, and
  do not widen the claim under pressure. New testing to answer a
  question stays inside the original scope and authorization.
- **Duplicate or known-issue rejection.** Three cases, handled
  differently: a true duplicate is accepted gracefully and closed;
  a different root cause or impact gets one structured reply
  showing the delta and a control case; an intended-behavior
  rejection gets one reply testing whether the scenario violates
  the program's own stated rationale. One reply each, then the
  operator decides whether it continues. The rejection reason is
  recorded verbatim in the queue history — it is ranking data.
- **Severity dispute.** Argue from demonstrated impact against the
  program's own severity table, with numbers. No adjectives, no
  threats, no disclosure leverage.
- **Acceptance.** Record the decision, the reward terms, and any
  identity or payout steps the program requires. Payout details
  are exchanged only through the program's official channel, and
  only after the operator approves sending them.
- **Silence.** Governed by the SLA timer above. Silence is
  recorded as silence, not interpreted as acceptance or rejection.

## Closing a report

A report closes when it is paid, finally rejected, or withdrawn by
operator decision. Closing records: final status, dates for each
transition, reward amount and currency if any, and the generalized
lesson if there is one. The program entry then returns to the
queue's normal discipline — closed programs re-enter only on a
material change, per [program-discovery.md](program-discovery.md).
