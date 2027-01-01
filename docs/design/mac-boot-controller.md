# Diskless Mac boot controller review

This controller covers only the [held direct-TCG proposal](standalone-openbsd-validation.md#held-direct-tcg-reference).
The [outer Linux trial](mac-arm64-linux.md) needs its own reviewed launch
and observation path. There is no dispatch command or production adapter.
Do not run a guest, invoke frozen helpers or infer authority from these interfaces.

## Design and evidence boundary

The trusted coordinator owns the absolute clock, fresh capacity fence and
private run parent. It must authenticate the exact one-use approval and
independently reviewed packet outside the job. Bind source base, head and
tree, current boot identity, exact QEMU, libraries, firmware, q35 version,
CPU, read-only verified CD, sandbox, console sequence, limits, observer,
paths and expected exits. Seal the exact prompt bytes from reviewed input.
Pass only the verified bindings to the [controller](../../tools/mac_probe/controller.py).
The controller cannot authenticate its own authority.

The [custody evidence](../evidence/mac-custody-2026-12-13.md) resolves
the old process question. Current owner records, a private parent proven
free of conflicting writers, a fresh capacity reservation and independent
limit evidence are still required. A new directory alone cannot prove
that another process under the same user cannot write it.

Start the continuous clock before preparation. Reserve one hour total with
the last 900 seconds for closure. A shorter approval shortens available
work. No clock renewal on resume, suspension, failure or cancellation.
The adapter must supply a continuous clock including sleep and reject
wall-clock or boot changes that invalidate the mapping to approval expiry.

1. Before creating a job, require the exact grant, fresh external evidence
   and sufficient time. Reserve the unique run ID once under the locked
   parent. Retain even incomplete files. An occupied directory blocks replay.
2. Launch a single paused, foreground, diskless QEMU directly, with default
   SIGCHLD, a single exclusive waiter and cancellation delivered as a
   request. Require atomic handoff of the born child before any fallible
   handshake. A failed handoff leaves the outer guardian responsible.
   Recheck the paused child against the packet before any resume.
3. The adapter must verify the private QMP channel and paused state, exact
   TCG-only arguments and devices, serial routing and read-only input.
   No NIC, user defaults, shares, home, agents, inherited secrets or disk.
   Reject any unapproved device or input. Only the fixed console sequence
   may be sent. Observe the amd64 RAMDISK banner followed by the installer
   prompt. Request QMP quit without entering the installer.
4. Stop on revocation, failure, timeout or cancellation. Use only the
   unreaped direct child. No group signals, reconstructed rights or
   post-wait signals. Record exit, stream EOF, closure, resource and writer
   evidence separately. Partial results do not permit reuse or deletion.
   The external verifier must inspect the final receipts, including the
   controller's own close result, before accepting any outcome.
   If any write, synchronization or close is uncertain, disable further
   publication. Keep the partial bytes and require the external guardian
   to record the failure. Never repair a receipt in place.

## Interface for independent review

The source contains the controller, [exclusive records](../../tools/mac_probe/records.py)
and checks on observations. The trusted adapter is still missing. It must
own the only wait handle from birth and keep it through interruption.
Use a single-threaded launcher with default child handling. Treat an
unresolved wait or interrupted handoff as a blocked run. Never give a
second process authority to signal by PID.

| Input or operation | Required contract |
| --- | --- |
| Plan and grant | Derive independently from the sealed packet and authenticated one-use request. Check the authoritative external run ledger before admission. Equality cannot authenticate the grant. |
| `now`, `cancelled`, `pause` | Continuous integer seconds, latched revocation and bounded sleep. All adapter and storage calls require a deadline independent of the polling loop. |
| `start_paused` | Verify effective controls before guest work. Return only a direct newly born child with non-consuming wait support. No shell, fallback accelerator, inherited agent, nonessential descriptor or unbounded diagnostic pipe. |
| `observe` | Return verified, phase-specific evidence with a digest of its retained external record. Bind actual child identity, enforcement mechanisms, capacity fence, boot and packet. Include continuous high-water readings. Refuse inadequate coverage or stale, replayed or unauthenticated observations. |
| `resume`, `read`, `quit`, `close` | Use private QMP and console channels only. Drain serial and diagnostics fairly, up to 64 KiB each per read. Report EOF once for each. Raise on partial control, uncertain close or timeout. |
| Terminal verifier | Require independent writer and descriptor reconciliation, waits, stream seals, ordered console output, authenticated observation history, final space usage and successful controller return. A terminal file alone is insufficient. |

The controller grants five seconds for normal quit, up to fifteen seconds
to observe exit after a final stop, and five seconds to drain inherited
pipes. All intervals fit inside the original deadline or fail. On a
failed normal quit the only proposed forced stop is one direct SIGKILL
while the original child remains unreaped. Include that effect explicitly
in any later approval request.

## Required host controls

For one heavy reservation propose four CPU slots and 8 GiB host capacity.
Reserve separate space for the guardian and observer. The proposed QEMU
child ceilings are 2,400 CPU seconds, 64 descriptors, zero core and zero
regular-file output, 4 GiB memory and one process with no helper children.
The coordinator must validate the remaining simultaneous demand separately.
The [child limits](../../tools/mac_probe/limits.py) cover only process
limits that can be read back. The guest gets one vCPU and 1 GiB RAM.

Require external enforcement and continuous peak evidence, including
memory, process creation, CPU, descriptors, storage and capture. The
[XNU implementation](https://github.com/apple-oss-distributions/xnu/blob/main/bsd/kern/kern_resource.c)
handles address space separately from per-user process limits. An address
space setting alone cannot prove the aggregate resident-memory peak. Do
not apply a shared user process limit to other jobs. Require independent
enforcement evidence on the actual Mac before admission.

The [Mac host qualification evidence](../evidence/mac-host-qualification-2026-12-15.md)
leaves the memory ceiling and continuous descriptor peak unqualified.
Keep admission closed until the existing enforcement and observation
requirements are independently satisfied.

Charge all copies, retained files and allocations. Allow 1 GiB input/work,
64 MiB evidence including 8 MiB serial, 4 MiB observer and 1 MiB diagnostics.
Use [storage preflight](../engineering/storage.md) on every actual volume.
Reserve space for final receipts. No reclaim credit. The observer must
account for controller writes during closure and independently reconcile
final allocations after publication. No check here frees a reservation.

## Dedicated window and paused launch

The [recipe](../../tools/mac_probe/launch.py) is a proposal for review.
It has no default host, observer, process creation or dispatch entry point.
The coordinator must first consume a globally unique grant, pin the private
parent by device and inode, and bind the named cancellation owner and
[quiet window](standalone-openbsd-validation.md#before-requesting-a-mac-run)
to the packet. The window must cover preparation through closure. Convert
the approved times to the same continuous clock as the boot plan.

Before creating records and again after admission writes, require a fresh
independent observation. Repeat it after inspecting the paused child and
through shutdown. Require four reserved CPU slots, 8 GiB reserved memory,
verified inputs and controls, zero competing work and zero unexpected
writers. Unknowns fail closed. Each authenticated observation commits to
the window, parent, recipe, measurements, phase, child and next sequence
number. Preserve the ordered proof digests externally. The terminal receipt
commits to their count and a rolling SHA256 digest starting with 32 zero
bytes and appending each binary proof to the previous digest before hashing.
Refuse gaps, duplicates, decreasing sample times or more than 32,768
observations. The 4 MiB observer budget still applies if it fills first.

The proposed argument list pins the locally measured QEMU 11.1.1 executable
and the [published CD metadata](../evidence/standalone-worker-media-2026-12-13.md#first-guest-boot-only).
The observer must compare actual bytes, arguments, loaded dependencies,
firmware, environment, device inventory, channels, controls and writers
against the sealed packet. A true controls field is the authenticated
verifier's conclusion. It cannot be supplied by the job. Require a private
connected descriptor 3 for control, separate from serial and diagnostics.
Follow the [invocation reference](https://www.qemu.org/docs/master/system/invocation.html)
and [QMP protocol](https://www.qemu.org/docs/master/interop/qmp-spec.html).
Negotiate capabilities and correlate bounded replies by ID on that channel.
The [QMP queries](https://www.qemu.org/docs/master/interop/qemu-qmp-ref.html)
are `query-status`, `query-cpus-fast`, `query-memory-size-summary` and
`query-block`. These check a subset of the paused state. They cannot
establish host confinement or exclude other devices on their own.

Still unqualified are the actual executable and library closure, firmware,
machine and device compatibility, serial selection, channel transport,
independent collector, host enforcement, atomic claim and guarded child
handoff. No production path may rely on asynchronous Python exceptions for
cleanup. The guardian must latch cancellation through the final close.

| Injected condition | Required result |
| --- | --- |
| Wrong parent, window, executable or CD, short capacity, unresolved writer or competing reservation | No spawn, even if the first observation passed. |
| Wrong paused state, CPU, memory, block device or read-only flag, cancellation during inspection | No resume. Close the original child once. |
| Replayed sequence or digest, backward measurement time or late contention | Stop work. Retain evidence and withhold success. |
| Matching observations and ordered prompt | One fixed paused start, one resume, one quit and a verifiable observation history. |

## Behavioral review and replay

The [16-case offline replay](../evidence/mac-offline-replay-2026-12-13.md)
passed with mocked process operations and real retained files. This
evidence covers the recorded source only. The table below also describes
obligations for future platform integration.

These are the required outcomes before testing on real media. Replay only
in an independently admitted, resource-bounded offline environment. No
existing execution authorization is renewed.

| Case | Required observation |
| --- | --- |
| Changed grant, stale boot or fence, missing limit proof, invalid or regressing measurements | Refuse before launch or stop the original child. No second launch. |
| Expired work clock or cancellation during admission | No resume. Preserve the original closure budget. |
| Repeated ID, occupied receipt, failed write, symlink or partial receipt | Preserve original bytes and refuse reuse. |
| Changed paused child, lost wait rights or observer failure | Never resume on a mismatch. No signal after loss or consumption. |
| Split banner and prompt, wrong order, cap overflow or missing prompt | Only a complete ordered match permits normal quit. Capture stays bounded. |
| Exit with inherited open pipe, hung quit, stop failure or late closure | Finite drain, retire rights before one consuming wait, retain uncertainty. No automatic retry. |
| Healthy exit with incomplete writer evidence | Preserve the observed boot separately. Withhold acceptance and retain all files. |

The [injected tests](../../tools/mac_probe/test_controller.py) target the
controller interfaces. Use a fresh retained private parent supplied as
`PROBE_TEST_ROOT` inside a separately admitted offline copy. Never point
it at an existing fixture. The tests cannot
establish Darwin enforcement, independent custody, QMP behavior or guest
boot. Require exact-source replay, real enforcement checks, reviewed
adapter and packet, verified media and fresh owner assent before dispatch.
