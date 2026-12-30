# Adopted standalone maintenance source

Stories #23–#25, existing PR27 batch. On2026-10-23 the owner adopted optional
explicit ACME HTTP-01 or verified external certificate delivery, authenticated
operator-pinned stopped updates, and one recovery attempt per persisted incident.
This permits source implementation, not actual keys, issuer enrollment, listeners,
package/service/security changes or native execution. Product standalone/optional
Aeg boundaries and unconditional public operational refusal are unchanged.

## Recovery and maintenance admission

Each generation starts with one automatic replacement attempt. A durable
claim spends it before validation or birth. A failed replacement cannot
claim again. Only an [explicit stopped rearm](#explicit-recovery-rearming)
restores that allowance for the same generation.

Certificate renewal checks cancellation again after reserving generation
storage. If cancellation is observed, preparation refuses before saving the
replacement. After durable save and readback, it checks the held candidate
against the current protected certificate policy and trust before retiring the
running child. A known refusal alone leaves that child running while its
admitted material remains valid. Existing STOP, retirement and uncertainty
rules still apply.

Both stopped updates and updates that hand off to a new owner require four
free journal records for the next service start before release work begins.
The handoff path still drains the old control endpoint when update admission
refuses. A scheduled update from a running service requires five free records
before retirement, including the original child's terminal record.

These source controls do not establish native behavior or close the remaining
certificate, update and recovery acceptance gates.

## Explicit recovery rearming

The [owner decision](../AUTHORITY.md#explicit-recovery-rearming-while-stopped)
allows a root operator to start a new incident for the current generation.
See the [operator interface](../../packaging/openbsd/README.md#recovery-allowance).
A clean stop and a known failed terminal outcome both qualify for inspection.
The helper must acquire the exclusive writer lock, verify the protected
inventory and settled maintenance history, and observe an absent control
endpoint. Refuse a staged change, unresolved process or incomplete operation.

For rearming, require a spent allowance. Read the exact immutable snapshot,
rebuild its configuration and check certificate material and policy. Refuse
pending scheduled updates. Check the lock and directory identities again
before appending. No validator or service starts. The next separate start
still requires ordinary validation. A failed terminal outcome remains
failed for automatic boot. Time, reboot, helper replacement and switching
back to a previously spent generation cannot rearm it.

### Journal and compatibility

Replay the retained `VWR1` files in the protected `incidents` directory
as an initial set of spent allowances. Preserve each file unchanged. Replay
the contiguous lifecycle journal in order. New `VWCLAIM1` and `VWREARM1`
events occupy one 209-byte slot each. They advance the sequence while
preserving the preceding terminal phase, current generation and previous
generation. The unused staged field stores the hexadecimal SHA256 digest
of the first 145 bytes. Reject malformed records, gaps, a repeated claim,
a second unused rearm or a claim against the failure just rearmed.

Older readers refuse these new events. Do not downgrade or remove records
to regain compatibility. The digest checks corruption. Trust still depends
on protected storage and intact history. Rolling back an entire store to an
older consistent copy cannot be detected from that copy alone.

| Operation | Minimum free journal slots |
| --- | --- |
| Recovery after a recorded failure | 5 for the claim and four replacement records |
| Explicit rearm | 10 for the rearm, four later start records, one claim and four replacement records |

The 4,096-record journal stays within 856,064 bytes. At most 16 legacy
markers add 1,120 bytes to the existing 48 MiB generation allowance and
journal budget. Directory, allocation and descriptor peaks still need
native qualification. Capacity checks do not reserve space against future
unrelated operations.

### Recovery after failure

Require a known consuming wait, revoked signals, closed original queue,
continuous writer ownership and no cancellation or uncertainty. Status
stays `failed` while the owner writes the claim. Create the next record
exclusively, verify its bytes, sync the file and directory and close it.
On uncertainty, retain the evidence and refuse further effects. A complete
claim remains spent even if the helper exits before replacement. An
interrupted rearm requires inspection before any further action.

Only after durable admission may status change to `starting`. Revalidate
the same generation under the four-second startup limit measured from
before the claim. Preserve STOP and the original retirement limits.
Only actual replacement birth restores `owned-running`. No previous
policy, certificate or generation is substituted.

## Proportional TDD and remaining work

Focused memory interception drives the real coordinator: durable failure→claim→
same-generation revalidation→replacement; replacement failure stays exhausted;
helper restart/explicit start never clears the persisted allowance; explicit stop,
unknown wait, failed terminal journal and failed claim cannot cause replacement.
Run affected tagged standalone tests/vet and compile OpenBSD source for supported
architectures without executing it. No credential generation or listening tests.

At this earlier checkpoint, certificate issuer/account/domain/key/challenge
configuration, automated external delivery and validation/renewal/expiry
behavior remained #23 source work. Later source continuations are described below.
Signed complete release selection, monotonic floor/freshness, package transaction
and preservation remain #24 source work. Their adopted direction is not completion.
Recovery native failure/power-loss/storage/restore/traffic acceptance remains #25.
All actual install/start/use/restart/non-suite qualification remains open.

## Certificate and stopped-update continuation (#23/#24)

Private `rotate-certificate` and `update-stopped` source operations acquire the
actual existing writer/material owner. They require a clean terminal current
generation, no staged change, settled package history and actual control-endpoint
absence. Running services, stale endpoints, unknown history or cancellation refuse
before mutation. Signals cancel the same operation context. Public entries still
refuse unconditionally. These are not finished automatic renewal/update features.

Fresh install source creates empty root:wheel0700 maintenance directories under
`/etc/vectivium/standalone/maintenance` and `/var/db/vectivium/maintenance`, with
`incoming` and `history` children. It creates no policy, credential or default issuer
and repairs no existing layout. Policy absence preserves manually commissioned
standalone use; a present invalid policy never falls back. Admitted files remain
root:wheel0600 single-link regular files under the existing local-filesystem policy.

Certificate policy version1 binds explicit mode, exact current route names,
frontend-root SHA256, optional explicit HTTPS issuer directory and known revoked
leaf SHA256 values. External delivery reads fixed `incoming/certificates/public.pem` and
`frontend-roots.pem`; verifies matching key, server identity, ordered presented
chain, validity, explicit CA roots and configured revocations; then builds only
new public material. Route/backend bytes and backend trust stay unchanged. The
existing journal stages an immutable candidate without selecting/starting it.
Ordinary startup/recovery also enforce a present certificate policy. No online
revocation observation is claimed. External wildcards require the exact wildcard
SAN; HTTP-01 does not promise wildcard issuance.

The earlier optional ACME configuration renderer used an explicit issuer and
fixed account/key/output paths. The producer continuation below replaces its
shared output/challenge paths with fresh retained private attempt paths.
Rendering executes no client. Challenge-only httpd/account ownership, enrollment,
delivery completion and real expiry/renewal remained qualification work. The
earlier stopped-only checkpoint refused private `renew`; later continuations below
add external-delivery admission, ACME acquisition and scheduled renewal source.
A durable candidate must precede STOP; a Go buffer or file arrival cannot substitute. Clean acquisition
rejection leaves the running service alone, while unknown durable writes retain
ownership uncertainty and require bounded retirement.

Update policy version1 pins exact manifest bytes, explicit signify public-key
bytes and minimum sequence. The manifest selects architecture, state-schema1,
expiry, up to16 exact local package names/hashes and five fixed critical assets.
Native source verifies the detached manifest using base signify over actual held
descriptors, then hashes every held package before intent. Frozen policy/floor/key
binding and expiry are rechecked before intent, after hashing and immediately
before pkg_add birth. Initial validation is not a renewable freshness lease.
Normal package signatures retain separately admitted OS/product trust; no unsigned
option, remote package path or Git-signature-as-package-authority is introduced.

An exclusive sequence directory retains immutable manifest-digest intent before
one fixed local `pkg_add -I -r`. Unknown/failed package, storage, readback or close
outcomes quarantine the actor and leave the barrier. Listed-package @name readback
and critical-asset hashes precede immutable completion. Ordinary start/stage/
recovery reject incomplete history after restart. Completion is this readback,
not traffic health, complete dependency/writer proof or power-loss atomicity.
At most16 records retain130 file-data bytes each plus allocation overhead; none
are reclaimed. Opaque snapshot rollback is not detectable by these counters.

One development-source120s maintenance bound includes admission, hashing, tools
and readback, clamped by cancellation. Existing4s startup/retirement and8s STOP
bounds are unchanged. This is an unqualified bound, not measured package capacity.
Archive size/expansion/inodes, complete dependency/loader closure, script descendants,
allocation/FD peaks, timings and actual preservation remain operational gates.
No tiny payload cap or complete capacity proof is invented. An updated supervisor
must become the actual owner before its fixes apply: automatic update-to-old-helper
restart is absent; qualified new-helper handoff remains required.

Focused tests intercept the real transaction: explicit issuer/paths, ambiguous
policy, changed pin/key, stale/floor/expiry, architecture/assets, durable intent,
each package/readback failure, uncertainty and staging without service birth.
Inert PEM envelopes are negative controls, never positive credential/signature
proof. Scoped tests/vet and cross-builds qualify source only. Native tools, positive
credential validation, CA contact, root files/sockets, signals, writer retirement,
install/reboot/restore and live traffic remain unrun. The base
[ACME manual](https://man.openbsd.org/acme-client.conf.5) defines the challenge
directive; exact8.0 tool/material qualification remains open.

## Durable external renewal through the existing owner (#23)

The initial renewal source slice added one root-only `VWCTL1 RENEW` request on the existing
local control protocol. It is an acknowledgement of pending work, not success,
a transferable permission, or a second writer. Only an owned-running original
service may admit it. The initial once-per-helper restriction is superseded by
the bounded scheduled continuation below. The main service owner
reads the fixed external-delivery files, validates actual certificate policy,
crypto/identity/time, and durably saves/readbacks a complete immutable candidate.
No validator or second child runs alongside the current HAProxy. Invalid input
leaves that running child alone; failed/unknown durable writes quarantine instead
of inventing a clean save. ACME mode still refuses here: no account/client/httpd
producer is implemented by external file admission.

Only a successfully saved, readback-equal candidate permits this owner to begin
retiring its actual child. The existing four-second retirement clock, direct-PID
signals, sealed consuming wait, queue close and original cancellation lifetime
remain. The durable old-generation terminal journal precedes post-stop validation,
staging and Apply of the exact held candidate. A new four-second startup admission
begins after known retirement; it never extends the spent retirement clock.
Accepted control STOP prevents a later birth. Asynchronous cancellation is
checked at admission and retires any already-admitted attempted child. The control
owner distinguishes an explicit STOP from its own renewal retirement; no cleared
STOP, old-certificate fallback, retry or replacement after uncertainty is allowed.
Policy/root material is re-read and the candidate is revalidated before staging.

The existing16-generation/48MiB/journal bounds apply, no reclamation is introduced.
One pending request and one candidate pointer are added; file-data retention uses
the existing generation store. The preparation window is bounded at120s from
request admission and is not renewed by phases. A rejected acquisition is exposed
as a fixed renewal status while ordinary STATUS/HEALTH compatibility remains.
Public operations still refuse. Native timing, storage, positive certificates,
actual signals/socket/process ownership and traffic continuity remain unqualified.

TDD: drive the actual private renewal coordinator with intercepted storage and
service boundaries: clean invalid/full-store preparation must never stop; unknown
write/readback quarantines and retains original-child retirement uncertainty; durable save/readback
must precede retirement; each terminal/staging/apply failure must stop progress;
explicit STOP before/during handoff must never be reset; only known intentional
retirement can proceed, with no recovery claim. Ordinary control requests keep
framing/peer/deadline rules. No new credential, listener or child is run in tests.

The complete seven-record journal path and protected generation availability/reuse
are checked before SAVE or retirement. A full16-generation store cleanly refuses
a new generation while the old service continues; an exact retained candidate can
be read back and reused. A child exit observed after preparation remains an
unexpected original-child outcome rather than a successful renewal. Its event is
cached until the sole normal consuming wait, avoiding loss of a one-shot event.

`RENEW` returns only `renewal-pending`. `RENEWAL` reports fixed local states
idle/queued/preparing/prepared/applying/applied/refused/failed; applied means actual
replacement birth, never traffic/credential/native qualification. That first
source slice permitted one attempt per helper; the continuation below adds bounded
scheduling, with ACME failure availability and native acceptance still unfinished. Ordinary STATUS/HEALTH meanings remain unchanged. ACME child/
challenge-server ownership and same-kernel-owner updated-helper execution remain
next source work; they are not blocked by the Boot authentication-fixture gate.

Control STOP acceptance is serialized with the actual final native `Start`
attempt using the existing control mutex. Preparation occurs outside that lock.
If STOP wins, no birth is attempted and the unused owned queue is closed once;
if Start wins, STOP is accepted after that attempt returns. No borrowed PID or
permission object is introduced. Asynchronous context/signal cancellation can
race an already admitted Start; that remains an owned attempted birth followed
by bounded retirement, never an assertion that no process could have existed.

The final birth boundary also rechecks the immutable command deadline after any
control-lock wait, including the4s validator cap inside120s maintenance. Package
birth rechecks authenticated in-memory expiry there; no deadline/freshness lease
is renewed by admission or scheduling.

## Owner scheduling and stock HTTP-01 producer continuation (#23)

The source now separates protected incoming `certificates/public.pem` from the
closed `updates` inventory. Fresh installation creates both0700 children; old
mixed layouts refuse without repair/deletion. Certificate and package admission
cannot conflict by requiring each other's payload in one directory.

Policy and frontend roots are frozen by actual helper startup admission and
re-read at every material admission. Added/removed/changed policy, roots or known
revocations refuse in the existing helper; they are never silently hot reloaded
or ignored during replacement. Fresh explicit service admission is required to
use changed trust. A same-helper replacement must keep the same route identities.
The original HAProxy loop checks the validity window of every presented frontend
certificate and every admitted frontend and backend trust certificate. It checks
this window even when automatic renewal is disabled. On observing an invalid
window, including expiry or a backward clock change before its start, it begins
bounded retirement. The check is made in the owner loop and does not guarantee
instantaneous withdrawal at the boundary.

The frontend leaf alone sets the automatic renewal threshold, using the base
client's final third for lifetimes over 10 days or final half otherwise. One
next-check timestamp limits scheduled checks to hourly while due, with an earlier
validity-window check. The renewal preparation deadline is capped by the current
window. Trust certificates are not automatically replaced. Explicit and
scheduled requests share control admission, the unchanged120s preparation end,
one pending operation and at most16 requests per helper. Durable generation,
journal and ACME-attempt inventories provide additional persistent bounds. An
accepted STOP cannot be cleared by scheduling. Repeated successful renewal uses
the same outer control, audit, original context and writer owner; no cron/second
root writer is added.

The optional HTTP-01 source uses base httpd/acme-client. It obtains the actual
numeric address from the validated frontend model and binds only fixed port80;
a TLS frontend already using80 refuses this mode. The generated httpd config has
one worker, a private per-attempt chroot, only the challenge path,404 elsewhere,
no backend and no access/syslog request logging. No shared/default CA, challenge
directory or external account binding is invented. The explicit issuer and exact
names determine client configuration; fresh numbered output avoids stock `.1`
replacement/backups. The fixed account/domain keys persist separately.

Before tool birth, the same root writer exclusively creates and durably records
a numbered slot under `/var/db/vectivium/maintenance/certificate-attempts`.
At most16 slots are retained. An immutable issuer identity digest prevents silent reuse of
an account under a different issuer. Fresh root-admitted domain/root/revocation
policy remains separate; changing revocations does not accidentally strand that
issuer account. Missing completion,
partial output, extra inventory and exhausted slots refuse after helper restart;
no automatic reset, deletion or alternate attempt bypasses a retained barrier.
Completion records a producer observation, not credential or serving acceptance.
Actual key/account creation happens only inside the still-unavailable native
operation, never in the portable tests.

The actual HAProxy object remains `s.process`. Separate actual foreground httpd
and acme-client command/queue objects are held alongside it. STOP/cancellation
begins retirement of every original owned object under the earliest accepted
clock. No process name, supplied/reconstructed PID, descendant signal or callback
is used. Each parent has one consuming Wait and revokes signals before it;
forced, failed or unknown auxiliary outcomes retain uncertainty. Material is
read only after normal producer completion and graceful server retirement, then
passes existing actual key/chain/name/time/root validation and immutable candidate
save/readback before HAProxy may stop for selection. Merely exiting0/2 is never
certificate admission; unchanged/no-output refuses. Initial commissioning may
obtain missing public material only with an explicit ACME policy and actual model,
using one120s acquisition origin before a distinct4s ordinary startup admission.
Existing supplied-material setup retains its original4s window.

The fixed `prepare-appliance` source entry first uses the existing actual fresh
Install initialization and the same writer owner, then calls the stopped
commissioning coordinator: stage supplied material, fixed rc enable/readback, then
return after
owned child completion. It never calls serve, opens the control/application
listener or starts HAProxy to serve traffic. Bootweave now selects this entry;
using interactive `commission` there would have started serving and prevented
installer return. The first installed rc start selects the commissioned staged
snapshot through ordinary `serve`. Missing public material currently refuses
stopped preparation; deferred first-boot ACME setup still needs integration.
The public availability gate refuses this new verb too.

Resource accounting reserves5MiB **inside** the existing48MiB generation file-data
allowance for the whole maintenance feature; new generations therefore share at
most43MiB, still at most16 snapshots of at most3MiB each. Completed ACME admission
allows16 slots with two configs<=32KiB each, chain<=64KiB, small intent/completion,
empty challenge directories and fixed keys/policy/roots. Updates retain exact
manifest<=64KiB, signature<=16KiB, release key<=8KiB and three65-byte records per
attempt: at most1,444,912 bytes for16 records. These closures fit the shared5MiB
reserve without raising the48MiB ceiling. Existing larger retained stores can be
read; new writes refuse if they cannot leave the reserve. No reclamation occurs.
This is admission accounting, not a proved cap on stock tools' transient writes
or filesystem allocation. Exact8.0 child/descriptor/loader coverage, actual
transient file/inode/allocation and FD/process peaks, socket release, limits and
timing remain mandatory native qualification. Source compilation does not supply
that evidence.

One functional limitation remains explicit: this first native producer cannot
classify a nonzero acme-client exit as a completely retired transient CA failure;
stock early-fork failure can share exit1 with ordinary network failure. It therefore
retains uncertainty and stops conservatively. The required availability behavior
(keep a valid service after a *proved clean* transient issuer failure) is still
open #23 work. We do not weaken that acceptance or call this finished unattended
certificate support. Exact stock closure/retirement evidence or a separately
reviewed bounded observer is needed; no new observer authority is inferred here.

TDD drives the actual producer coordinator with intercepted leaves: durable claim
before any producer; fail each tool/material/completion boundary; cancellation;
no inert bytes becoming positive credential evidence. Address/port conflict and
private config paths are checked without listening. Scheduling checks actual
lifetime thresholds, expiry, finite repeated requests and irreversible STOP.
Affected tests/vet and OpenBSD cross-builds qualify source only.

## Updated-helper handoff: remaining #24 implementation

Installed readback does not establish that a running old Go image gained fixes.
The automatic path must invoke the authenticated new helper as actual service
owner, after known package/writer retirement and fresh protected admission. The
earlier inherited-lock/pipe-capability paragraph was an unadopted design option;
no such ABI is implemented or required by the adopted product contract.

A fixed root service handoff is the smaller path. Exact authenticated release inputs are now
retained before package effects: manifest, detached signature, public key and
frozen policy digest join intent/completion in the closed protected sequence
directory. Subsequent incoming deliveries cannot erase that evidence. This does
not substitute for new-helper signature verification or prove the current image.
The remaining handoff work is to bridge an accepted STOP durably across updater exit/new-helper admission without clearing it or
starting from the old image. A completed package record alone is insufficient.
Until that source integration and qualification pass, `update-stopped` remains
stopped-only: no automatic restart, fallback, new-image claim or finished-update
claim. This is an engineering gap in approved work, not a request to relax STOP or
invent another user trust decision.


## Completed finite maintenance source continuation (#23–#25)

This continuation supersedes the earlier checkpoint gaps above for clean ACME
refusal, deferred appliance acquisition and the updated-owner path. It does not
supply native/product acceptance or activate any entry. Bootweave remains a
third-party generic installer; all code and setup here is product owned.

Clean ACME exit1/2 is now a negative result only after the actual client parent's
consuming Wait, signal sealing and queue close; an inherited stdout-writer pipe
must also reach EOF, and the original httpd must retire normally. The parent
closes its own writer once after Start; the fixed nonverbose client inherits FD1.
There is no Go copier, raw output retention, process census or descendant signal.
Unexpected stdout, unfinished writers, killed/unknown parents, challenge residue,
extra/unbounded files or failed outcome storage quarantine rather than preserve
an assumed clean result. A known refusal stores an immutable `refused` marker in
the same retained attempt slot, without reading it as a certificate; a still-valid
HAProxy generation remains owned. Existing expiry, policy withdrawal, one-hour
scheduling,16 attempts and existing material/config bounds remain. Two pipe FDs
are added during acquisition. Complete and refused slots share the existing5MiB
maintenance reserve inside48MiB; no reclamation or resource ceiling is raised.

Pipe EOF proves writer closure only. Qualification must pin the actual8.0 client,
libs/build options and every fork/exec/stdio path, demonstrate that no relevant
role closes/replaces FD1 early, and independently establish process/resource
retirement. Current OpenBSD source analysis motivates the mechanism; it is not
exact-release/native proof. The source [main](https://raw.githubusercontent.com/openbsd/src/master/usr.sbin/acme-client/main.c)
can exit1 on a failed fork before its normal waits, so exit status alone was
insufficient. [Documented exit codes](https://man.openbsd.org/acme-client.1)
also distinguish ordinary failure and unchanged material.

With absent public.pem and an explicit valid HTTP-01 policy, the product-owned
prepare-appliance entry now binds the actual model, frontend trust/policy and all
provided backend roots. It records immutable73-byte first-boot intent before
fixed enable/readback commands, then73-byte ready. No account/domain key, CA
request, listener or fake certificate is produced during preparation. Both files
fit the existing maintenance reserve. Incomplete/mismatched records refuse load;
source state and original failures are never repaired. The product rc start uses
`boot`: a fresh idle state requires the exact recorded first-boot selection,
whereas a commissioned state starts its existing immutable generation. A changed
input/trust binding refuses before acquisition. The existing initial120s producer
and separate4s startup admission remain; certificate validation and ordinary
stage/enable/start occur under the same actual owner before serving.

The existing12-poll rc wait is unchanged. Acquisition may remain owned after that
wait reports not-ready; STATUS/HEALTH do not label pending issuance traffic-ready.
No operator is asked to generate or install the initial credential in this source
flow. Native initial-boot timing, rc reporting and issuer/network failures remain
acceptance gates, not a claim of an installed working appliance.

The private `update` entry requires a known stopped current service and invokes
the existing authenticated pinned package transaction. It publishes its root-only
control endpoint while updating. Every admitted old STOP is drained before that
endpoint retires and the actual writer lock is closed. The original cancellation
context remains owned through one new-helper attempt. During the brief endpoint
gap a STOP request can fail; it is never acknowledged as accepted/stopped. The
new helper independently obtains the writer, reauthenticates the retained exact
manifest/signature/key/current pin, checks expected digest/sequence/architecture/
expiry and installed assets, then validates the current service selection. It is
a newly invoked fixed executable; the updater cannot reuse its once-per-process
constructor or continue serving from its old Go image. No inherited lock,
credential, permission token, new principal or management listener is introduced.
Exact executable/dependency provenance still needs native qualification; a path
hash is not kernel-image attestation.

A bounded stdout observation reports the expected release only after the new
owner actually admits its original HAProxy child. It authorizes nothing: the new
owner already authenticated policy and holds its own service/control lifetime.
Its STOP mutex spans observation just as it spans birth. The old controller keeps
its original new-helper process object until this observation or bounded failure;
it may signal only that still-owned unreaped child. Positive handoff deliberately
leaves the new helper alive and seals old signalling: it is not retirement, a
consuming Wait or complete cleanup. Failed/unknown birth, status, wait or close
never starts another helper or falls back. The new-helper4s admission and at most
4s retirement are reserved inside the original120s update window (at least8s must
remain before attempting it). One extra root helper, one status pipe and one
kqueue can overlap during transition; actual FD/process/storage/script-descendant
peaks remain mandatory qualification under unchanged resource ceilings.

Portable interception drives the real update→control-drain→new-owner coordinator,
including STOP during drain and every failed stage. Metadata parsing tests are
negative/stale selection controls, not signify or image-authentication evidence.
Tagged tests, scoped vet and OpenBSD amd64/arm64 compile-only checks cover this
source. No live CA, keys, packages, services, sockets or native execution ran.
`update-stopped` still deliberately stays stopped; public lifecycle and updated
source entries continue unconditional refusal until qualification. Automatic
release selection/scheduling, actual positive credential tests and full installed
certificate/update/recovery/traffic acceptance remain open backlog work.

## Explicitly pinned scheduled update continuation (#24)

The existing protected update pin optionally supplies `install_after`, a positive
Unix timestamp. Omission/zero remains manual. The operator still chooses the
exact manifest, release key and package closure. No latest-release/channel
selection, download, discovery service, new signer or implicit issuer exists.

Before HAProxy birth, the actual service helper reads this optional policy and
authenticates the supplied manifest/signature and held package hashes through
the existing native verifier. This uses the unchanged four-second startup bound;
large/slow preflight refuses rather than borrowing the update window. The exact
policy and handles stay frozen; changed policy requires a new helper admission.
The settled latest exact manifest is recognized without replaying its update.
Invalid scheduled input refuses startup. An absent/unscheduled policy preserves
ordinary independently commissioned operation.

The original HAProxy loop observes the configured time without a timer goroutine.
It spends one due consideration, fixes the original120-second maintenance end
before current-policy readback, and admits its ordinary four-second original-child
retirement only if the exact selection is still current/unexpired, journal room
exists, no certificate operation is pending and STOP has not won. Known refusal
leaves the existing service; uncertainty retires it. No busy-loop or automatic
rearm occurs. Certificate-maintenance conflict requires a freshly admitted later
schedule, rather than racing two transitions. This is one explicit candidate,
not a complete automatic release-selection or delivery mechanism.

The real consuming wait, closed original queue and durable stopped journal must
precede package effects. Only that continuously held native owner may reuse its
pre-birth authenticated handles. The same cancellation lifetime then reaches the
existing pinned stopped transaction and one freshly authenticated helper handoff.
The maintenance deadline is reused after retirement, never renewed. Accepted
STOP stays permanent; failed/unknown retirement, journal, package or handoff has
no retry, old-image fallback or automatic recovery claim. Old control admission
is drained and its audit closed before writer transfer. The helper retains at
most the already bounded sixteen package handles plus existing maintenance
handles during service lifetime; native FD/allocation/peak proof remains open.

Focused pure/intercepted controls exercise timing, frozen selection, expiry,
conflicting renewal, accepted STOP, original terminal-before-update ordering and
failure refusal. Native tools, signatures/keys, package effects, service traffic,
process/resource closure and stopped-stream impact remain unexecuted acceptance.
Public operation entries continue unconditional refusal. This source slice does
not close #24, #26 or #29.
