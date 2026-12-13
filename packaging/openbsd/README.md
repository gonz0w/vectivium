# OpenBSD package/service source

The prospective package places the preview CLI at `/usr/local/sbin/vectivium`
(root:wheel, 0555), the separately built tagged `cmd/vectivium-supervisor` at
`/usr/local/libexec/vectivium-supervisor` (root:wheel, 0500), and `vectivium.rc`
at `/etc/rc.d/vectivium` (root:wheel, 0555). This layout has no qualified
release or dependency pin. The supervisor entry exits 77 for every recognized
operation. Installation and service execution remain unapproved.

The native install source creates missing protected configuration/state roots,
never repairs an existing root and initializes only a fresh state namespace.
Existing files, keys, generations and history must be preserved by package update
or removal. A partially initialized namespace requires explicit diagnosis; it
is never deleted or automatically reconstructed. A valid existing namespace is
checked with the ordinary stopped inventory operation, not reinstalled.

## Standalone setup with a supplied certificate

Package installation does not enable the service. The proposed setup requires
initialized state and per-instance files in `/etc/vectivium/standalone/input`.
The directory must be root:wheel 0700. Each file must be a regular root:wheel
0600 file with one link.

| File | Required input |
| --- | --- |
| `model.json` | Version 1 model with explicit `inspection: "none"` on every route and the exact absolute paths below. |
| `public.pem` | Frontend certificate chain and matching private key for the configured hostnames. |
| `root_<pool>.pem` | Trusted CA certificates for the named backend pool. |

For the [preview example](../../examples/model.json), the standalone model needs
`/etc/vectivium/standalone/input/public.pem` as `listener.certificate` and
`/etc/vectivium/standalone/input/root_origin.pem` as the origin pool's
`tls.ca_file`. The preview paths as written fail standalone admission.

The proposed `/etc/rc.d/vectivium setup` action backgrounds the helper. Its
`commission` operation validates and stages the input, enables only `vectivium`
using base rcctl, verifies that setting separately, and starts under the same
owner. The script waits for authenticated ownership status. This does not
establish traffic readiness. An interrupted enable blocks subsequent work.
No package post-install root hook, automatic key creation, shared/default secret,
arbitrary user command or account creation is supplied.

## Startup and recovery

The script overrides start/check/stop and disables reload. Automatic `boot`
admits a completed initial commissioning or a clean stopped current generation.
It refuses a merely staged initial selection, a pending staged change beside a
current generation, failed or uncertain history, and incomplete commissioning.
The separate deferred first-boot path admits a fresh idle state only with its
matching recorded preparation and bound input. Explicit source operations retain
their own admission rules. If automatic boot refuses, preserve the state and
diagnose the history and input before any separately authorized recovery. Do not
clear the history, retry uncertain effects, or select another generation as a
fallback.

The approved service design uses root-only start, stop and restart actions.
Start polls ownership. STOP requires a terminal journal record, an absent
control endpoint and acquisition of the writer lock. Restart may start a new
owner only after STOP succeeds. A failed or uncertain stop must not trigger a
process-pattern signal or a replacement start. A stale socket or interrupted
intent remains an explicit error. There is no automatic fallback to another
generation. The service actions and their interaction with OpenBSD 8.0 rcctl
require native qualification before installation or enablement.

The privilege change alters the generated configuration. A retained generation
created with the older rendering fails the current exact-content check. Preserve
its files and history for diagnosis. There is no automatic migration or overwrite.

## Package and integration limits

The OpenBSD 8.0 amd64 release candidates are HAProxy 3.2.25, PCRE2 10.48
and bzip2 1.0.8p0. Their archive signatures and payload hashes were checked
against the package key published online. Independent trust in that key and
installed package behavior remain qualification requirements.

The approved privilege design starts the fixed HAProxy child under the root
supervisor and requires its generated configuration to use `user _haproxy`,
`group _haproxy`, `chroot /var/haproxy` and `zero-warning`. The release
package defines `_haproxy` with UID and GID 604. Before validation and startup,
the helper checks local account files and libc identity resolution and requires
an empty root:wheel 0755 jail. The rc script refuses setup, start and restart
if the stock HAProxy service is enabled. Conflicts require operator diagnosis.
A successful configuration check cannot establish the live privilege drop or
closure of inherited file descriptors. Both require native observations.

The [OpenBSD validation plan](../../docs/design/standalone-openbsd-validation.md)
records the privilege boundary, package evidence and remaining checks. The
operational entry continues to refuse.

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

Vectivium's own `../bootweave/profile.py` selects the product prepare-appliance
entry through Bootweave's generic package-entry contract. No Vect path or command
mapping belongs in Bootweave. Supplied valid material is staged/commissioned while
stopped. With missing public.pem and an explicit HTTP-01 policy, preparation records
bound first-boot intent/ready and enables future setup without CA contact or keys.
The product rc start calls `boot`, which acquires/validates the initial certificate
before serving or starts an admitted existing selection. Changed/partial
preparation refuses. The12-poll rc wait can report not-ready while acquisition is
still owned; STATUS/HEALTH never promise traffic readiness for pending issuance.
Interactive setup still uses commission. Every operational entry remains refused;
this is source automation, not installed/native acceptance.

Private update source completes a pinned stopped transaction, drains old STOP
admission and attempts one independently authenticated new helper. During the
endpoint gap STOP is unacknowledged, rather than falsely reported stopped. The
old cancellation owner remains until acknowledged handoff; the new owner keeps
its own STOP/birth context. No inherited writer lock or allow token, old-image
restart, fallback or retry is used. See the maintenance design for finite resource
accounting, uncertainty and native proof requirements.

Optional `install_after` in the protected version1 update pin schedules that exact
supplied release (Unix seconds; omitted/zero means manual). Its signature and
package closure are admitted before HAProxy birth within the existing startup
bound. The original service owner later performs at most one due stop/update/
fresh-helper transition; accepted STOP and uncertainty still refuse. The latest
completed exact pin is not replayed. Candidate delivery/selection stays explicit;
there is no download or tracking of arbitrary latest releases. A changed/expired
selection or active renewal refuses that attempt. See the maintenance design's
scheduled-update section for timing, startup and qualification limits.
