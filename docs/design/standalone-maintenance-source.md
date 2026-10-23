# Adopted standalone maintenance source

Stories #23–#25, existing PR27 batch. On2026-10-23 the owner adopted optional
explicit ACME HTTP-01 or verified external certificate delivery, authenticated
operator-pinned stopped updates, and one recovery attempt per persisted incident.
This permits source implementation, not actual keys, issuer enrollment, listeners,
package/service/security changes or native execution. Product standalone/optional
Aeg boundaries and unconditional public operational refusal are unchanged.

## Cohesive first slice: one same-generation replacement

The existing actual supervisor coordinator now records a failed original service
outcome before asking its private native store to spend one recovery claim. The
store requires the original service child (not a validation child) to have a
known consuming wait, revoked signals and a closed original queue, with the same
protected writer lock/material owner and no cancellation/uncertainty. There is no
caller PID, path receipt or external recovery provider.

The claim is an exclusive immutable file under protected root:wheel0700
`/var/db/vectivium/standalone/incidents`, named for the current generation. It is
written/read back/fsynced with its parent and closed before replacement validation
or birth. Failure/unknown storage retains uncertainty and stops. The marker and
generation are never automatically removed. This initial implementation is
deliberately stricter than automatic healthy rearming: one attempt per generation,
including replacement-child failures; elapsed time, helper restart and reboot
cannot rearm it. Explicit rearm is not yet implemented. A separately approved new
generation has a separate claim. State restore/clone requires current trustworthy
lineage; opaque rollback of trusted storage is not magically detectable.

Replacement re-reads and validates the same current immutable snapshot and uses
the existing original-child path. No prior policy or certificate is selected.
The old child's terminal ownership must be complete first; a distinct recovery
admission then uses the unchanged four-second startup cap, with its origin before
the durable claim and no renewal after validation. Old retirement/stop windows
and the original cancellation context are not extended. No third automatic birth
is possible. Journal capacity is reserved before claiming.

The finite store addition is at most16 markers of70 bytes:1,120 bytes of file
data plus directory/inode/allocation overhead. Full file-data accounting is the
existing48MiB generation allowance plus856,064 journal bytes plus1,120 incident
bytes; allocation/FD/resource qualification remains required, with no ceiling
raised. One protected directory is held and one marker file is opened/closed for
the claim. One validator and one replacement service child run sequentially after
the original child is terminal; no parallel old/new service is introduced.
Control status leaves owned-running as soon as terminal ownership is established;
it says starting during claim/revalidation, and preserves concurrent STOP/retiring.
Only an actual new service birth restores owned-running. An unsolicited clean
service exit is a failure too, whereas an accepted stop is never an incident.

The native store now requires the incidents directory in the exact protected
inventory. Fresh installation creates it. The former unqualified three-entry
source-state layout refuses; no implicit migration, ownership repair or erasure
of retained history occurs. Journal record bytes remain unchanged. Actual native
storage, reboot, restore and process behavior remain unqualified.

## Proportional TDD and remaining work

Focused memory interception drives the real coordinator: durable failure→claim→
same-generation revalidation→replacement; replacement failure stays exhausted;
helper restart/explicit start never clears the persisted allowance; explicit stop,
unknown wait, failed terminal journal and failed claim cannot cause replacement.
Run affected tagged standalone tests/vet and compile OpenBSD source for supported
architectures without executing it. No credential generation or listening tests.

Certificate issuer/account/domain/key/challenge configuration, automated external
delivery and actual validation/renewal/expiry behavior remain #23 source work.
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
leaf SHA256 values. External delivery reads fixed `incoming/public.pem` and
`frontend-roots.pem`; verifies matching key, server identity, ordered presented
chain, validity, explicit CA roots and configured revocations; then builds only
new public material. Route/backend bytes and backend trust stay unchanged. The
existing journal stages an immutable candidate without selecting/starting it.
Ordinary startup/recovery also enforce a present certificate policy. No online
revocation observation is claimed. External wildcards require the exact wildcard
SAN; HTTP-01 does not promise wildcard issuance.

Optional ACME configuration uses the explicit issuer, fixed private account/key/
chain paths and `challengedir /var/www/vectivium-acme`, never the shared default.
Rendering executes no client. Challenge-only httpd/account ownership, enrollment,
delivery completion and real expiry/renewal remain source/qualification work.
The earlier stopped-only checkpoint refused private `renew`; the continuation
below now admits one explicit external-delivery request through the actual owner.
ACME acquisition and scheduled renewal remain unavailable. A durable candidate
must precede STOP; a Go buffer or file arrival cannot substitute. Clean acquisition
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

The next source slice adds one root-only `VWCTL1 RENEW` request on the existing
local control protocol. It is an acknowledgement of pending work, not success,
a transferable permission, or a second writer. Only an owned-running original
service may admit it, at most once per helper lifetime. The main service owner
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
replacement birth, never traffic/credential/native qualification. This first
source slice permits one attempt per helper; it is not a finished unattended
renewal scheduler. Ordinary STATUS/HEALTH meanings remain unchanged. ACME child/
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
