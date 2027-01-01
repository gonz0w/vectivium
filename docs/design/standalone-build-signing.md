# Standalone build, signing and worker qualification

The target is one private `vectivium-0.0.0.tgz` for **installation only** on
OpenBSD 8.0 amd64. The supervisor must still exit 77. Start with the
[dedicated worker plan](standalone-worker-qualification.md).
No qualified builder, private package signer or native build is available
yet. The procedures below do not authorize execution.

## Dedicated worker for functional and final qualification

The [current decision](../AUTHORITY.md#standalone-functional-planning-on-the-dedicated-worker)
selects the [Debian 13 KVM/q35 design](standalone-worker-qualification.md)
for functional planning and final qualification. Identify a machine and its
custodian before host preparation. Request separate approval for
the first non-product boot. Later functional cases and final qualification
need their own prerequisites and approvals.

For this work, use dedicated amd64 hardware with a supported
machine type. One job at a time. Require an external coordinator and a fresh
OpenBSD guest per attempt. Do not register a CI agent, use the shared Mac,
attach a home directory or fall back to [software emulation](https://www.qemu.org/docs/master/system/security.html).
A single-purpose offline worker needs no GitHub account. The coordinator
retrieves and verifies the exact reviewed tree. The guest receives sealed
inputs on read-only media and never fetches source.

**Before requesting a guest run**, identify the machine, owner, host
OS, hypervisor and accelerator, firmware, loader dependencies, immutable media,
controller, observer and enforced host limits. Bind hashes, reviewed launch
arguments, evidence locations, capacity reservation and cancellation owner.
Require a clean custody history for that machine and independent proof that
it shares no writers, mounts, reservations or fixture state with the held
environment. This does not clear the [old custody hold](../milestones/M2a/B1-retained/README.md).

The frozen B1 controller cannot be dispatched here. A new retained controller
must cover assembly, one-use admission, direct-child ownership, bounded streams,
terminal observations and exclusive receipts together. Review and replay its
exact source in an admitted boundary before asking to start a guest. The
[runner assessment](../evidence/standalone-build-2026-12-13.md) records why
this prerequisite remains open.

### Qualification cases and independent observations

Start with trusted, non-product probes only. Bind each case to a separately
reviewed attempt or existing independent equivalent evidence. The guest may
report observations. Only the external verifier can accept them. Each trial
uses the [one-guest budget](standalone-openbsd-validation.md#isolated-native-validation-all-cases-pending).
Measure host memory, CPU, processes, descriptors, storage and simultaneous
demand separately. A guest RAM setting cannot establish the host limit.

| Case | Pass condition |
| --- | --- |
| Admission | Changed source, verifier, policy, expiry, stale lease, duplicate run ID or occupied output name refuses before guest creation. An existing reservation cannot be reclaimed by timeout. |
| Boot and separation | Host observation confirms amd64 hardware acceleration, a fresh private guest disk, no NIC, forwards, shared folders, agent sockets or inherited credentials. The guest sees only approved devices. A read-only input write fails. Outside-path and network canaries fail without contacting a live endpoint. |
| Resource enforcement | Safe bounded probes encounter each configured limit. Host counters and elapsed time stay within the reviewed caps including the closure reserve. Missing high-water evidence fails qualification. |
| Exit and cancellation | Exercise normal exit, cancellation, timeout, and a child exiting with an open capture stream. Only the original unreaped child can be signaled. Retire that authority before the one consuming wait. Require status, stream EOF and close receipts within the original clock. |
| Interruption | A controller interruption, uncertain close, unresolved writer, stale observation or partial receipt blocks reuse and dependent work. No sampled-PID or group signal, renewed clock, second launch or deletion. |
| Retention | Independently reconcile all owned processes, writers, descriptors, allocations and retained paths. Hash only newly owned, proven quiescent outputs. Publish exclusive final receipts. Keep failed evidence and uncertainty. Do not claim global handle absence. |

No product build may depend on a qualification result until the owner and
independent reviewer accept the current observations against the [pinned
worker contract](https://github.com/gonz0w/suite-standards/blob/331e2c22027b3da414b7abfa9d2f4ef08925b883/docs/ci-architecture.md).
A changed host, tool, policy or controller invalidates dependent evidence.

## Prepare trusted build inputs

The coordinator must verify the signed source, author sign-off, base, head,
tree and package recipe against the reviewed PR. Reject drift or extra files.
Record each input's origin, license, advisory disposition and digest outside
the worker. Verify the [base, patches and runtime set](standalone-openbsd-validation.md)
using independently trusted OpenBSD keys. Include only the reviewed local
package records and installed dependency closure needed by `pkg_create`.

The release index offered Go 1.27.1 with no replacement in the observed
8.0 stable index. [Subsequent Go releases](https://go.dev/doc/devel/release)
include security fixes in TLS, X.509, HTTP and JSON. The proposed build-only
input is the [Go project archive](https://go.dev/dl/)
`go1.27.5.openbsd-amd64.tar.gz`, 70,170,538 bytes, published SHA256
`5232f04604393d07e1935d9cfc4a501e01b24cf622a01a200e3e768714859d30`.
This is a metadata pin. Obtain owner approval for the compiler source and
exact acquisition before downloading. Authenticate the actual archive and
review its extracted tree before making it available as `/inputs/go`.
Never install Go on the service image. The local development pin stays 1.27.0.

Populate read-only `/inputs/xsys` with exactly the four regular files in
[xsys.SHA256](../../packaging/openbsd/xsys.SHA256). The hashes identify
the checked local representation. Independently verify the module and
go.mod identities against [go.sum](../../go.sum) before admission.
A different proxy representation needs a reviewed change. Do not accept a
worker-generated ziphash or rely on [go mod verify](https://go.dev/ref/mod#go-mod-verify)
alone for provenance.

## Build without signing authority

Require a qualified execution boundary and separate build approval. Never
run this recipe directly in a TCG guest on the Mac. The required dedicated
build and final qualification evidence remains separate from a first boot.
Mount the admitted source at `/src`
read-only. Provide an empty private `/build` owned by the unprivileged builder.
No signer material, network, package fetch, repository credentials, site keys
or persistent build cache. From `/src/packaging/openbsd` use only the fixed
[recipe](../../packaging/openbsd/Makefile) with no variable overrides.

```sh
/usr/bin/env -i PATH=/bin:/usr/bin:/usr/sbin:/sbin LC_ALL=C TZ=UTC /usr/bin/make source-package
```

Require a fresh `/build/.source-package`, exact compiler version, successful
input checks and one output `unsigned/vectivium-0.0.0.tgz`. Repeat on a
second separately admitted clean build before signing. The external verifier
must compare both binaries byte for byte, verify Go build metadata and inspect
both packages without executing them. Compare the normalized payload and
packing list even if timestamps change the archive digest. Preserve both
archive hashes and choose one exact reviewed unsigned digest.

Check name, amd64, `local/vectivium`, exact HAProxy dependency, actual
shared libraries, [four assets and directory modes](../../packaging/openbsd/PLIST),
owner/group, script and profile hashes. Reject duplicates, unexpected paths,
links, hooks, credentials, configuration, state or an unapproved action.
A successful [pkg_create](https://man.openbsd.org/OpenBSD-8.0/pkg_create.1)
exit alone is insufficient. Keep the builder away from the signer.

## Sign and verify outside the builder

The proposed signer is a separate owner-controlled OpenBSD environment with
a dedicated, passphrase-protected signify package key. The owner controls
the private key and supplies an independently verified public fingerprint.
Neither this project nor the worker needs the secret. Do not use the Git
identity, OpenBSD release keys or a maintenance manifest key. Provisioning
or using a key and importing trust each require explicit approval.

After approval, the signer rechecks the chosen digest from the coordinator
against exactly one regular package in the sealed local `/unsigned` directory.
Require a fresh, private, empty `/signed` directory under exclusive custody.
The [signing tool](https://man.openbsd.org/OpenBSD-8.0/pkg_sign.1) signs an
entire source directory with `-S` and can replace an existing destination.
From the signer’s private working directory the proposed invocation is

```sh
/usr/sbin/pkg_sign -s signify2 -s /keys/vectivium-lab-pkg.sec -j 1 -S /unsigned -o /signed
```

Require one new `/signed/vectivium-0.0.0.tgz`. The independent verifier
gets the pinned public key and signed archive only. From its private
working directory, check the full compressed stream with [signify](https://man.openbsd.org/OpenBSD-8.0/signify.1).

```sh
/usr/bin/signify -Vz -p /trusted/vectivium-lab-pkg.pub -x /signed/vectivium-0.0.0.tgz -m /dev/null
```

Require success, recompute the signed SHA256 and compare the compressed
payload after the signature header and every package entry with the chosen
unsigned input. Reject unsigned, modified, wrong-key and differently signed
substitutions. Bind the signer fingerprint, both digests, source, build
receipts, closure and review in an independent record. Never trust a package
merely because some installed key accepts it.

Only the separately approved installation guest may receive
`/etc/signify/vectivium-lab-pkg.pub`. This expands trust for packages in
that guest, beyond a single package name. Keep the host trust store unchanged.
Pin each of the three dependencies to the official signer and the product to
the private signer. Require an offline-only `PKG_PATH` and ordinary
[pkg_add](https://man.openbsd.org/OpenBSD-8.0/pkg_add.1) verification.
Forbid `TRUSTED_PKG_PATH`, unsigned exceptions and remote fallback.
Stop at [installation evidence](standalone-openbsd-validation.md#packet-1--installation-only).
Service testing and activation remain separate decisions.

At any failure, stop the affected step, retain all inputs, partial outputs
and redacted receipts, and record the last verified identity. Never sign
another candidate, retry an uncertain effect or discard retained evidence.
