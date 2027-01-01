# Standalone OpenBSD service: approved source EDD/TDD

The owner approved package/service integration, automatic startup after setup and
a root-only local stop/status socket. This extends the foreground MVP, without
authorizing installation, sockets, credentials, root execution or native tests.
The public operational entry remains refused until qualification.

## Fixed installation and lifetime

The package owns `/usr/local/sbin/vectivium` (0555),
`/usr/local/libexec/vectivium-supervisor` (0500) and `/etc/rc.d/vectivium` (0555),
all root:wheel. Protected configuration and state remain under the existing
standalone namespaces. Missing roots may be created exclusively at0700; existing
roots must already have their required identities/modes. Never repair permission,
import arbitrary HAProxy configuration, overwrite input or erase state on removal.
Package installation alone must not select a configuration or enable service.
Commissioning validates and selects the initial generation before enabling only
Vectivium's own rc.conf.local entry. No supplied root hooks are accepted.

The dedicated foreground helper is the one original-child owner. It holds the
exclusive writer lock throughout preparation, service and terminal persistence.
No crash-restart loop, recovered-PID signal, default rc.subr pgrep/pkill or reload
is permitted. Apply and recovery remain explicitly stopped-service operations.
Boot with a pending staged change beside current refuses rather than applying it.
Starting status means child ownership, never traffic readiness.

Automatic `boot` admits a completed initial commissioning or a clean stopped
current generation. An initial selection that was only staged has not completed
commissioning and refuses. Failed, interrupted or uncertain history also refuses.
The separate deferred first-boot path admits a fresh idle state only when the
recorded preparation and input binding match. Automatic boot uses the inventory
it admitted for startup. Explicit stage, start, apply and recovery keep their
separate admission rules. A refusal preserves history for diagnosis and does not
authorize retry after an uncertain effect, history removal or fallback to another
generation.

## Root control

Use only `/var/run/vectivium/standalone/control.sock`: protected0700 parents,
root:wheel0600 socket, Unix stream, backlog1, one accepted connection at a time.
Both endpoints authenticate the peer's effective UID/GID as0 using base libc
getpeereid. The pinned x/sys lacks an OpenBSD wrapper: a small attributed libc
trampoline uses the same Go-runtime ABI as pinned x/sys; no cgo/tool/runtime
dependency is added. accept4 atomically creates CLOEXEC/nonblocking descriptors,
avoiding inheritance races with the original child. Native ABI remains a gate.

Requests are exactly `VWCTL1 STATUS\n` or `VWCTL1 STOP\n` followed by write EOF,
at most32 bytes. Replies are bounded static lifecycle words, never PIDs, paths,
secrets, raw diagnostics or request data. One absolute1s client framing deadline
bounds read/write. Malformed, overlong, non-root and non-EOF requests get no
authority. STOP cancels the original context once; repeated STOP never resets the
existing child retirement clock (2s TERM grace/4s total).

A STOP reply acknowledges retirement pending. It does not prove its own socket
has closed. Completion uses one8s client window including connect, at most1s
framing and helper-exit/lock wait; every stage is clamped to the original caller
deadline/cancellation. This adds no time to the child4s retirement budget.
One already-admitted fixed reply may drain across server-finish cancellation,
within its original request and child-retirement deadlines. No new request is
admitted after finish. This prevents immediate terminal completion from canceling
its own pending STOP acknowledgement; a lost/late reply still reports failure.
Completion requires protected durable terminal history, endpoint
absence and exclusive writer acquisition within the original stop-client window;
absence, a free lock, or elapsed time alone is insufficient. No reconstructed
process identity or additional observer/helper is introduced.

After known child Wait and durable terminal outcome, stop admission and join all
clients; close the listener exactly once. Only known closure permits exact owned
socket-inode recheck, unlinkat and directory fsync. Unknown closure retains the
endpoint and blocks restart. Final readonly namespace anchors and writer lock
remain held until this dedicated helper process exits; kernel release and actual
rc completion need native proof. Do not promise unlink after any possible final
anchor Close failure: no such userspace close occurs after endpoint publication
is retired. A stale endpoint or interrupted history refuses; no automatic cleanup.

## Focused acceptance

Pure tests exercise the same bounded parser/control state used by native source:
split reads, exact EOF, extra data, invalid verbs, non-root credentials, bounded
replies, status transitions, concurrent/repeated STOP and one cancellation.
Existing intercepted lifecycle tests continue to check durable terminal ordering,
no automatic fallback, full inventory and one original deadline. Native source
cross-build/vet covers both selected architectures; it proves no actual socket,
peer credentials, disk, child, rc behavior or service readiness.

The [commissioning/package/audit continuation](standalone-commission-source.md)
adds actual source for setup, package staging, bounded events and separate HEALTH.
Exact OpenBSD8.0 HAProxy package/dependency/account compatibility, native
installation/setup and controlled stop-client completion remain qualification
work. Keep release direction8.0 separate from
historical7.9 evidence; do not invent artifact pins.
