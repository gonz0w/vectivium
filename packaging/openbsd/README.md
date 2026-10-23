# OpenBSD package/service source

Install the built preview CLI at `/usr/local/sbin/vectivium` root:wheel0555,
the separately built tagged `cmd/vectivium-supervisor` at
`/usr/local/libexec/vectivium-supervisor` root:wheel0500, and `vectivium.rc` at
`/etc/rc.d/vectivium` root:wheel0555. This is a prospective package layout,
not a completed ports recipe, dependency pin or permission to install it.
The supervisor entry currently exits77 for every recognized operation.

The native install source creates missing protected configuration/state roots,
never repairs an existing root and initializes only a fresh state namespace.
Existing files, keys, generations and history must be preserved by package update
or removal. A partially initialized namespace requires explicit diagnosis; it
is never deleted or automatically reconstructed. A valid existing namespace is
checked with the ordinary stopped inventory operation, not reinstalled.

Package installation does not enable the service. Complete per-instance private
configuration/certificate commissioning and a validated initial selection first;
then a future qualified setup operation enables only `vectivium` using base rcctl.
No package post-install root hook, automatic key creation, shared/default secret,
arbitrary user command, account creation or automatic crash recovery is supplied.

The script overrides start/check/stop and disables reload. Start polls ownership;
STOP must return only after terminal-history/endpoint/lock proof. Default
process-pattern kill/check is never an acceptable fallback. A stale socket or
interrupted intent remains an explicit error. There is no automatic fallback to
another generation. Service startup and exact stock rc.subr behavior must be
qualified on OpenBSD8.0 before this source can be installed or enabled.

Current official8.0/amd64 package directory lists HAProxy3.2.25. Complete signed
package/dependency/privilege compatibility and service commissioning are still
unqualified; no earlier7.9 package receipt or version substitution qualifies them.
