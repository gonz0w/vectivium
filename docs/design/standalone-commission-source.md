# Standalone commissioning, packaging and observability source EDD/TDD

Continuation of the approved package/service and appliance logging/monitoring
source direction. All public operational entries continue to refuse. No live
package, root, rc configuration, logging socket, credential or service effect is
authorized or executed. Existing original-child and native gates remain.

## Setup and existing state

The native package recipe builds the two existing Go commands and the fixed rc
script, using base pkg_create format. It ships no private configuration, key,
state directory or per-instance default. Package update/removal therefore cannot
overwrite those persistent files. The package itself never enables or starts a
service; its helper remains unavailable until qualification. No arbitrary package
hook, alternate root command, supplied executable or network fallback is added.
Exact official HAProxy package/dependency closure and native package behavior
remain qualification gates. A source development package is not a release.

Fresh initialization retains exclusive creation and exact protected-root checks.
Existing state is independently inventoried with the ordinary loader, never
reinitialized or permission-repaired. Partial/malformed/version-conflicting state
refuses and stays retained. Package asset ownership/mode verification and normal
update/removal acceptance remain required; user data is never claimed disposable.

One new fixed `commission` helper verb performs initial standalone setup after
operator-supplied protected model/TLS material exists. It accepts only a certain
pre-first-start state (no current/previous generation), stages and validates the
actual immutable input with the existing coordinator, persists an `enabling`
intent, runs only `/usr/sbin/rcctl enable vectivium`, then independently runs only
`/usr/sbin/rcctl get vectivium status`. Only known successful original waits and
the base readback permit `commissioned` outcome. The same helper then follows
the ordinary revalidated Start path under its already-owned control endpoint and
writer lock. No renewed preparation clock or owner/cancellation handoff occurs.
The fixed rc `setup` action backgrounds this helper and waits for authenticated
ownership status, so routine setup does not require an attached root terminal.
The actor itself performs the complete inventory once; no separate preflight is
used as authority or to renew that clock. The optional fixed `inspect` verb is a
separate read-only full-inventory check for existing stopped state. Fresh
initialization and private input import still precede setup; no automatic
initialization retry after a partial operation. Status/health clients each have
one1s total window;12 rc polls plus sleeps stay bounded without extending the
actor's original4s preparation or retirement windows.
Repeated pre-first-start commissioning revalidates retained/input bytes; it never
overwrites snapshots, creates credentials, or substitutes a prior success report.

Both new phases retain the fixed209-byte record, limits and generation binding.
The combined setup path reserves all eight journal records against its one
actual loaded inventory before staging/enablement; a predictably full startup
cannot first enable the service. No directory is reloaded to manufacture space.
`enabling` is uncertain and blocks every subsequent admission after interruption;
failed/unknown enable or readback cannot automatically retry, disable, roll back
rc.conf.local or clear uncertainty. `commissioned` remains a selected staged
generation, not a running/ready certificate. Earlier readers reject new phases;
there is no accepted native state migration or retroactive qualification.
The private shared original-child owner executes these two fixed preparation
commands sequentially under the existing one4s preparation clock, exact
cancellation, kqueue/signal/sole-Wait and descriptor rules. No shell argument
interpolation, caller PID, group kill or new timing budget is introduced. Only the
existing dedicated helper is backgrounded by rc; no new supervisor or observer
is introduced. Base rcctl may itself use base descendants; its exact source/loader
closure, terminal descendant/writer proof and behavior remain native gates.

## Logs and health

Expose a root-only fixed HEALTH request on the existing control connection.
It reports service ownership, audit sink state and traffic qualification
separately; service ownership never implies successful TLS/backend traffic.
No new endpoint, listener, collector, caller-selectable path or raw data field.
Only closed event codes may reach the base local syslog sink; no model, host,
address, PEM, argv, raw error, request body, cookie, query or backend response.
Use at most32 attempted events of at most64 bytes per helper lifetime through
base [sendsyslog](https://man.openbsd.org/OpenBSD-8.0/sendsyslog.2), flags0 (no
console fallback). This needs no additional socket/path capability. No reconnect
loop, filesystem log growth, retention deletion or external transport is added.
The sink reports kernel acceptance, not durable retention/delivery. Loss or
unavailability is explicit degraded audit health and cannot manufacture readiness.
Rotation/storage retention remains base syslog/newsyslog policy and native
appliance acceptance, with no production policy/security changes performed here.

## Focused tests

Intercept the actual commissioning coordinator: initial/repeated success,
noninitial/uncertain/full refusal, stale material, validation failure, each intent/
outcome failure, enable/readback known failure and unknown ownership, cancellation
before/between actions, no serve and no automatic rollback/retry. Test actual
closed event encoder/finite audit accounting and HEALTH replies for malformed,
unauthorized and degraded cases. No real keys, root/files/sockets/processes or rc
effects. Source cross-build/vet covers selected OpenBSD architectures. Native
package/rc/syslog/child descendants, allocation and usable traffic stay unrun.
