# Finished standalone product: required completion backlog

Adopted2026-10-23: [maintenance source direction and first recovery slice](design/standalone-maintenance-source.md).
Optional explicit certificate automation/external delivery, pinned stopped updates
and one persisted-incident recovery are now approved source work. Actual
enrollment/credentials/packages/services/native qualification remain excluded.

The foreground, stopped-service-update MVP is an intermediate deliverable.
Routine manual installation, certificate maintenance, updates and recovery are
not the finished product. These items are required completion work for RP-01,
RP-05–RP-09 and G04–G10, not optional polish. Tracking them grants no live effects
or adoption of future privilege/trust changes. Every product remains independent;
optional integration failure cannot silently bypass a requested security feature.

## Automated installation and service integration

Tracked: [#22](https://github.com/gonz0w/vectivium/issues/22).

Provide a reproducible official-OpenBSD-package installation path, protected
configuration/state initialization, verified existing service identity/privilege
drop and native service start/stop/status integration. Repeated installation and
upgrade preserve existing configuration/certificates; conflicting ownership
refuses. Complete standalone install/reboot/upgrade/remove/restore acceptance
without suite accounts, agents or Bootweave. Routine operation must not need a
root terminal holding a foreground supervisor. Unsupported platforms, conflicting
installations, damaged ownership and uncertain prior processes require explicit
operator attention; normal installation/service management does not.

Source progress: fixed native source-package recipe/PLIST, protected roots and
immutable state, existing control status/stop, bounded base audit and separate
HEALTH, and initial setup enable/readback into the same foreground child owner
are implemented behind unconditional operational refusal. The rc setup action
backgrounds that original helper; no attached root terminal is required by this
source flow. Package creation/installation/removal/preservation, real base-tool
descendants,8.0 package/privilege/resource behavior, log retention, actual product
health and reboot/traffic acceptance remain unrun. This is not a completed item.

## Certificate provisioning, renewal and recovery

Tracked: [#23](https://github.com/gonz0w/vectivium/issues/23).

Provide supported local import and automated issuance/renewal with persisted
account/key state, exact identity/trust/key/chain/expiry validation, bounded retries
and atomic selection of a validated generation. Test restart, backup/restore,
rotation, network/issuer failure and expiry. A transient renewal failure retains
a still-valid certificate and reports state without routine operator work.
Expired trust, revoked/invalid identity, compromised keys and unrecoverable account
state require operator action; never generate insecure fallback credentials or
silently disable verification. Exact issuance/secret authority needs its own design.

## Safe automated updates

Tracked: [#24](https://github.com/gonz0w/vectivium/issues/24).

Provide reproducible package/configuration updates with preflight validation,
protected immutable staging, stale-writer prevention, bounded transition and
truthful observed state. Preserve active streams under qualified budgets or report
forced termination. Test crashes at every durable/process boundary, finite storage
and safe retained-generation reclamation. Routine updates must not require manual
stop/start, hand-editing paths or deleting retained generations. Untrusted inputs,
incompatible migrations and uncertain process/storage ownership refuse safely.

## Bounded automatic recovery and rollback

Tracked: [#25](https://github.com/gonz0w/vectivium/issues/25).

Automate recovery only where actual process retirement, generation compatibility,
material validity and durable ownership establish safety. No retry/fallback after
a possibly effected action or unknown birth/wait/close without that proof. Test
crash/reboot, partial writes, exhausted storage, interrupted updates and failed
rollback; bound attempts, time and resources and expose degraded state. Normal
recoverable failures should not require operator intervention. Lost custody,
ambiguous running processes, corrupt history and invalid old credentials remain
exceptional operator cases, not a button that accepts a PID or clears uncertainty.

## Standalone and non-suite acceptance

Tracked: [#26](https://github.com/gonz0w/vectivium/issues/26).

Demonstrate an unrelated operator can install and use hostname routing, TLS and
backend pools without another suite product. Complete required h1/h2, upstream
behavior, gRPC/WebSocket, certificate/service/update/recovery, resource and
accessibility acceptance on the supported native target. Validate documented,
versioned external configuration and non-suite integration fixtures. Separately
enable supported optional integrations and prove incompatible/missing/failed peers
refuse the affected required feature with no bypass and no new core dependency.
Portable/source review cannot replace these observations. Publish support limits
and recovery guidance; retain failed evidence and existing gate statuses.
