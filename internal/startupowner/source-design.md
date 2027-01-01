# Root startup owner: bounded source refinement

The [approved request-path source continuation](../../docs/design/paired-frontend-source.md)
now adds fixed protected frontend configuration/material loading, real control
comparison and original-child composition. Native files require all three source
tags (startup, pair and guard); `RunSource` remains unconditional refusal. The
child receives only its exact held read-only configuration as fd3, using
`-db -f /dev/fd/3`. History/lock and every other parent descriptor stayCLOEXEC.
Known CONTROL failure is conservatively uncertain because the client's error
API exposes no successful-close attestation; it retains the writer/actual owners.
An existing uncertain close also stops closure before remaining owners/lock.
The older missing-source descriptions below are historical design context,
superseded by that finite continuation where it explicitly implements them.

This package implements private local history and original-child operations for
[the adopted source direction](../../docs/design/paired-startup-owner-source.md).
It is unlinked. `RunSource` always refuses before effects. There is no installed
helper, writer/launcher test, runtime authority, Ready result or DATA admission.
The source build tag is `vectivium_startup_source`; native bodies additionally
require OpenBSD and `vectivium_pair_source`.

## Closed local operations

Only fixed names are used. Existing root:wheel directories `/`, `/var`, `/var/db`
are0755; `/var/db/vectivium`, `m2-pair`, `consumed`, and `/etc/vectivium` are0700.
Existing `writer.lock` and configuration/state regular files are0600, single-link,
root:wheel. No namespace bootstrap, chmod/chown, unlink, rename, replacement or
repair exists. Missing history refuses. Local FFS and stable actual held-file /
no-follow name identity are required; this is not proof of rollback-free storage.

The maintained cached `golang.org/x/sys/unix` v0.49.0 supplies actual OpenBSD
Openat/Fstatat/Flock/Fsync/Kqueue/Kevent. Public `os.Root` follows internal symlinks,
and Go's raw OpenBSD syscall-number API returns ENOSYS for openat; neither is
used as a false no-follow substitute. Every path component is opened separately
under its retained parent with O_NOFOLLOW/O_DIRECTORY/O_CLOEXEC. Initial stdio
presence is checked before allocation. New private handles must be above2 and
CLOEXEC. Unknown close is recorded, never retried or reconstructed from a number.

The private reader obtains bounded `pair.agpair` and `frontend-role` from the
actual fixed protected configuration directory. The new pure
`inspectorpair.ConfigurationTupleSource` uses the existing exact parser. Its
104 bytes are detached local configuration DATA, not authenticated comparison,
startup/history ownership, freshness or readiness. No caller104-byte record is
accepted by the fixed local consume path.

The retained nonblocking exclusive writer lock lasts through the original child
lifetime. Inventory has at most4096 canonical generation names and exact104-byte
valid records, each read through its held descriptor with stable before/after
metadata. Any malformed, unreadable, partial or excessive inventory refuses.
All32-lowercase-hex names, including all-zero, are valid generation DATA;
freshness comes only from the actual exclusive history operation.
The selected generation is created exclusively under the held consumed directory;
existing records always refuse. After a single complete write, same-FD exact
readback/metadata, file fsync, directory fsync, and single token close must all
succeed. Any failure burns the name and prohibits startup. No failure deletes or
recreates it. Operations check one private original four-second startup deadline, but a clock
check does not make a blocking filesystem syscall interruptible. Native resource /
blocking-call containment remains required.

## Child ownership, not serving permission

The private child operation constructs exactly `/usr/local/sbin/haproxy` with
`-db -f /etc/vectivium/frontend.cfg`. Stock -db clears daemon mode but does
not clear master-worker mode, so the still-missing closed renderer must reject
master-worker and other process-producing modes. There are no reload/foreign-PID args,
no shell, environment extension, ExtraFiles, goroutine-backed I/O or process-group
signals. It is not called by RunSource. Complete typed WAF configuration and
actual package/loader/fixed-path bindings must be integrated and independently
qualified before any call. Root-controlled metadata alone is not that validation.
No arbitrary raw configuration acceptance or caller proof object is introduced.

Go1.27's OpenBSD Process.Wait has no WNOWAIT barrier and warns about concurrent
Wait/Signal PID reuse. Therefore there is no concurrent Cmd.Wait. A private kqueue
NOTE_EXIT is registered from the *original successful Cmd.Process*; it does not
adopt an observed PID. While that handle remains unreaped and exclusively owned,
only that Process receives at most one TERM and one KILL. The first retirement
origin fixes TERM grace2s and total4s; error paths never renew either deadline.
On an exit event, signal rights are sealed before the sole Cmd.Wait. No new
signal or wait is attempted after the original retirement ceiling; expiry
irrevocably quarantines the actual retained owner. A matching actual ProcessState
with a known successful or nonzero/signal exit
proves the original child was reaped. A nonzero/signal exit remains a failed
outcome but, without other uncertainty, permits normal history-lock closure.
Missing/mismatched state or an unknown wait/cleanup error remains quarantined
with the lock retained. Every terminal outcome permanently loses signal/wait
rights; no subsequent signal, Wait retry, Release, process lookup or replacement.
Start errors retain
possible birth uncertainty instead of claiming no child. There is no claim that
helper death automatically retires an orphan or native calls cannot block.

The four-second local retirement ceiling does not extend Aeg's existing S/I
ceiling and is not proof of remote retirement. The exact parent deadline,
SIGCHLD/exclusive-wait/bootstrap/privilege-drop/chroot/descendant/resource/native
bindings remain qualification gates, not Boolean caller approvals.

## Required pure controls and still-held gates

Portable tests call only bounded byte/configuration/metadata/time/rights policy
functions. They never call protected filesystem constructors, writers, kqueue,
exec, signals, Wait, TLS/credential constructors or listeners. Cover generation
and record boundaries, ownership/type/link/mode errors,4096 ceiling, first-TERM
origin without renewal, exact shutdown cutoffs, and revoked/lost wait rights.
The pure configuration record API uses the frozen existing public descriptor and
independent literal104-byte fixture, plus malformed/role/profile negatives.

Native tests remain unrun: every openat/fstatat/lock/write/readback/fsync/close
failure; actual parent-directory trust and FFS behavior; exclusive/non-rollback
history; exec start uncertainty; kqueue delivery/races; child exit/TERM/KILL/wait;
FD leakage; exact foreground package/dependency/drop/chroot and real resources.
The commissioning-to-runtime retained-history/target custody, CONTROL/DATA
endpoint, public-client-port/address carrier gaps, strict raw framing, actual
DATA before-first-request/withdrawal barrier, Aeg private backend owner and
same-job exchange lifetime remain unresolved. No API in this package issues any
of these facts.

Selected M2-H1/1 already prohibits persistence and pipelining, with one internal
request then close. This corrects external stock-hook fit-r2 SF08: that receipt's
keep-alive requirement was overbroad for this selected profile. General Vectivium
h1/h2/keep-alive requirements stay separate and unwaived; the raw hook's initial
stream limitation still must be disclosed and qualified for the selected path.
