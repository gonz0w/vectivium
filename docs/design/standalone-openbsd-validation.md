# Standalone validation on OpenBSD 8.0 amd64

This is a proposed qualification sequence for [installation and service](https://github.com/gonz0w/vectivium/issues/22)
and the [standalone walkthrough](https://github.com/gonz0w/vectivium/issues/29).
The source examined was `e26315945ece3dae920baf3cc1d5d82618278e7c`.
The helper exits 77. No executable package, installed system or working proxy
has been verified. Keep the [execution limits](../AUTHORITY.md) in force.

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
The SHA256 values are base64 as published. No archive bytes were fetched.

| Archive | SHA256 | Release port and expected non-base dependency |
| --- | --- | --- |
| `haproxy-3.2.25.tgz` | `m9Vv6TgTe1iSfz6IV/GcQmK8+fqdMMonuLGB3zvg69w=` | [net/haproxy 1.141](https://cvsweb.openbsd.org/checkout/ports/net/haproxy/Makefile?rev=1.141) uses PCRE2 |
| `pcre2-10.48.tgz` | `bxhhwjTpea8dSIbKXaK6lmFybba5xFckmbS3+ShmHGc=` | [devel/pcre2 1.23](https://cvsweb.openbsd.org/checkout/ports/devel/pcre2/Makefile?rev=1.23) uses libbz2 |
| `bzip2-1.0.8p0.tgz` | `P1zfzL6xkFSTqE3iNhIIj9JY/CzRPQMc5dFpyfjHjHc=` | [archivers/bzip2 1.80](https://cvsweb.openbsd.org/checkout/ports/archivers/bzip2/Makefile?rev=1.80) uses base libc |

For comparison, the SHA256 digests of the two index files in hex were
`d82dde1f701d1fddfd1fd57e497f78cca6b1f3cb2cfadcd863ce46a359dbebea`
(release) and `419042790a6c5dec9e384f4e374c379c34ba0ad41b6e4e316b58a024d7eba036`
(stable). Index matches alone cannot authenticate packages. Before adoption,
check the actual signing chain against trusted `openbsd-80-pkg.pub`, signed
contents, file digests, architecture, dependencies, install actions and library
requirements. Compare the binary's imports against installed libraries, including
base libssl/libcrypto and both PCRE2 libraries. Preserve license and advisory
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
The release index lists `go-1.27.1.tgz`. Resolve the difference from the
[1.27.0 development pin](../../TESTING.md) before freezing the builder.
Keep Go off the service image. Freeze an independent test client, origin,
observer, versions and hashes separately. A possible client is stable
`curl-8.24.0.tgz` with HTTP/2 support to be demonstrated. Its complete signed
closure is still open. Neither build nor test packages enter the runtime set.

## Service privilege contract proposed for review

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

Two corrections block service testing. First, the [renderer](../../internal/plan/standalone_source.go)
omits all three [HAProxy global directives](https://docs.haproxy.org/3.2/configuration.html).
Add failing source cases for omitted or altered directives, account and jail
conflicts, and reject validation warnings. A successful config check cannot
prove a live privilege drop. Specify how the native observer establishes each
property before requesting a service run. Mark anything unobservable unknown.

Second, the [rc script](../../packaging/openbsd/vectivium.rc) needs
`rc_usercheck=NO` for its privileged check per [rc.subr(8)](https://man.openbsd.org/OpenBSD-8.0/rc.subr.8).
In [8.0 rc.subr 1.168](https://cvsweb.openbsd.org/checkout/src/etc/rc.d/rc.subr?rev=1.168),
stock stop can exit successfully on a failed check and send pattern-based
TERM/KILL on timeout despite a custom stop function. Restart chains stop and
start. Dispatch stop and restart explicitly through authenticated control.
Test unreachable, retiring, late and stale endpoints. None may trigger a
pattern signal, false success or new start. Require terminal history, endpoint
absence and writer-lock acquisition within the existing eight-second STOP
window. Keep reload refused and preserve all [commissioning bounds](standalone-commission-source.md).

## Decisions and order of work

1. **Source decision.** Accept or amend the privilege contract above for
   source corrections and independent review. Keep public refusal, disabled
   stock HAProxy and supplied per-instance certificates. No activation follows.
2. **Separate acquisition decision.** Permit one static inspection of only
   the three release archives in the table. From the repository root, first
   verify ownership and [storage capacity](../engineering/storage.md).
   Require a fresh exclusive 0700 `.tools/pr27-openbsd80-amd64` and retained
   0600 files, no symlink traversal or reuse. Allow one HTTPS GET per named
   archive from `cdn.openbsd.org`, no redirects or retries, 16 MiB combined
   download, 128 MiB combined decompressed stream, ten minutes total.
   Hash before bounded streaming inspection of signature blocks, packing lists,
   file hashes and ELF metadata. Never unpack to disk, follow archive links,
   run package code, install, change trust or delete anything.
   Retain partial results and stop on any error or limit. Report the trust
   checks actually possible with existing tools. Missing proof stays open.
3. **Later decisions.** Resolve builder provenance, private package signing
   and lab-only entry authority. Approve exact media, patches, tools and
   synthetic material separately before acquisition or creation. Review each
   native packet below before requesting its own one-use human approval.
   No existing fixture, historical packet or prior approval can serve as one.

## Isolated native validation, all cases pending

Use a newly qualified worker and retained controller. One fresh OpenBSD 8.0
amd64 guest per separately approved packet. Use QEMU TCG for functional
observations only. Provide isolation independently of the emulator and make
no hardware performance claim. No NIC, forwarding, host mounts, shared folders, agents,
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
