# Dedicated amd64 worker for standalone validation

Use the [same worker design for functional tests and final qualification](../AUTHORITY.md#standalone-functional-planning-on-the-dedicated-worker).
Plan for one OpenBSD 8.0 amd64 guest on bare-metal Debian 13 amd64 with
Linux KVM and QEMU q35. No machine has been nominated. Start with the
[owner inventory](#before-provisioning) from existing records only.

1. Qualify the worker. The first KVM trial stops at the installer prompt.
   Complete the remaining isolation, resource and failure cases separately.
2. After worker acceptance, request the [build and signing steps](standalone-build-signing.md)
   and then the [installation and service tests](standalone-openbsd-validation.md#isolated-native-validation-all-cases-pending)
   under their own approvals.
3. For final qualification, account for every required case against the
   exact source, packages and worker profile. A functional pass alone
   cannot establish release readiness.

## Which machine to use

Prefer an existing, exclusively assigned workstation with documented custody.
These are planning estimates for one guest. Native resource use remains
unmeasured.

| Component | Minimum to evaluate | Approved reference configuration |
| --- | --- | --- |
| CPU | 4 physical x86-64 cores, NX, Intel VT-x with EPT or AMD-V with NPT enabled in firmware | 8 physical cores on a platform receiving firmware and microcode fixes |
| Memory | 16 GiB physical | 32 GiB, ECC if supported |
| Local storage | 256 GB dedicated SSD with enforceable allocation limits | 1 TB NVMe for retained attempts, with separate capacity for the host OS |
| Access | Local console and an offline way to transfer verified inputs and redacted results | Dedicated console, physically disconnected networking during work |

The extra cores and memory leave room for the host, observer and closure
work. Retention drives disk size. No discrete GPU or device passthrough is
needed. Exclude nested virtualization, shared lab machines and any host with
unknown prior workloads, shared storage or unresolved writers.

Use a minimal, security-updated [Debian 13 installation](https://www.debian.org/releases/trixie/).
Debian supplies [qemu-system-x86](https://packages.debian.org/trixie/qemu-system-x86)
with KVM support. Run one foreground `qemu-system-x86_64` child directly so
the controller can retain its wait and signal rights. Use a supported,
versioned `pc-q35-*` machine and KVM alone. [QEMU's security guidance](https://www.qemu.org/docs/master/system/security.html)
covers q35 with hardware acceleration. The [Debian manual](https://manpages.debian.org/trixie/qemu-system-x86/qemu-system-x86_64.1.en.html)
describes accelerator fallback. Refuse if KVM fails. Pin the exact machine
version, CPU model and firmware only after inventory. Exclude CI agents,
management daemons and the shared Mac from this qualification run.

## Before provisioning

Start from existing records only. Send the coordinator a short inventory.
Mark unknowns explicitly. Omit addresses, serial numbers, logins and keys.

| Owner input | What to include |
| --- | --- |
| Host and people | Machine alias or proposed model, custodian, who can cancel work, exclusive-use history and other workloads |
| Hardware | CPU model and core count, virtualization support if known, RAM, local disk capacity and any shared storage |
| Preservation | Current OS or bare hardware, which disk is available, existing data or boot entries to preserve, recovery method |
| Access | Local console operator, way to disconnect networking and proposed offline transfer of inputs and redacted results |

If no machine is available, record that and stop host preparation. A
nomination grants no access. Ask separately for a bounded read-only
inspection if records are insufficient. If the host already runs Debian 13,
assess it before proposing changes. Never assume a disk can be erased.

The coordinator prepares the following requests for Cam as needed. Keep
procurement separate. Resolve unknown targets, custody and preservation
requirements before proposing writes.

1. **Acquire inputs.** Identify each source and permitted mirror, exact
   version, expected digest, trusted verification key, destination, byte
   limit, peak space, deadline and retention. Review the [media candidates](../evidence/standalone-worker-media-2026-12-13.md).
   Account for host installation media and offline packages separately from
   the guest budget. Defer guest media until its own acquisition approval.
2. **Provision one host.** Bind the machine and exact target disk privately.
   List permitted writes, partition and boot changes, downtime, reboots,
   package versions, firmware, accounts, privileges, confinement and
   networking effects. Specify who performs each action and how to recover
   without touching protected data. Require explicit approval for any
   destructive operation. Stop on a mismatch or uncertain effect.
3. **Check the result.** Compare actual boot, disk layout, installed
   versions, isolation and remaining space with the approved request.
   Preserve redacted evidence and discrepancies. Stop before launching
   QEMU. No host operation grants a guest run.

## What the owner reviews before a guest

1. **Establish custody and capacity (R2).** On the authorized host, have an
   independent observer reconcile the physical inventory, boot identity,
   firmware settings, active work, reservations, mounts, writers and open
   descriptors for the proposed run roots. Verify separation from the
   [held fixtures](../milestones/M2a/B1-retained/README.md). Require an
   exclusive reservation and check simultaneous demand with the coordinator.
   No expired lease, empty process sample or owner consent can resolve a
   custody gap. Leave denied observations alone.
2. **Review and replay the controller (R1).** In an admitted boundary, replay
   the exact new assembly, admission, execution, observation and receipt
   code with trusted offline probes. Require separate source review. Cover
   every [qualification case](standalone-build-signing.md#qualification-cases-and-independent-observations),
   including changed seals, duplicate admission, stale leases, occupied
   outputs, retained stream writers, interruption and incomplete receipts.
   Record which properties still require real host or guest observation.
   The frozen deletion-based controller is ineligible.
3. **Seal one attempt (R3).** The external coordinator binds the run ID,
   expiry, host and boot identity, exact base/head/tree, standards and
   verifier revisions, commands, expected exits, clocks, people, paths and
   budgets. Include verified Debian package provenance and advisory review,
   kernel, microcode, KVM modules, QEMU, loader, libraries, firmware,
   confinement policy, controller, observer and media identities and hashes.
   Record generated hashes only after authorized preparation. Independently
   review the complete packet and its failure handling. Any missing value
   blocks submission.
4. **Request one-use approval (R4).** Present the sealed packet and evidence
   to Cam before one non-product boot. Require the exact authorized identity
   at admission. A design approval cannot authorize a run.

### Host controls and space

Run QEMU unprivileged with a reviewed host confinement profile, a clean
environment and an explicit descriptor and device list. Restrict access to
KVM, verified read-only dependencies and media, one new private raw disk
and private controller channels. Keep policy, receipts, other attempts,
homes, credentials and agent sockets inaccessible. Disable default devices
and user configuration. Require no NIC, forwarding, host listener, remote
display, share, guest agent or network access. Use a private inherited
monitor channel under controller custody. Keep the observer outside the
guest and independent of QEMU's ability to write evidence.

Propose [cgroup v2](https://docs.kernel.org/admin-guide/cgroup-v2.html)
limits for QEMU of two CPU equivalents, 4 GiB memory, zero swap and 64 tasks.
Separately cap open descriptors at 256 per process with `RLIMIT_NOFILE`.
Verify effective limits before launch.
Bind separate controller and observer limits and reserve their closure
resources outside the guest workload. Measure CPU time, throttling,
memory and task peaks, limit events, descriptor use and storage high-water
marks independently. Verify available counters on the pinned kernel.
Refuse missing coverage. An out-of-memory kill or lost observer fails the run.

Keep the [guest and time limits](standalone-openbsd-validation.md#isolated-native-validation-all-cases-pending)
unchanged. One full attempt reserves 8 GiB disk + 1 GiB work including
input staging + 64 MiB evidence = **9,730,785,280 bytes** before filesystem
overhead. Ten retained attempts at that ceiling consume 90.625 GiB.
Reserve host overhead, concurrent demand and the [free-space margin](../engineering/storage.md)
on each filesystem. Review explicit output and peak budgets for the actual
destination. Enforce the separate caps, including 8 MiB serial and 4 MiB
observer within evidence. Count copies, caches and temporary allocations.
Never credit deletion, sparse space savings or a later drop in usage.
If inputs or measurements do not fit, stop and replan.

## First KVM trial and acceptance

Use one fresh guest with one vCPU and 1 GiB RAM. Propose the official
OpenBSD 8.0 amd64 [cd80.iso](https://www.openbsd.org/faq/faq4.html)
without file sets. Verify its signed checksum with the independently trusted
[release key](https://www.openbsd.org/80.html) outside the worker. Seal the
exact read-only attachment and [serial console](https://www.openbsd.org/faq/faq7.html)
selection and capture steps before requesting the trial. Do not assume the
loader defaults to serial. No install, product payload, service or key.

| Observation | Required evidence |
| --- | --- |
| Before guest execution | Start paused. Check actual process identity, confinement, limits, devices, mounts, descriptor allowlist and disk bindings. Require [query-kvm](https://www.qemu.org/docs/master/interop/qemu-qmp-ref.html) to report both present and enabled, corroborated by host KVM descriptors. Refuse to resume on mismatch. |
| During boot | Match the expected amd64 RAMDISK banner and installer prompt on bounded serial capture. Compare guest device observations with the host inventory. Confirm no network path, read-only media and only the approved writable disk. Stop at the installer without starting installation. |
| At exit | Begin closure by minute 45. Within the original 60 minutes require direct-child status, stream EOF, close outcomes, independent writer and allocation reconciliation and exclusive retained receipts. Retire signal rights before exactly one consuming wait. |

A clean boot proves only that case. Require separately reviewed evidence for
negative isolation probes, enforced resource limits, cancellation, timeout
and fault handling. Use inert canaries and bounded probes with no live
endpoint. Each additional guest requires a fresh packet and approval.
No automatic retry, sampled-PID or group signal, overwrite or deletion.
On any failure retain partial results and block reuse. Hash only newly owned
outputs after proving writer quiescence. Report the scope of observations
without claiming global handle absence.

The external verifier checks the sealed inputs, actual observations and
retained inventory against the [worker contract](https://github.com/gonz0w/suite-standards/blob/331e2c22027b3da414b7abfa9d2f4ef08925b883/docs/ci-architecture.md).
Record pass, fail or unknown per case. Every case must pass for this exact
profile with independent review and owner acceptance. Drift invalidates affected
evidence. Qualification grants no build, package signing, installation or
product test authority. Those [later steps](standalone-build-signing.md#prepare-trusted-build-inputs)
remain separately gated.
