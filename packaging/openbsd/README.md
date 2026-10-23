# OpenBSD package/service source

Install the built preview CLI at `/usr/local/sbin/vectivium` root:wheel0555,
the separately built tagged `cmd/vectivium-supervisor` at
`/usr/local/libexec/vectivium-supervisor` root:wheel0500, and `vectivium.rc` at
`/etc/rc.d/vectivium` root:wheel0555. This is a prospective package layout,
not a qualified release, dependency pin or permission to install it.
The supervisor entry currently exits77 for every recognized operation.

The native install source creates missing protected configuration/state roots,
never repairs an existing root and initializes only a fresh state namespace.
Existing files, keys, generations and history must be preserved by package update
or removal. A partially initialized namespace requires explicit diagnosis; it
is never deleted or automatically reconstructed. A valid existing namespace is
checked with the ordinary stopped inventory operation, not reinstalled.

Package installation does not enable the service. Complete per-instance private
configuration/certificate commissioning and a validated initial selection first;
then the source `commission` operation enables only `vectivium` using base rcctl
and verifies that setting separately, then starts under the same original owner.
Interrupted intent blocks subsequent work. Source `/etc/rc.d/vectivium setup`
backgrounds that original helper, which loads its own inventory once;
it waits for authenticated ownership status, never a guessed PID or traffic-ready
claim. Fresh initialization and per-instance input import precede setup. Existing
state can be inspected, never repaired/reinitialized after an unknown effect.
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

`Makefile` now supplies the actual unexecuted native `source-package` recipe and
`PLIST` has exact assets/modes and no persistent configuration/state entries or
package root hooks. It uses the standard base pkg_create format; it is our local
development package, not an official OpenBSD product package. The default target
refuses a qualified-release build. Native source packaging requires an unprivileged
OpenBSD8.0 builder with already available pinned Go/module dependencies. It creates
one fresh retained `.source-package` directory, refuses reuse and supplies no
cleanup/install target. The exact HAProxy3.2.25 dependency is a development candidate
only, not an adopted/qualified runtime pin. Do not run this recipe under present
native holds or infer package authentication/signing from pkg_create completion.

The adopted Bootweave appliance uses this same product code/package and the
declarative `appliance-profile.json` requirement data. It is not a second installer
or an executable privileged profile. Standalone packaging remains supported;
Bootweave is never required at runtime and Aegvium remains optional. Actual
source/installer binding, current dependency closure, per-instance material,
package preservation/removal, useful traffic health and automation acceptance
remain required. Logging now has closed source events through base sendsyslog
with explicit audit health; kernel acceptance is not durable log delivery.

Bootweave's stock bootstrap uses the fixed `prepare-appliance` source verb,
which initializes only fresh state through the actual Install owner, stages
supplied configuration/material and enables future startup without
starting the serving path. Interactive setup still uses `commission`. Both are
unavailable pending qualification. Missing certificate material refuses stopped
preparation; first-boot ACME commissioning is not yet a completed appliance path.
