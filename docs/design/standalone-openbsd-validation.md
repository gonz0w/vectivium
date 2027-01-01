# Standalone validation on OpenBSD 8.0 amd64

This is a proposed qualification sequence for [installation and service](https://github.com/gonz0w/vectivium/issues/22)
and the [standalone walkthrough](https://github.com/gonz0w/vectivium/issues/29).
Start with the [dedicated worker plan](standalone-worker-qualification.md).
The [current decision](../AUTHORITY.md#standalone-functional-planning-on-the-dedicated-worker)
selects it for functional planning and final qualification. A separately
approved non-product boot precedes later functional cases and final qualification.
That proposed KVM trial binds one private raw disk and stops at the installer
prompt. Preserve the disk and evidence under the worker plan.
The [earlier owner decision](https://github.com/gonz0w/vectivium/issues/22#issuecomment-7680040241)
covers privilege changes in source and a single static package inspection.
The helper still exits 77. No installed system or working proxy has been verified. Keep the [execution limits](../AUTHORITY.md) in force.

## Package evidence observed on 2026-12-13

Use the [8.0 release](https://www.openbsd.org/80.html) for amd64 only.
The Ed25519 signature on the [base manifest](https://cdn.openbsd.org/pub/OpenBSD/8.0/amd64/SHA256.sig)
verified against the release page's `openbsd-80-base.pub` with OpenSSL 4.1.0.
The signed body matched [SHA256](https://cdn.openbsd.org/pub/OpenBSD/8.0/amd64/SHA256)
byte for byte. A one-byte mutation failed verification. This checks consistency
of online sources. Require an independently trusted release key and verification
of the actual media before use. Expected SHA256 for `install80.iso` is
`bc85d747c6ee4354d14fbfeee38087500386a2e9d86fa7b5ab13d840d902aa33`.
Freeze applicable [errata](https://www.openbsd.org/errata80.html) through
035_pfafto at this observation, including the LibreSSL and kqueue fixes.
Verify signed patches and read back the installed patch level before testing.
Reassess changes to any index, erratum or advisory before proceeding.

The [release package index](https://cdn.openbsd.org/pub/OpenBSD/8.0/packages/amd64/SHA256)
and [stable update index](https://cdn.openbsd.org/pub/OpenBSD/8.0/packages-stable/amd64/SHA256)
give this candidate runtime set. None of these three had a stable replacement.
Each archive URL uses the release index directory and the exact filename below.
The SHA256 values are base64 as published. All three downloaded archives matched.

| Archive | SHA256 | Release port and expected non-base dependency |
| --- | --- | --- |
| `haproxy-3.2.25.tgz` | `m9Vv6TgTe1iSfz6IV/GcQmK8+fqdMMonuLGB3zvg69w=` | [net/haproxy 1.141](https://cvsweb.openbsd.org/checkout/ports/net/haproxy/Makefile?rev=1.141) uses PCRE2 |
| `pcre2-10.48.tgz` | `bxhhwjTpea8dSIbKXaK6lmFybba5xFckmbS3+ShmHGc=` | [devel/pcre2 1.23](https://cvsweb.openbsd.org/checkout/ports/devel/pcre2/Makefile?rev=1.23) uses libbz2 |
| `bzip2-1.0.8p0.tgz` | `P1zfzL6xkFSTqE3iNhIIj9JY/CzRPQMc5dFpyfjHjHc=` | [archivers/bzip2 1.80](https://cvsweb.openbsd.org/checkout/ports/archivers/bzip2/Makefile?rev=1.80) uses base libc |

For comparison, the SHA256 digests of the two index files in hex were
`d82dde1f701d1fddfd1fd57e497f78cca6b1f3cb2cfadcd863ce46a359dbebea`
(release) and `419042790a6c5dec9e384f4e374c379c34ba0ad41b6e4e316b58a024d7eba036`
(stable). The [archive receipt](../evidence/openbsd80-amd64-packages.md)
records signature, payload, dependency and executable metadata checks. Require
independent trust in the package key, actual package-manager verification and
comparison with installed libraries before adoption. Preserve license and advisory
review for each input, including [upstream fixes after 3.2.25](https://www.haproxy.org/bugs/bugs-3.2.25.html).
Stop on any mismatch, unresolved exposure or unexpected dependency.

### Vectivium and test inputs

The [recipe](../../packaging/openbsd/Makefile) targets a private development
candidate `vectivium-0.0.0.tgz`. The [pkg_create](https://man.openbsd.org/OpenBSD-8.0/pkg_create.1)
dependency `net/haproxy:=:haproxy-3.2.25` requests that exact package.
Inspect the emitted packing list and resolver behavior. The recipe supplies
neither a signature nor a release identity. Require an approved private package
signer, public trust anchor, exact artifact digest and rejection of tampered or
unsigned input before installation. Git signing does not satisfy this gate.
Never use unsigned overrides or trusted-directory exceptions to
[pkg_add](https://man.openbsd.org/OpenBSD-8.0/pkg_add.1).

Build separately as an unprivileged user from a reviewed source tree with
offline modules, `CGO_ENABLED=0` and the [locked x/sys checksum](../../go.sum).
The [build and signing plan](standalone-build-signing.md) records the
proposed build-only compiler, signer separation and worker requirements.
Keep the [1.27.0 development pin](../../TESTING.md) unchanged and Go off
the service image. Freeze an independent test client, origin,
observer, versions and hashes separately. A possible client is stable
`curl-8.24.0.tgz` with HTTP/2 support to be demonstrated. Its complete signed
closure is still open. Neither build nor test packages enter the runtime set.

## Approved service privilege contract

The [release packing list](https://cvsweb.openbsd.org/checkout/ports/net/haproxy/pkg/PLIST?rev=1.11)
defines `_haproxy` (UID/GID 604, home `/var/haproxy`, shell `/sbin/nologin`).
The [sample](https://cvsweb.openbsd.org/checkout/ports/net/haproxy/files/haproxy.cfg?rev=1.3)
sets the account and chroot. Vectivium supplies its own configuration on fd 3.
It never inherits the sample. Keep the [stock service](https://cvsweb.openbsd.org/checkout/ports/net/haproxy/pkg/haproxy.rc?rev=1.6)
disabled. Refuse an existing conflicting owner, account, jail or listener.

| Actor | Allowed work and required proof |
| --- | --- |
| Operator | Run the preview unprivileged. Only root may initialize protected state, commission a supplied identity or control service. No setuid program, new management account, network control or attached terminal for steady operation. |
| Vectivium supervisor | Root:wheel, real and effective UID/GID 0. Hold the writer lock and original child. Keep configuration and state under `/etc/vectivium/standalone` and `/var/db/vectivium/standalone` on local FFS, directories 0700 and single-link regular files 0600. Authenticate both peers on the 0600 root-only [control socket](standalone-service-source.md). |
| HAProxy during startup | Only the fixed [validator or foreground child](../../internal/standalone/process_openbsd_source.go) may load protected material as root. Validate the immutable config with `-c -f /dev/fd/3`. Start that same generation with `-db -f /dev/fd/3`. Allow only the selected frontend bind. No daemonization, external commands, raw directives or extra admin socket. |
| Serving HAProxy | Require fixed global `user _haproxy`, `group _haproxy` and `chroot /var/haproxy` before handling requests. Require a root-owned, non-writable-by-worker, empty jail. Independently witness the jail, real/effective/saved IDs, no extra groups, no privileged worker and no retained config, key-file, control or writer descriptors. The TLS key necessarily remains in process memory. |

The [renderer](../../internal/plan/standalone_source.go) sets the three
[global directives](https://docs.haproxy.org/3.2/configuration.html) and
`zero-warning`. Before each validation and serving launch, [engine admission](../../internal/standalone/engine_openbsd_source.go)
checks local root:wheel 0644 passwd and group files (1 MiB each at most),
rejects conflicting IDs, extra membership and nonlocal entries, and compares
the named libc UID, primary GID and group GID. The fixed 8.0 ABI uses
[pwd.h](https://cvsweb.openbsd.org/checkout/src/include/pwd.h?rev=1.26) and
[grp.h](https://cvsweb.openbsd.org/checkout/src/include/grp.h?rev=1.13).
Require an empty root:wheel 0755 jail on local FFS. These checks never repair
a conflict or gate STOP on the current engine installation. Earlier generation
IDs bind input and material, so incompatible rendered bytes cause refusal
without overwriting a saved generation.

The [rc script](../../packaging/openbsd/vectivium.rc) sets `rc_usercheck=NO`
for privileged checks per [rc.subr(8)](https://man.openbsd.org/OpenBSD-8.0/rc.subr.8).
In [8.0 rc.subr 1.168](https://cvsweb.openbsd.org/checkout/src/etc/rc.d/rc.subr?rev=1.168)
stock stop can exit successfully on a failed check or signal by pattern on
timeout. Only check uses `rc_cmd`. Setup, start and restart reject stock HAProxy
in the base-parsed service list. STOP goes directly to the authenticated client
without checking STATUS first. Restart requires successful STOP before a fresh
script start. Keep the [existing deadlines](standalone-service-source.md).
No ownership reply establishes traffic readiness.

Before a service request, specify the exact native witnesses for the libc ABI,
agreement of the account database with the local home and shell, stock service
absence, installed modes, jail, listener exclusivity and each child's IDs and
open descriptors. The rc list alone cannot exclude a manually started process.
Verify in particular that HAProxy closes the inherited fd 3 after parsing.
Public entry stays closed while these requirements are unresolved. An
unobservable property stays unknown.

## Functional testing on this Mac

This section preserves the earlier Mac proposal and its holds. The
[current worker decision](../AUTHORITY.md#standalone-functional-planning-on-the-dedicated-worker)
moves functional planning to the dedicated amd64 worker. The
[earlier decision](../AUTHORITY.md#standalone-functional-testing-on-the-mac--2026-12-13)
selected QEMU on this ARM64 Mac to emulate OpenBSD 8.0 amd64. Record any
historical results as
**amd64 functional, QEMU TCG, ARM64 host**. Keep the exact host, guest,
tool, input and source identities with each observation. Neither a boot
banner nor a passing test establishes physical amd64 behavior, representative
performance or worker isolation. [QEMU excludes TCG from its isolation
guarantees](https://www.qemu.org/docs/master/system/security.html).

Cam requested an [outer ARM64 Linux VM design](mac-arm64-linux.md) for this
Mac. Its first proposed trial boots only offline Debian 13 arm64 with QEMU
and Apple's Hypervisor Framework (HVF). A later, separately approved trial
would boot a fresh outer Linux VM and one diskless OpenBSD 8.0 amd64 guest
inside it. The Mac host controls remain unqualified. Hold direct TCG and
all candidate builds and execution until their required boundaries are
qualified. This proposal remains held.

### Before requesting a Mac run

Cam selected a [dedicated quiet window](https://github.com/gonz0w/vectivium/issues/22#issuecomment-7682973411)
for this future run. Cam identifies its start and end with a time zone and
names a cancellation owner. Coordinate existing work with its owners and
prevent new competing work during the window. An independent observer checks
current workload and capacity evidence before and throughout the attempt.
Do not stop another fixture. No window is scheduled or reserved yet.

The window covers one attempt within the existing 60-minute limit,
including the 15-minute closure reserve. Media acquisition and the boot
still require separate approvals.

1. **Check present custody.** The [November reboot evidence](../evidence/mac-custody-2026-12-13.md)
   resolves the historical process question in the [October hold](../milestones/M2a/B1-retained/README.md).
   Reconcile current reservations, competing workloads,
   outstanding writers, descriptors and capacity separately. A process
   snapshot or permission alone cannot do this. Leave other fixtures alone.
   Do not retry denied observations or treat a restart as permission to
   reuse retained state.
2. **Qualify the Mac boundary.** Require a complete retained controller
   and independent observer, exact-source review and offline replay in an
   admitted boundary. Demonstrate enforceable Mac host limits and independent
   peak measurements, including concurrent demand. Linux cgroup settings
   and guest RAM values cannot supply that evidence. Keep the frozen executor
   disabled.
3. **Prepare the outer trial.** Follow the [ARM64 Linux design](mac-arm64-linux.md)
   to identify exact trusted inputs, controls, resource limits, expected
   output, failure handling and retained evidence. Request media acquisition
   separately before obtaining any inputs.
4. **Submit one reviewed boot request to Cam.** Bind the current Mac boot,
   source base/head/tree, one-use ID, expiry, cancellation owner, executable
   and dependencies, machine, CPU, arguments, input hashes and fresh paths.
   Include the reservation, deadlines and independent verifier. Stop on
   missing evidence or drift. Request approval after independent review.

### First Mac trial

The original direct-TCG proposal below remains held. Its
[Mac resource checks](../evidence/mac-host-qualification-2026-12-15.md)
did not qualify the host boundary. The first Mac proposal in this sequence would boot only
the [outer Linux VM](mac-arm64-linux.md), without an x86 emulator, OpenBSD
media or product code. No VM start or media acquisition is authorized.

### Held direct-TCG reference

The [original controller](mac-boot-controller.md) assumes trusted official
media and a fixed reviewed console sequence. It proposes one unprivileged
foreground `qemu-system-x86_64` with TCG as the only accelerator.
Start paused. Check the actual process, arguments,
confinement, devices and descriptors before resuming. Attach the verified
CD read-only, with no writable guest disk. Disable default devices and
user configuration. Allow only the reviewed boot and console devices and
private controller channels. Deny network access, forwarding, host
listeners, mounts, shares, home access, agents and credentials.

Apply the [resource ceilings below](#isolated-native-validation-all-cases-pending)
to this diskless probe. Allow one attempt, one vCPU, 1 GiB guest RAM,
1 GiB work including staging and 64 MiB evidence. Reserve the last 15
minutes of the 60-minute window for closure. Do not
extend the deadline for emulation. Require the expected amd64 RAMDISK
banner and installer prompt in bounded serial evidence. Stop at the prompt.
No install, build, service or product code. Record a missing prompt or
unexpected device as a failure without changing the launch or retrying.

Require direct-child status, stream EOF and close results, scoped writer
and resource reconciliation and exclusive retained receipts on every exit.
Retire signal rights before the sole consuming wait. Never signal a sampled
PID or group. Retain partial evidence, block reuse on uncertainty and hash
only quiescent new outputs. No deletion.

### Later Mac functional tests

| Stage | Evidence to collect after separate approval |
| --- | --- |
| Trusted platform | In a fresh guest, use verified install media, patches and official packages to check installed boot, dependency resolution, HAProxy version, service account and installed modes. No project code or scripts in direct TCG. |
| Vectivium package | Once a candidate boundary is qualified, apply the [build and signing rules](standalone-build-signing.md#prepare-trusted-build-inputs) and repeat [packet 1](#packet-1--installation-only) under emulation. Require exit 77 and no activation. |
| Service and traffic | Only after the separate lab entry, synthetic material and guest-only listener approvals, exercise [packet 2](#packet-2--service-and-traffic) and separately approved lifecycle cases. Record failures as observed, including timeouts. |

The [pinned worker rules](https://github.com/gonz0w/suite-standards/blob/331e2c22027b3da414b7abfa9d2f4ef08925b883/docs/local-capacity.md#worker-qualification-prerequisite)
and [candidate policy](../../TESTING.md#later-milestone-design) still apply.
The [outer Linux design](mac-arm64-linux.md) requires aggregate budgets and
independent qualification at both layers. Until that boundary is qualified,
hold candidate builds and execution. A signature, trusted boot or owner
consent alone cannot qualify direct TCG.

The selected dedicated worker path requires its own qualified boundary and
separate approvals. Never promote emulation results to hardware results.

## Remaining decisions

Resolve builder provenance, private package signing and lab-only entry authority.
Approve exact media, patches, tools and synthetic material separately before
acquisition or creation. Review each native packet below before requesting its
own one-use human approval. No existing fixture, historical packet or prior
approval can serve as one.

## Isolated native validation, all cases pending

Complete [worker qualification](standalone-worker-qualification.md#first-kvm-trial-and-acceptance)
before functional tests or final product qualification. The first KVM boot
satisfies neither product packet below. Use one fresh OpenBSD 8.0 amd64 KVM
guest per separately approved packet. No fallback to the shared Mac or
software emulation. No NIC, forwarding, host mounts, shared folders, agents,
real credentials, external DNS, CA contact, suite services or host listeners.
Use sealed read-only inputs, a private writable disk and bounded redacted
serial evidence. Keep HTTP/3 and UDP disabled. No firewall changes.

Proposed ceilings per packet are one vCPU, 1 GiB RAM, 8 GiB disk, 1 GiB work
and 64 MiB evidence including 8 MiB serial and 4 MiB observer. Allow one
attempt, 45 minutes work and 15 minutes reserved for closure. Before admission,
bind exact base/head/tree, tools, inputs, executable paths, commands, deadlines,
file descriptor and process limits, resource measurements, expected exits,
faults and independent witnesses. Require capacity including concurrent peaks,
offline replay of the actual controller, independent review and all applicable
owner gates. Unresolved writer custody and the
[retained-controller holds](../milestones/M2a/B1-retained/README.md) block
execution even with consent. Never retry denied observations.

### Packet 1 — installation only

On a clean patched guest, reject altered, unsigned or substituted packages
before mutation. Resolve the sealed local set offline and install the verified
packages. Compare [all assets and modes](../../packaging/openbsd/PLIST),
account, jail, native package records, ABI and `haproxy -vv` against the pins.
Check the installed helper still refuses a status request with 77. Require
that installation enables no service, opens no listener, creates no key,
initializes no instance and leaves operator input unchanged.
Stop here. Do not provision a certificate, enable rc or start the supervisor.

### Packet 2 — service and traffic

Require packet 1 evidence and repeat package admission against the exact
approved service build. A changed executable needs fresh review and package
verification. Never bypass exit 77. Without an approved entry this packet
cannot run. Use only supplied synthetic certificates valid for the test clock,
one `inspection=none` route for `edge.test` on `127.0.0.1:443` and an independent
TLS origin `origin.test` on `127.0.0.1:8443`. Fix all names locally.

| Case | Required observation |
| --- | --- |
| Setup and ownership | Initialize once, protect [instance inputs](../../packaging/openbsd/README.md), refuse conflicting permissions, wrong key, invalid trust, unsupported inspection and repeated initialization without overwriting state. Commission once, read back only Vectivium enabled, disconnect the terminal and prove the privilege contract before traffic. |
| Control | Reject non-root and malformed requests. Repeated STATUS must have no side effects. Repeated STOP during retirement must cancel only once without extending the deadline. Distinguish STATUS ownership, HEALTH and actual readiness. Prove audit delivery and failure reporting without request data, credentials or raw diagnostics. |
| Positive traffic | Force HTTP/1.1 and h2 separately. Require the corresponding client ALPN and protocol, verified frontend identity, matching unique response and independent origin receipt with SNI `origin.test`, verified backend TLS and HTTP/1.1. Silent h2 fallback fails. |
| Negative traffic | Missing or duplicate Host gets 400, unknown host gets 404. Test wrong SAN and untrusted issuer independently on each leg. Require specific TLS failure evidence, no forwarded application request and no insecure retry. A generic 503 alone proves nothing. Distinguish health probes from requests. |
| Lifecycle | Exercise one clean stop, start and restart. Witness original child exit, durable state, socket retirement and lock release before replacement. Check unchanged generation and certificate fingerprints, rerun both positive probes and finish stopped. Test destructive fault cases only in separately isolated approved states. |

### Subsequent lifecycle evidence

Separate approval is required for a reboot, signed upgrade, removal and restore
trial. Prove automatic startup after clean commissioning, preservation of
configuration, keys and history across each transition, and refusal on
ambiguous state. Repeat the independent client and origin checks. Require a
reviewed non-suite operator walkthrough. The current HTTP/1.1 upstream leaves
backend h2 open. These observations alone cannot pass [G01–G12](../ACCEPTANCE.md).

On success, failure, interruption or timeout, stop new work and use only
retained original-child authority. Record waits, stream closure, resource use,
remaining writers, retained paths and all unknowns. Never signal by sampled PID,
hash a writable image before quiescence, erase evidence or retry a failed run.
Keep a small redacted receipt tied to exact sources, inputs and actual results.
Report containment separately from product behavior. No disposal is authorized.
