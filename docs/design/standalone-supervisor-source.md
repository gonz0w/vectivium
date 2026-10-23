# Standalone foreground supervisor: approved MVP source EDD/TDD

The MVP direction is approved conditionally on the required
[finished-product backlog](../STANDALONE-BACKLOG.md). Manual foreground service,
certificate import, stopped updates and explicit recovery are intermediate.
This authorizes source preparation and portable/intercepted checks, not live
installation/root execution, ports, credentials, deployment or security changes.
Operational entry remains closed pending native qualification. The subsequent
[package/service source design](standalone-service-source.md) extends this MVP's
missing-root and local-control/rc scope; its source approval grants no live effect.

## One independent authority

The unprivileged check/render preview remains unchanged. A separately tagged
standalone root actor accepts only fixed typed install/stage/start/apply/recover
operations. No arbitrary command, PID, configuration fragment, callback, suite
account, AGPAIR descriptor, CONTROL match or inspector is a prerequisite. Every
route must explicitly select inspection=none; required/unknown inspection refuses.
The HAProxy engine and external TLS requirements remain unchanged.

Root is the configuration authority. Existing /etc/vectivium and /var/db/vectivium
are protected anchors; the actor's distinct namespace is standalone. State,
generations, journal and fixed input directory are root:wheel0700; single-link
regular files are0600. Every parent is opened and verified descriptor-relatively,
no-follow/CLOEXEC/localFFS, with stable held-file/name identities. Read-only
ancestors may remain read-only; mutation parents/files must be writable. No setuid,
account creation, management listener, rc/autostart, in-place update, ownership
repair or deletion is added. Missing/conflicting roots refuse; source install
initializes only a fresh standalone state namespace under existing trusted roots.
Install does not install packages or configure a live OS service.

The input model is existing preview-v1. Privileged admission restricts public PEM
and pool CA references to fixed protected standalone input names. Import snapshots
the actual model and material bytes; the closed renderer binds immutable generation
paths, disables implicit certificate sidecar loading and raw/process extensions.
Actual crypto and exact-package validation are native source leaves, never run by
portable tests. Hash IDs identify content, not trust, freshness or running owners.

## Finite state and durable ordering

Keep at most16 immutable generations, each at most3MiB file data; model64KiB,
public PEM80KiB, up to32 CA PEMs32KiB each, rendered configuration1MiB. Keep at
most4096 fixed209-byte journal records (magic8, sequence8, phase1, current64,
previous64, staged64). File data is therefore bounded by48MiB
plus856064 journal bytes; filesystem allocation/metadata is separate and remains
unqualified. Full inventory refuses new generations; malformed, partial or unknown
inventory refuses every operation. No automatic
pruning or erasing failures; safe automated retention is required backlog work.

One exclusive nonblocking writer lock lasts through any child lifetime. Each
journal record is exclusively created, written, exact-read-back checked, file and
directory synced and closed once before its transition is relied on. Record
sequence/phase/current/previous must match the predecessor. A partial append or
unknown close stays uncertain and blocks replacement. It is not repaired from a
receipt, content hash, elapsed time, free lock or caller flag.

Install prepares an empty namespace only. Stage publishes an immutable candidate,
records validation intent and validates it before committing staged selection,
without changing current/previous. Repeated input may reuse a retained generation
only after the store re-reads its entire protected snapshot and compares every
file byte, exact file closure and model-derived name. No directory or file is
rewritten, repaired or removed; the content ID alone is insufficient. Reuse still
records fresh validation intent and runs the ordinary validator before selection.
It consumes journal capacity and the original operation clock as usual, but no
new generation slot. This also permits explicit re-selection at the16-generation
limit while new content still refuses. A mismatch/unknown read blocks dependent
work and retains uncertainty. Start uses the first staged candidate, or
explicitly restarts certainly stopped current when no staged selection exists.
Apply requires a certainly stopped prior generation and
starts only the explicitly selected staged candidate. Recover requires a certainly
stopped history and explicitly selects the retained previous generation, which is
re-read/revalidated. Neither a start failure nor recovery failure automatically
selects or starts another generation.

Before each attempted validation or serving child birth, persist validating or
starting intent with chosen generation and previous generation. An interrupted
validation intent is uncertain too; known validation failure records rejection
without selecting the candidate. Hold the actual config descriptor and its material/name
identities. Own the original foreground HAProxy process and its sole consuming
wait. Start success alone is not service readiness; no traffic-ready claim is
issued. A known terminal wait persists stopped/failed state. Unknown start/wait/
close, helper death or interrupted starting intent makes the next invocation
refuse. Actual retirement/containment evidence is needed to resolve that state;
this MVP offers no clear-uncertainty switch or recovered-PID kill operation.

The existing original-child/kqueue algorithm and protected-file discipline are
adapted without changing the paired actor. Cancellation uses one TERM origin,
2s grace and4s total, no renewed deadline, late signal, concurrent Wait/Signal,
group kill, process lookup or automatic restart. Startup preparation has one4s
deadline shared with validation. If it is exhausted before retirement there is
no late signal budget: custody remains unknown. A native validation process and
serving child, if needed, are strictly
sequential original owners; no concurrent second service is admitted. Blocking
syscalls, exact package privileges/drop/chroot, /dev/fd behavior, parent death,
resources and real timing remain native gates. Existing runtime refusals stay.

## Behavioral portable acceptance

Exercise the real private coordinator with synthetic in-memory file/process
boundaries, not native constructors. No exported test provider or caller proof
is a production authority. Cover invalid/required-WAF input, fixed material path
escape, missing/extra material, immutable copies and output limits; exact journal
encoding/truncation/sequence/phase errors; install conflicts, validation failure,
stale/busy/full state, stage without selection change, stopped apply and explicit
previous recovery; failure at create/write/readback/fsync/close and birth/wait;
starting-intent crash, no automatic fallback, cancellation and unknown custody.
Include unchanged stage/apply/restart with previous-generation preservation,
explicit retained re-selection at full capacity, and retained content/read failure
with no repair, validation or child birth. These are source-only operation checks,
not native filesystem reuse evidence or service readiness.
Tests assert attempted operations and final retained state, not just returned
booleans. Actual root/filesystem/crypto/HAProxy/ports remain unexecuted; scoped
OpenBSD source builds/vet do not establish runtime acceptance.
