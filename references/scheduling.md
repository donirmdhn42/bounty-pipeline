# Scheduling and continuous operation

The loop runs on a trigger, not on good intentions. This reference
defines how a cycle starts, how it resumes after interruption, and
how the operator stops it. Automation prepares and surfaces work;
it never submits a report and never authorizes testing. Those gates
stay with the operator, per [gates.md](gates.md).

## Trigger options

Pick one; all three run the same startup sequence below.

- **Cron or timer.** A daily job at a fixed local time runs one
  cycle: discovery at the daily-light level, queue and approval
  review, then the hunt step if a target is active or queued. The
  job's output is the daily digest, not a chat message.
- **Daemon or wake hook.** A long-running watcher wakes on a
  schedule or on an event (a new program announcement, a triage
  reply landing in the inbox) and runs the same cycle. Event wakes
  are for surfacing, not for acting early: a reply wake produces an
  approval-queue entry for the operator, nothing more.
- **Manual session start.** The operator or the agent starts a
  session and runs the startup sequence by hand. This is the
  fallback when no scheduler is configured, and the mode every
  other trigger must be able to reproduce exactly.

Whatever the trigger, one cycle at a time. A lock file or an
equivalent single-instance guard in the state directory prevents
two cycles from writing the queue concurrently; a second trigger
that finds the lock held records that fact and exits.

## Startup sequence

Every cycle, in order, before any discovery or hunting:

1. **Pause check.** If `state/PAUSED` exists, stop. Record the
   paused state in the daily log and exit. Only the operator
   removes the flag.
2. **Load the skills.** bounty-pipeline first, then
   exploit-researcher, plus solana-move-security when the active
   or queued target is a Solana or Move program. If a required
   skill is not loaded, stop and load it; do not improvise the
   loop from memory. Using the skills is mandatory, not optional.
3. **Pre-flight companion check.** Run
   `scripts/check_tools.py --preflight`. It verifies the
   exploit-researcher skill is installed next to this one and
   reports whether solana-move-security is present. A missing
   exploit-researcher stops the hunt step and is reported to the
   operator; discovery and queue maintenance may continue.
4. **Read state.** The queue (`state/queue.json`), pending
   approvals (`state/pending-approvals.json`), and the last daily
   log entry. Resume from state, never from session memory: an
   interrupted hunt resumes at its recorded status, a submitted
   report stays submitted until a reply is recorded.
5. **Surface approvals.** Anything in the approval queue is shown
   to the operator first, before new work. See
   [gates.md](gates.md) for what belongs there.
6. **Run the loop.** Discovery, pre-filter, vetting, ranking, hunt,
   validation, report, retro, log — per
   [core-loop.md](core-loop.md), skipping steps the state says are
   already done today.
7. **Close the cycle.** Update the queue, generate the digest with
   `scripts/digest.py`, release the lock. A cycle that changed
   nothing still writes its digest line: checked, nothing new.

## Cooldowns

- One discovery sweep per source per day at the daily-light level;
  the weekly and monthly passes are in
  [program-discovery.md](program-discovery.md).
- After a hunt closes, the next hunt starts no earlier than the
  next cycle, so lessons integration and re-ranking happen first.
- A source that returns `429` or an explicit block is done for the
  day. Record it; do not retry around it.
- Triage follow-ups follow the timers in
  [lifecycle.md](lifecycle.md), not the daily cycle.

## Many zero-finding days

Zero findings is a normal result, but a long run of them is data.
After several consecutive cycles with no confirmed candidate:

1. Re-rank the queue with current analytics
   ([analytics.md](analytics.md)): categories and platforms with
   poor acceptance or poor fit sink, whatever their headline
   reward.
2. Widen discovery within the operator's eligibility preferences —
   adjacent categories, contest formats, newly launched programs —
   without relaxing the pre-filter itself.
3. Re-check skipped programs whose skip reason could have changed
   (reopened, new scope, changed terms), per the monthly
   housekeeping rule.
4. If the queue head is stale and nothing new passes vetting, tell
   the operator plainly in the digest: queue exhausted at current
   preferences, with the counts. Widening eligibility is an
   operator decision, recorded as such.

## Operator control

- **Pause:** create `state/PAUSED`. The next cycle stops at step 1.
  Work in flight finishes its current write, then stops.
- **Resume:** remove `state/PAUSED`. The next cycle runs the full
  startup sequence; nothing is assumed from before the pause.
- **Kill switch:** pause plus disabling the trigger (cron entry,
  daemon, wake hook). State stays on disk, untouched, so resuming
  later is a restart from state, not a rebuild.
- No code edits are needed for any of these. If stopping the
  operation requires editing a script, the control design has
  failed.

## Failure handling

- **Source down or rate-limited:** record source, error, and date
  in the daily log; continue with the other sources. A failed
  source is not an empty source.
- **Error mid-hunt:** the target's queue entry records where work
  stopped and why; status moves to `blocked` with the reason if it
  cannot continue. Other targets proceed. A blocked target never
  blocks the operation.
- **Missing tool:** `scripts/check_tools.py` reports it; the hunt
  adapts to the tooling present or the target is re-ranked for
  fit. Never claim a test level ran when its toolchain is absent.
- **Corrupt or half-written state:** `scripts/queue.py validate`
  checks the schema. Writes are whole-file replacements from the
  scripts, so a crash mid-write leaves either the old or the new
  file, and history entries show which.
- **No noisy retries.** One retry for a transient network error,
  then record and move on. Retry loops against a platform are a
  rate-limit violation wearing a recovery costume.
