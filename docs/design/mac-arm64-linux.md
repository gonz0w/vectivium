# ARM64 Linux trial on the Mac

**On hold.** Functional planning moved to the [dedicated amd64 worker](standalone-worker-qualification.md).
This proposal remains for reference only.

The first proposed attempt boots
one offline Debian 13 arm64 guest and shuts it down. Its purpose is to
test the Linux controls with a small trusted workload. It contains no x86
emulator, OpenBSD media, installer or Vectivium payload.

The [Mac check](../evidence/mac-host-qualification-2026-12-15.md) found two
gaps. The tested address-space limit could not enforce the required memory
bound. Polling missed a descriptor peak of 64. Linux can constrain a later
emulator inside the guest. It cannot constrain or observe the Mac process
hosting that guest. **Resolve both host gaps before the first boot.**

## Proposed layout

| Location | Runs here | Who verifies it |
| --- | --- | --- |
| ARM64 Mac | One unprivileged foreground `qemu-system-aarch64` with Apple Hypervisor Framework (HVF) only, versioned `virt-11.1`, host CPU, two vCPUs and 3 GiB guest RAM | A Mac guardian owns the direct child. An independent host observer checks its identity, limits, devices and lifetime usage. |
| Outer Linux guest | Debian 13 arm64 kernel and a sealed, minimal in-memory filesystem. A trusted supervisor and observer run outside a fresh workload control group. | The Linux observer retains the workload measurements and exports them to the Mac before shutdown. Only the external verifier can accept a result. |
| Later trial only | One unprivileged Linux arm64 build of `qemu-system-x86_64` using software emulation (TCG) for one diskless OpenBSD 8.0 amd64 guest | The Linux guardian owns this child. The Mac guardian still owns only the outer process. |

This uses the [versioned Arm virtual board](https://www.qemu.org/docs/master/system/arm/virt.html)
and [HVF accelerator](https://www.qemu.org/docs/master/system/introduction.html).
The inner emulator needs no nested hardware virtualization. [QEMU's security policy](https://www.qemu.org/docs/master/system/security.html)
excludes TCG from its isolation guarantees. Treat both initial trials as
trusted platform work only. Neither qualifies candidate execution or
replaces [dedicated amd64 qualification](standalone-worker-qualification.md).

On 2026-12-15 the Mac reported `kern.hv_support=1`. The installed arm64
QEMU 11.1.1 binary was 31,500,032 bytes with SHA256
`45d74da57beb9be259ca3d6996e5c70d4ab14326ea59c3db3e80308859d91a3e`.
Static inspection found the [hypervisor entitlement](https://developer.apple.com/documentation/bundleresources/entitlements/com.apple.security.hypervisor)
and the string `virt-11.1-machine`. Local signature verification passed.
These observations establish neither publisher provenance nor a working
accelerator. Recheck the actual executable, dependency closure, selected
machine and accelerator before allowing guest work. Refuse any fallback.

## Before requesting a boot

1. **Prove Mac containment first.** Require a reviewed, enforceable ceiling
   on the outer process including guest backing and host overhead. Test a
   scaled bound on a trusted non-VM child. Require independent lifetime
   evidence through exit. Repeat the short descriptor burst that defeated
   polling. Require the actual peak including inherited descriptors.
   Use a kernel high-water counter or complete event record. Reject gaps,
   dropped events and counters that reset. A matching independently
   observed descriptor count and proven lifetime ceiling may also establish
   the exact peak for that same uninterrupted process. Preserve evidence
   for both bounds. Do not add descriptors to QEMU to manufacture a peak.
   The [non-VM check](../evidence/mac-limits-2026-12-16.md) established this
   result for its own child only. Polling missed a later unsignaled burst.
   Demonstrate denial of helper processes, unintended writes and network
   access. The child received `KERN_NO_ACCESS` for its physical-memory
   limit request. A virtual-growth limit did not prevent resident growth
   from previously mapped pages. No suitable Mac memory limiter or complete
   descriptor recorder has been qualified. Keep Mac admission closed and
   return the host choice to Cam.
2. **Qualify custody.** Independently review and rehearse the exact
   guardian, observer, channels and final verifier. Bind the host boot,
   reviewed source base, head and tree, private parent identity, packet
   digest, owner and one-use claim outside the workload. Reject duplicate
   claims, stale observations, an occupied path or unaccounted writers.
   A single guardian must retain the child from birth through one consuming
   wait. Its timer and latched cancellation must survive a blocked controller,
   stalled collector or failed handoff. Prove those paths with benign
   non-VM cases. The [direct-TCG controller](mac-boot-controller.md) has
   no production adapter for this design. Require separate trust review of
   every probe and verifier. Unreviewed candidate code stays outside both
   trials.
3. **Seek separate input approval.** Give Cam a fixed manifest, sources,
   trust anchors, verification tools, builder, exact paths, transfer and
   allocation ceilings, expiry and retention terms. Request permission
   to acquire the named Debian files and assemble the boot payload. No
   installation on the Mac. Verify the sealed result before requesting
   execution. Any new tools, trust changes or privileges need explicit
   review and authority.
4. **Request one Linux-only attempt.** Submit the independently reviewed
   payload hashes, exact launch arguments and devices, guest operations,
   evidence paths, limits, failure actions and expected exits. Cam must
   confirm the [quiet window](standalone-openbsd-validation.md#before-requesting-a-mac-run)
   with start, end, time zone and cancellation owner, and approve that
   single start including the bounded direct-child stop below. Recheck
   actual competing workloads, reservations and capacity before admission
   and throughout. Never stop another owner's work.

## Boot inputs and channels

Select the [Debian 13 arm64](https://www.debian.org/releases/trixie/arm64/)
[concrete kernel package](https://packages.debian.org/trixie/arm64/linux-image-arm64)
behind the metapackage. Pin the exact kernel ABI, configuration, modules,
tools and libraries. Verify the signed archive metadata, freshness, index
digests and each package digest using an independently trusted Debian
archive keyring and the [APT trust chain](https://manpages.debian.org/trixie/apt/apt-secure.8.en.html).
Do not select a moving version at launch.

Use [direct kernel boot](https://www.qemu.org/docs/master/system/linuxboot.html)
with an uncompressed [arm64 Image](https://docs.kernel.org/arch/arm64/booting.html)
and a separate [initramfs](https://docs.kernel.org/filesystems/ramfs-rootfs-initramfs.html).
The custom archive is a new artifact. Review its builder, extraction and
decompression steps, complete file list, modes, owners, hashes, fixed
`/init`, probe source and command line. Independently compare the unpacked
contents to the manifest. Pin the device tree generation and check the
resulting hardware inventory. Require the needed console and cgroup support
in the kernel or matched modules.

Start paused. Allow only board essentials, the reviewed PL011 serial
console (`ttyAMA0`) and one dedicated, bounded guest evidence channel
over virtio serial. Keep the private QEMU control channel (QMP) separate
from both and from diagnostics. Use inherited endpoints with no listeners.
Require a fresh run challenge, ordered records and a final digest on the
evidence channel. The workload must have no access to that channel.
Console text alone cannot prove a result. Verify the negotiated QMP
session, paused state, arguments, CPU, memory, device and descriptor lists
before resume. No disk, default peripherals, network adapter, forwarding,
host share, agent, home access, credential, interactive shell or reboot.
The outer supervisor alone may initialize guest-local control groups,
mount the specified kernel filesystems and drop the probe's privileges.

## One shared budget

These are proposed ceilings for one attempt, including preparation and
shutdown. They grant no reservation. The later two-guest proposal fits
inside the same Mac envelope or requires a new decision.

| Scope | Proposed limit |
| --- | --- |
| Mac reservation | Four CPU slots and 8 GiB. Reserve two slots for guest CPUs, one for emulator overhead and one for supervision. Allow 4 GiB for the complete QEMU process, 2 GiB for guardian and observer together and 2 GiB for headroom. |
| Outer QEMU | One process, 64 descriptors, 2,400 CPU seconds, zero core and regular-file output. The 3 GiB guest leaves at most 1 GiB within the process budget for other charges. Verify each independently. |
| Linux RAM | At most 2 GiB for the later workload. Reserve at least 1 GiB for kernel, decompressed inputs, temporary files, observer and shutdown. Check transient boot demand separately. Disable swap. |
| Linux-only test workload | One unprivileged probe, 64 MiB memory limit, eight tasks, 32 descriptors and five CPU seconds. No inner VM. |
| Later inner QEMU | One process, at most 64 tasks including threads, 64 descriptors and 1,200 CPU seconds inside the outer budget. One vCPU and 1 GiB of guest RAM inside the Linux workload allocation. |
| Storage | 1 GiB total work including all input copies and staging, plus 64 MiB retained evidence. Shared sublimits of 8 MiB serial, 4 MiB observer and 1 MiB diagnostics across both layers. No writable guest disk. |
| Time | One continuous Mac clock including sleep. Stop work at 45 minutes and reserve the final 15 minutes for closure within 60 minutes total. An earlier approval expiry shortens work. |

Count nested allocations once at their enclosing layer. Measure each
layer separately. Bind per-process supervisor budgets and prove their
combined maximum before approval. Apply [storage preflight](../engineering/storage.md)
on every affected volume, including builder scratch, concurrent demand
and filesystem overhead. The work and evidence caps total 1,140,850,688
bytes before overhead. Record locations, ownership and retention in the
owning issue before substantial output. Keep partial files and spent
claims. Never count future deletion as free space.

## Linux controls and acceptance

Use a fresh [cgroup v2](https://docs.kernel.org/6.12/admin-guide/cgroup-v2.html)
leaf. Install and verify the limits before the workload can execute.
Keep the guardian and collector outside the leaf. Deny workload access
to control files, movement between groups and creation of helper processes.

- Set `memory.max` for the stage and `memory.swap.max=0`. Preserve
  `memory.peak`, `memory.events` and swap readings through exit without
  resets. The kernel permits transient overage. Demonstrate bounded
  behavior within the enclosing budget. Fail any observed excess or
  unexpected limit event.
- Use `cpu.max=100000 100000` for one CPU equivalent. Record `cpu.stat`
  and enforce cumulative CPU time separately. Check `pids.max`,
  `pids.peak` and `pids.events`. Threads count toward the task limit.
  A separate control must deny new processes while permitting approved
  emulator threads.
- Apply [descriptor and CPU limits](https://man7.org/linux/man-pages/man2/getrlimit.2.html)
  before execution. Independently verify descriptor peaks here too.
  Neither a descriptor ceiling nor the task counter measures that peak.

For the Linux-only trial, specify two bounded checks in the signed packet.
Require the kernel counters below on the exact selected build. If a check
cannot be bounded or distinguished from background activity, redesign it
before launch.

1. **Memory pressure.** With at most 12 MiB baseline charge, touch 40 MiB
   of private anonymous pages, mark them [reclaimable with MADV_FREE](https://man7.org/linux/man-pages/man2/madvise.2.html)
   and leave them untouched. Touch at most 32 MiB of new pages in small
   steps. The combined request would exceed 64 MiB without reclamation.
   Require a rise in the leaf's `memory.events` max counter and
   `memory.stat` pglazyfreed counter, with no excess peak, swap, OOM or
   kill. Early reclamation without a max event leaves enforcement unproven.
   Stop at the bound even if the expected event never occurs.
2. **CPU pressure.** Use two runnable threads inside the eight-task limit.
   Set a two-second soft CPU limit below the five-second hard limit.
   Require increased `nr_throttled` and `throttled_usec`, the expected
   `SIGXCPU` notification and a prompt normal exit. The handler only
   latches the stop request. Reconcile the report with the guardian's
   wait statistics and leaf CPU usage.
   Fail on a missing signal, hard kill or timeout. Run this check last.

| Linux-only case | Evidence required |
| --- | --- |
| Boot and identity | Match the sealed inputs and boot identity, expected architecture, memory, CPU count, kernel, mounts and observed devices. Check for missing channels and unexpected connectivity before testing. |
| Bounded positive and refusal checks | Observe a small allocation and thread burst. Verify expected descriptor exhaustion, refused helper creation, refused outside write and task-limit rejection. Use only fixed, reviewed dummy inputs. Require the exact expected events and subsequent normal exit. |
| Monitoring | Reconcile independent peaks against the known burst after the leaf empties. Export counters before teardown. Missing, inconsistent or late evidence fails the attempt. |
| Closure | Receive and seal the Linux report, confirm orderly poweroff, QEMU exit zero, stream EOF and close results. Reconcile writers, final receipts and actual allocation after the controller closes. |

On failure, revocation, contention or lost monitoring, stop work immediately.
Request orderly shutdown if possible. Bound normal quit to five seconds.
Only the original guardian with uninterrupted custody may use one explicitly
approved direct-child forced stop while the child is unreaped. Retire signal
rights before the sole consuming wait. On lost custody send no signal.
Retain uncertainty and refuse reuse. No automatic retry or deadline renewal.

## Separate later OpenBSD request

After independent acceptance of the Linux-only evidence, review a new
payload with Debian's [arm64 x86 emulator](https://packages.debian.org/trixie/arm64/qemu-system-x86),
its dependencies and firmware and the separately verified
[OpenBSD amd64 CD](../evidence/standalone-worker-media-2026-12-13.md#first-guest-boot-only).
Bind the Linux executable and its supported versioned q35 machine afresh.
The Mac x86 binary and version in the old recipe do not transfer.

Request separate approval for those inputs and for one fresh outer start
plus one paused inner TCG start. Require the Linux guardian to verify
the actual inner devices, read-only CD, private QMP and serial routing
before resume. Stop at the ordered amd64 RAMDISK banner and installer
prompt. Close and account for the inner child before outer shutdown.
Missing inner evidence fails the whole attempt even if the outer exit
is clean. No installation, product build, activation or service testing.
