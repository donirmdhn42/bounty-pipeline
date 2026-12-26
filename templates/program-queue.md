# Program queue

The canonical queue is `state/queue.json`, managed by
`scripts/queue.py` under the schema and state machine in
references/state.md. This Markdown form is the human-readable
rendering of one entry, for digests and reviews. One entry per
program ever considered. Status flow:
candidate -> vetted -> queued -> hunting -> submitted -> triaging
-> accepted -> paid -> closed, with rejected, skipped, and blocked
as defined in the state machine.

## <Program name>
- Source: <platform / contest / VDP / operator-supplied>
- Policy: <URL>
- Found: YYYY-MM-DD
- Status: <status> (since YYYY-MM-DD)
- Score: <EV score, scored YYYY-MM-DD> or unscored
- Reason: <why this status, specific>
- History:
  - YYYY-MM-DD vetted: <outcome, record link>
  - YYYY-MM-DD hunt: <surface, result>
  - YYYY-MM-DD submitted: <reference> / outcome: <pending/accepted/rejected/paid>
