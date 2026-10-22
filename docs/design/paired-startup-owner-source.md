# Paired startup owner: finite source EDD/TDD

Current continuation: the root-invoked helper and request-path SOURCE directions
were subsequently approved. [Closed frontend source](paired-frontend-source.md)
records their implementation and still-held native gates. The design basis below
is retained; none of this enables a runtime entry.

Status: **proposed source design, not adopted privileged behavior or an executable
packet**. Basis: Vectivium751701f73fc97c8fe45dcc805ffac57a11f7b6a8 and
Aegvium52bab9d169155ad67dc2be55ad624e153e7a0123. The existing M2-H1/1 contract,
required-WAF refusal, official HAProxy engine, production limits and native gates
remain selected. The unmodified check/render CLI stays a preview. This design
introduces no executable writer, launcher, parser, credential or serving API.

## User workflow and finite boundary

The first paired workflow is an operator preparing one immutable hostname route
set, starting one frontend/inspector pair, and sending one supported h1 request
through mandatory inspection to its fixed authenticated application. It must
never admit application traffic solely because configuration bytes compare.
Full ACME, console, hot reload, multi-pair scheduling and automatic recovery are
outside this finite source slice, with their existing product obligations open.

Three different owners are required; none can manufacture another's authority:

1. The existing commissioning builder continuously owns both fresh, never-started
   target objects from creation through the one attempted handoff. It installs
   disjoint role material through actual owned targets. No export, duplicate,
   prior boot, path/FD-number/hash/receipt reconstruction or reconstructed owner
   is accepted. A partial/uncertain handoff retains the actual owners and never
   declares freshness or cleanup. Offline custody establishes no live HAProxy
   process or TLS exchange.
2. On the frontend OS, a narrowly scoped lifecycle helper durably consumes the
   startup generation and owns the actual foreground HAProxy child through its
   final wait. This is the concrete **new trusted actor proposed below**.
3. Aegvium S remains the original owner of its actual I child. Aeg owns its
   inspector policy, private backend configuration and DATA receiver. Vect does
   not read or choose the inspector's private backend client key/destination.

There is no new shared cleanup/history issuer. Cross-OS history, target custody,
actual child ownership and authenticated request admission remain distinct facts.
No serialized PreparedMatch/AGSTART, PID, file metadata or public audit record is
accepted as a transferable lifetime capability. A concrete commissioning-to-runtime
binding is still required in joint implementation: preserve the actual builder
handoff and each startup actor's own lifetime; do not invent a Go pointer that
spans guests or treat a network comparison as that transfer.

## Recommended actual actor and privilege boundary

Recommend one **operator-invoked root Go lifecycle helper**, using the existing
planned narrow-helper direction. It has no network listener, management RPC,
setuid bit, sudoers rule, new account or delegated unprivileged apply operation.
The ordinary Go console/compiler remains unprivileged and cannot write this
helper's inputs. Root deliberately invokes the fixed helper with no arbitrary
command/path/PID arguments, using root-prepared fixed local configuration.
The helper remains alive while its one HAProxy child exists; it is not a detached
startup script. It owns the history lock and original process/wait handle.

This is a real trust/lifecycle choice: a long-lived root process will parse local
configuration, perform the existing outbound prepared control exchange and own
child lifecycle. It cannot be described as read-only preview integration. No
privilege delegation is added, but this code becomes part of the trusted root
control plane. An unprivileged sidecar would require another protected channel
and principal; do not add it to avoid naming this trust boundary.

Proposed fixed installation: root:wheel0700
`/usr/local/libexec/vectivium-startup`; protected configuration beneath
`/etc/vectivium`, root:wheel0700; state beneath `/var/db/vectivium`, root:wheel0700.
These are proposed exact paths/modes, not installed files. Every parent directory
must be opened from a trusted fixed anchor with native no-follow/descriptor-relative
operations and verified identity/type/owner/mode. A name check followed by an
unrelated reopen is insufficient. Refuse writable ancestors, symlinks, hardlink
aliases for regular state, wrong filesystem semantics or inconsistent custody.
No ambient HOME/agent/proxy/root-CA environment or arbitrary environment extension.

Only this helper writes consumed-generation state. HAProxy/_haproxy, Aeg serving
principals and the unprivileged console cannot read/write the history or acquire
its writer role. Aeg private backend keys remain only in its protected inspector
role installation. Vect gets its own public TLS/frontend-client material and
explicit inspector identity/trust; no frontend access to origin client keys.

The exact OpenBSD system-call/Go binding and permission enforcement must be
reviewed before writer code. This document does not presume an unverified
standard-library path helper provides those native semantics.

## Protected history and durability order

For this first one-pair profile, propose one fixed state namespace:
`/var/db/vectivium/m2-pair`, with a root:wheel0600 regular `writer.lock` and a
root:wheel0700 `consumed` directory. Hold one nonblocking exclusive OS file lock
for the entire helper/child lifetime. No waiting queue or competing writer is
admitted. A lock cannot exclude a malicious root operator; root is the trusted
configuration actor, not an adversary the file mode claims to contain.

Each generation is exactly the existing32 lowercase hexadecimal characters from
both validated immutable snapshots. Create `consumed/<generation>` exclusively,
no-follow, mode0600, under the retained directory descriptor. Existing, empty,
partial or malformed entries all burn that token; never unlink/reuse/repair one
into permission. Write exactly the local104-byte AGCHECK tuple as *record data*,
Read back the exact104 bytes through the same owned read/write token descriptor,
checking identity and exact size; readback is not durability proof. Fsync the
file, then fsync the consumed directory. Close the token descriptor exactly once
before any child start or serving admission; the history directory and writer
lock remain owned for the helper lifetime. Any write/readback/identity/fsync or
close uncertainty burns the token, blocks startup and retains the uncertain
ownership record. Never retry Close or operate on a recovered numeric FD. File identity and root provenance remain required: matching
104 bytes alone do not establish an actual consume operation. Retain a failed
or uncertain reservation and stay unready. New namespace creation similarly
requires synced trusted parents before use; no silent state bootstrap on an
existing installation whose history is absent.

Proposed lifetime storage ceiling:4096 consumed entries,104 data bytes each, no
automatic pruning/compaction/disposal. The ceiling bounds record data to425984
bytes; filesystem metadata/allocation is separate and must be measured in the
native packet. A full/corrupt/unreadable history stops startup. New storage or
retention policy is a separate change, not a reason to delete old generations.
This is a planning ceiling for the proposed helper, not an increase to current
data-plane/source/runtime budgets or a qualified disk-allocation bound.

History must remain outside any image/volume rollback operation and unavailable
to serving principals. An older restored history cannot prove nonreuse. Missing
history, unknown writers, rollback/lost custody or resource uncertainty blocks
startup until actual retained history/custody is re-established; no new namespace,
random token, file recreation or operator Boolean repairs that proof. The exact
retained storage placement/custodian across fresh-image handoff is an open
integration binding, not evidence the current images possess it.

Every startup/change/rollback attempt uses a fresh generation, even if start
fails. No automatic token regeneration/retry or hot swap is introduced. A fresh
random string alone cannot replace protected consumed history. No global
cross-host anti-rollback or cross-daemon atomic transaction is claimed.

## Actual HAProxy ownership and readiness

The helper validates the complete immutable local frontend snapshot, role
material and package/config prerequisites before reserving a generation. Native
`haproxy -c` is a validation operation, never readiness. Consume durably before
starting the actual frontend. Every actual process start has one original
process handle, one wait owner and one retirement lifetime; no PID-file adoption,
ps reconstruction, process-group kill, external rc status or restart-on-error.
All non-stdio private/helper/history descriptors are close-on-exec and never
passed to HAProxy. Partial start/failed wait retains uncertainty and blocks any
replacement whose safety depends on that owner having ended.

Use the unmodified official binary `/usr/local/sbin/haproxy` with a fixed typed
configuration, with foreground behavior and no `daemon`, master-worker, program,
external-check, arbitrary Lua/raw config, shell, Runtime API or reload surface.
No `-D`, `-W`, `-sf` supplied PIDs, descriptor export or background reparenting.
The actual foreground argument/config choice and original-child behavior need
exact-package review/qualification; `-db` documentation says not to use it in an
init script, so it is not silently selected for a production rc service.
Package-native privilege drop/chroot remain explicit qualification requirements.

The existing official rc script uses `-f /etc/haproxy/haproxy.cfg`; its reload
adds `-sf $(cat /var/run/haproxy.pid)`. The packaged sample has `daemon`, pidfile,
chroot and user/group `_haproxy`. Reusing that rc/PID path would not supply the
required original-child lifetime. The recommended first paired profile is
operator-invoked foreground ownership, no automatic boot/reload and no modified
rc script. Parallel rc-managed HAProxy must not coexist with it; no service
setting is changed by this source proposal. Required unchanged-package/rc
baseline qualification remains mandatory rather than retroactively waived.

AGCHECK104 may be performed against Aeg's actual control receiver, but proves
only a past prepared comparison. Successful local child creation plus that data
still cannot publish Ready. All actual DATA/framing, backend isolation, role,
engine/policy, both-target custody and native resource/readiness requirements must
hold. A data request still authenticates and checks its current immutable binding.
**Actual serving admission/withdrawal is UNIMPLEMENTED.** The private helper
state can prohibit its own new control/start operations, but cannot gate
HAProxy's autonomous DATA processing. AGCHECK, a Ready Boolean or a signal intent
cannot establish a before-first-DATA or retirement barrier. With no Runtime API
or reload surface, joint source must supply the concrete actual data-admission
and retirement mechanism before this actor can support a usable paired profile.
Signal/wait of the originally owned child is a process-lifetime operation, not
an atomic remote Aeg request barrier or proof of no backend effect. Helper death
also cannot be assumed to retire an orphaned child; actual enclosing ownership/
containment and uncertain parent/child failure need qualification. No new
watchdog/supervisor or cross-guest issuer is selected here.

When that mechanism exists, retire local admissions and drain/join the actual
owned requests and child under the enclosing qualified deadline. Preserve Aeg's
existing **four-second S/I shutdown bound**; this proposal cannot extend it or
call a timeout successful retirement.
Pair control keeps its existing original2s/1s-stage bounds; no stage renews a
parent deadline. Aeg four-second shutdown and pair-control bounds remain
distinct existing ceilings, all within earlier applicable parents. Helper startup/shutdown/resource bounds require native binding
and measurements; no indefinite blocking or broad cleanup is declared safe.

## Compatible Aeg DATA and backend interfaces

`pairReceiver.serve` is AGCHECK CONTROL only. It authenticates no application
request, and parsed `engineInput` is not frontend/original-wire authority. There
must be an actual DATA TLS receiver owning the same socket/handshake from which
it reads each application's request, validates actual verified role/identity and
checks generation/route/SNI/Host/policy. No supplied Peer, authenticated Boolean,
parsed-header count or previous control result can replace that connection.
Strict original framing must be admitted at the real frontend pre-erasure
boundary; no new detached wire-proof receipt or callback is defined here.

AGPAIR carries no backend destination, backend TLS identity/trust or inspector
backend-client secret. Aeg's own immutable private backend loader must bind each
common route ID to one numeric application endpoint, explicit DNS identity,
server trust and its distinct inspector client credential. Load it through the
actual protected inspector role owner before engine/DATA admission. Reject
missing/extra/mismatched routes, ambient roots/proxy/DNS fallback, frontend
credential reuse, redirects/retries and config replacement. Vect cannot fill
this gap by adding origin secrets to AGPAIR. Exact private representation and
loader paths belong to Aeg's source design and need joint interface review;
this document grants no file/key or network effects.

The receiver reserves the existing process-wide request/socket budget, owns the
complete admitted request/body and constructs one charged engine job. Under that
SAME job, inspect then attempt at most one fixed authenticated backend exchange
before terminal logging/transaction Close/lease release. Recheck cancellation,
retirement, generation/trust/readiness at the single backend-attempt barrier.
Before-barrier retirement prevents an attempt; after-barrier retirement retains
possible application effect and forbids retry. Do not release/reacquire a lease,
hand out allow, or accept the current inert released EngineOutcome as a permit.
Complete response/connection/transaction cleanup and terminal join exactly once;
uncertain cleanup remains charged and cannot be reported as release/retirement.
The DATA receiver/framing loader and concrete backend exchange are missing
production source, not completed by this control client or design document.

## Independently specified behavioral TDD

These are required future source/native cases, not a new simulator or test run.

| ID | Required behavior and proof |
| --- | --- |
| SO01 | Non-root/unprivileged console, caller path/command/PID, writable ancestor, symlink/hardlink/wrong owner or mode refuses before state writes/start. Native permissions and descriptor identity require actual OS tests. |
| SO02 | A second writer cannot acquire the retained lock. Wrong/unknown writer/custody/history never reconstructs authority from a receipt or matching tuple. |
| SO03 | Every durability transition has failure controls: exclusive create, partial tuple write, exact same-FD readback/identity, file fsync, directory fsync, one token-FD close (error/unknown/retry refusal), parent creation sync and full history. Every uncertain token stays burned and no child starts. |
| SO04 | Same generation/startup/restart/rollback replay refuses; fresh attempt after failure uses a different token; absence/rollback of retained history stays blocked without resetting state. |
| SO05 | Configuration is complete/immutable and process executable/argument/material bindings are actual. Reject daemon/master-worker/reload/external-program modes and an already running incompatible rc-owned service; no PID adoption. |
| SO06 | The same original helper owns child start/signal/wait/retirement. Returned/nonreturned/error start and wait remain distinguished; no group kill or reconstructed replacement. Actual descendants/FD/chroot/privilege/resource proof is native. |
| SO07 | Both original fresh-target owners survive partial handoff and uncertainty; neither target was booted/exported/duplicated. Offline source success never claims a live process/TLS result. |
| SO08 | Exact control match with missing history/process/DATA/backend/containment readiness cannot admit serving. Require an actual before-first-DATA and retirement barrier, not a helper flag/signal intent; root actor choice alone does not close this unimplemented gate. Wrong generation, capability, descriptor or real TLS role refuses; no M2-H1/2 negotiation. |
| SO09 | Actual same-connection DATA authentication precedes charged job admission. Mutated/supplied engineInput, replayed control response or normalized counts cannot manufacture authenticated/wire authority. |
| SO10 | Aeg private backend config is immutable, route-complete and role-separated. Missing/wrong endpoint, identity, root or client credential prevents any application attempt; no backend fields added to AGPAIR. |
| SO11 | One job/lease/socket/body/transaction survives inspection through one backend-attempt barrier and terminal join. Cancellation/retirement immediately before prevents effect; immediately after records possible effect/no retry. No allow receipt or released-outcome transfer. |
| SO12 | Fragmented/overflow/late original headers, duplicate/conflicting CL, CL+TE/TE and second-request vectors require the strict raw-boundary proof, plus independent O/I/B witnesses and zero unintended backend effects. Stock hook fit is assessed separately before any parser/config adoption. |

## Evidence and concrete decision

Retained amd64 package3.2.25 SHA256
3b2aa53dd9bcd1857ecdaf8b7418dd8e6de8bd90fdcac47558dc48a472314650:
`/etc/rc.d/haproxy`281bytes SHA256
a81dc747128e0084dae08295dbd0670ee7054087c56a1445c3ec5077a862677c;
`share/examples/haproxy/haproxy.cfg`599bytes SHA256
6a4280ccc18d516c5c3f9e6649f724307ef915afcd68c02b1de2e6bdd372933c;
`+CONTENTS` declares `_haproxy` user/group604. These are in-memory archive reads,
not installation or loaded/native behavior. Historical ARM64 observations used
3.2.15, not current3.2.25 qualification. Runtime/package signature, dependencies,
foreground/rc behavior and security qualification remain separate gates.

Recommend the source-design direction: **a local root-invoked lifecycle helper
with protected retained history and an original foreground HAProxy child, no
setuid/RPC/autostart/hot reload**. This changes the concrete trusted control-plane
and paired lifecycle design; it needs explicit design adoption before writer/
launcher implementation. It approves no invocation, installation, service change,
state creation, credential/TLS/native run or source/native acceptance waiver.
If that actor is declined, ordinary rc/PID status cannot be relabeled continuous
ownership; a different actual owner needs its own concrete design.

Before implementation the remaining factual bindings are exact OpenBSD descriptor
and lock/fsync semantics, retained history placement outside target rollback,
commissioning-to-runtime custody, exact foreground package behavior, real DATA admission/retirement mechanism and
Aeg's private DATA/backend source interface. Pure portable controls can test local
policies but cannot replace any of those native/custody facts. Keep the first
usable workflow held until actual prerequisites are met; do not grow an equality
model or generic test coordinator to stand in for them.
