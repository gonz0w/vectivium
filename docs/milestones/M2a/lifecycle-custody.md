# Fixture lifecycle and observer correction

Source-only issue #11 correction on canonical base
`434e60ab3f1c05b0de26bf6ef98052c949da5e71`. The owner authorized finite injected
regressions, independent review and normal source PR gates. No native entry,
approval, frozen packet or historical evidence is modified or reused.

## Finding and engineering design

The old helper and coordinator callers consumed the leader wait before group
teardown. Once an original group empties after reap, sampled PID/birth/argv/PGID
cannot reserve it against reuse. No actual reuse incident is asserted. Existing
original members do reserve their group; the gap requires that group to empty.

Both fixture variants require default SIGCHLD and waitid/WNOWAIT before spawn.
An immutable born Popen/PID binding retains the leader unreaped through the last
group signal. Completion observation never calls poll/wait/communicate or Popen
signal helpers. Actual wait4 consumption is latched before fallible decoding;
genuine exit status/rusage are retained. Consumed/lost custody never regains signal
rights. Unresolved strong handles prevent silent destructor polling.

The internal worker creates a new group in the coordinator session. Its guardian
joins that group, ignores TERM and verifies actual PID/PGID/session before atomic
readiness. The coordinator validates born observations and readiness before
opening the worker gate. Guardian membership reserves the group if the coordinator
dies. Bounded ps helpers use separate sessions, so queries do not appear as
worker-group survivors. The keeper excludes only itself when checking other live
members; while it lives, it cannot claim group absence. Before self-inclusive KILL
it attempts durable intent and uncertainty; persistence failure cannot suppress
the independently owned stop. Actual self membership is checked again afterward,
and only one final stop is attempted. Drain/PS failure also attempts that final
owned stop. No later success receipt is possible. Guardian
exit or -KILL is not a product/native result. Parent teardown stops before actual
reap and observes afterward without further group signals. Remaining descendants
are quarantined; separately detached sessions are outside the group claim.

External finish/jobwatch have no born worker/coordinator wait. They persist
cancellation, observe/wait for the coordinator/in-group keeper, or quarantine.
Sampled birth/argv never authorizes signals. Unknown quiescence prevents deletion;
a wedged coordinator without kernel custody is not automatically terminated.

Darwin EPERM remains a refused signal. Only a complete fresh zombie-only group
observation, with the unreaped original leader present, can permit subsequent
reap. Unknown/live observations fail. Stop/final-stop/reap/guardian/each-stream/
log-close/group/receipt stages are independent; errors retain the primary failure
and prevent cleanup success. Original resource, serial and deadline limits remain.

The observer's later completion aliases formerly reset positive history. The pure
ObservationLedger shares history only for exact PID/birth/actual-PGID identities;
a bare alias resolves only to one explicit incarnation. Reuse, ambiguous births,
changed groups, malformed rows and rebound roles fail closed. The real readiness
consumer uses this policy. Ready/watch records include both births and actual
group; future observers can use the same ledger. Historical external observers
remain unchanged. Observation history proves neither current absence nor custody.

Future handle receipts retain exact selectors/status/stderr, before/after process
incarnations, bounded raw output and per-FD type/device/inode/name fields. Missing
names or filesystem identity remain uncertainty. A successful selector with no
descriptors proves only its available no-match observation; no global lsof
completeness or secure erasure is asserted. Original unnamed historical objects
cannot be retroactively identified by PID/FD.

## Behavioral test design

| ID | Independent oracle |
| --- | --- |
| LC-01 | Zombie completion observes without consuming wait; original leader reserves descendants. |
| LC-02 | Consumed/lost leader followed by a foreign group gets no positive signal. |
| LC-03 | Actual wait latches before decoding; subsequent stop/reap cannot repeat it. |
| LC-04 | External recovery cannot signal a matching live coordinator or delete after unknown quiescence. |
| LC-05 | Guardian readiness follows membership and TERM-ignore; live keeper never claims group absence. |
| LC-06 | Self-inclusive KILL persists intent first; no later success is accepted. |
| LC-07 | Finalizer failures cannot suppress later stages or mask the primary failure. |
| OB-01 | Later short-lived alias inherits its previously observed exact incarnation after exit. |
| OB-02 | PID reuse, changed PGID and ambiguous/malformed snapshots cannot inherit positive history. |
| FH-01 | Raw handle fields retain PID/FD/type/device/inode/name; missing fields never become global absence. |

Run fully injected process/wait/signal checks first, then both fixture suites with
mocked native interfaces in the retained deny-network Mac boundary: 240 seconds
work / 300 seconds total, 90 CPU seconds/process, fd64, 8 MiB/file and 64 MiB
aggregate temporary output. Preserve failures/logs. Run foundation and immutable
standards checks and inspect the complete diff. No Go/product source changes,
native entry, guest, listener, package acquisition or real credential is required.
Future native qualification needs corrected verified source, a new reviewed packet
and fresh specific authority; consumed approvals remain consumed.

The first full mock replay retained one failing provenance check: it compared
current corrected sources to the historical B1 review manifest. That manifest
remains immutable. The separate [current source review](lifecycle-custody-sources.json)
retains its byte/hash identity and binds the complete current executor/test
closure of both variants. The audit checks exact coverage and every current hash.
This is source-review metadata, not a native packet or execution authority.
Unchanged historical records retain their original byte/hash values; the five
superseded host/lifecycle/test records are explicitly labeled current revisions.
Historical B1 qualification does not carry forward to this corrected source.
The discovery audit likewise preserves its exact historical command-closure
record and unchanged guest script/command bindings. Its two corrected host-side
bindings use the current source review and carry no native qualification. The
second replay exposed this stale discovery binding and an unnecessarily short
per-suite timeout; both failed outputs remain retained. The outer 240-second work
and 300-second total cooperative bounds are the sole replay wall-clock owner;
per-process CPU90, fd64, file8MiB and aggregate64MiB bounds remain unchanged.
