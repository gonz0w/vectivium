# Adopted standalone maintenance: first recovery integration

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
