# Mac memory and descriptor checks, 2026-12-16

**Keep the [outer Linux trial](../design/mac-arm64-linux.md) on hold.**
The sandboxed process could not set a physical footprint limit. Its
address-space limit allowed resident growth from existing mappings.
The observer proved the exact descriptor peak for this child only. It
could not measure arbitrary bursts by polling.

This follows the [December 15 check](mac-host-qualification-2026-12-15.md).
The source under review was `d698c7d1efb7e3f017e1bf576fdfb280927f4a69`,
tree `a002496c577211a9592c53a5c9e624972e06461b`, on base
`bb34ed529a9c1190349c892cb21004f359d59a47`. The check used one new
trusted Python 3.14.7 child on Darwin 27.3.0 arm64. It ran in a
deny-default sandbox without a listener, network permission, project
imports, writable files or administrator privileges. No VM or QEMU ran
as part of this check.

## What the memory limit controlled

The child asked once for a scaled 128 MiB limit on its own physical
footprint. The Mach call `task_set_phys_footprint_limit` returned
[`KERN_NO_ACCESS` (8)](https://github.com/apple-oss-distributions/xnu/blob/main/osfmk/mach/kern_return.h).
The [XNU implementation](https://github.com/apple-oss-distributions/xnu/blob/main/osfmk/kern/task.c)
checks caller privilege. The check ended that path without a retry or
privilege change. No physical ceiling was applied or tested for enforcement.

The child separately mapped 16 MiB of untouched anonymous memory and
lowered both [address-space limits](https://github.com/apple-oss-distributions/xnu/blob/main/bsd/kern/kern_resource.c)
to the current virtual size plus 4 MiB. A further 8 MiB mapping failed
with `ENOMEM`. The child then touched the existing pages without requesting
a new mapping. The parent read the following kernel values in bytes with
[`proc_pid_rusage` version 4](https://github.com/apple-oss-distributions/xnu/blob/main/bsd/sys/resource.h).

| Checkpoint | Resident size | Physical footprint | Lifetime maximum footprint |
| --- | ---: | ---: | ---: |
| Before touching the mapping | 14,909,440 | 8,602,008 | 8,602,008 |
| After touching it | 31,686,656 | 25,412,040 | 25,412,040 |
| After unmapping | 14,909,440 | 8,602,008 | 25,412,040 |

The resident increase was exactly 16 MiB. The kernel retained the peak
after the pages were released. This is useful accounting. It supplies
no prevention of an overrun. The tested controls cannot establish the
4 GiB ceiling for guest backing plus emulator overhead. A Linux cgroup
inside the proposed VM cannot enforce a Mac host limit.

## What the descriptor observations prove

The guardian verified that it held only descriptors 0 through 2, then
set the soft and hard `RLIMIT_NOFILE` values to 64 before child creation.
The child inherited that bound and read it back before and after replacing
its program with the same interpreter. Both processes stayed unprivileged.
The [hard limit](https://developer.apple.com/library/archive/documentation/System/Conceptual/ManPages_iPhoneOS/man2/setrlimit.2.html)
and the absence of inherited descriptors above the limit bound the
number of open descriptors throughout this controlled process lifetime.

The parent retained the only wait rights. It checked executable path
and process start time at every handshake. It enumerated the actual
[open descriptors](https://github.com/apple-oss-distributions/xnu/blob/main/bsd/kern/proc_info.c)
with a buffer larger than the maximum and checked each descriptor number.

| Phase | Parent observations | Independent conclusion |
| --- | --- | --- |
| Before program replacement | 4, 64, 4 | The child held slots 0 through 63 until acknowledged. The next duplicate failed with `EMFILE`. Observed lower and enforced upper bounds coincide at 64. |
| After program replacement | 4, 4, 4, 4 | A second burst reached `EMFILE` between observations. The child reported it. The parent samples alone establish only a lower bound of four for this phase. |

The whole-process peak is exact. A phase-specific peak still requires
evidence for that phase. Never transfer the first burst to another
program, boot or process. For a run whose observed maximum is below the
proven ceiling, require a trustworthy lifetime counter or lossless event
record. Neither the ceiling itself nor allocated descriptor table size
proves actual use. Do not inflate the workload to force a match.

## Disposition and retained evidence

The child exited normally. The parent observed exit without consuming
status, waited once, checked both stream ends and closed the channels.
Elapsed time was 0.0585 seconds, CPU time was 0.0328 seconds and maximum
resident size at wait was 31,686,656 bytes. No forced stop was used.
The claim lock was reacquired for readback and released. Three private
files occupied 20,480 bytes within the 1 MiB limit. Retain the single-use
source, spent claim and captured result. No boot authority follows.

| Local record | SHA256 |
| --- | --- |
| Reviewed check | `fa71d8569d088404a790df073f255880302c73466176f65fde45b82156f9c142` |
| Captured result | `d1a9aa801af7051d4d5c5ba43652cfb1cb0583fb0d6fbd7314f0dd4e6c45b26f` |

A future Mac proposal needs an independently verified limiter covering
the entire outer process and a way to obtain its actual descriptor peak
without cooperation from QEMU. Require separate guardian, interruption
and final-accounting tests. This check establishes no general inability
of macOS to provide such controls. It establishes the limits of this
unprivileged path. Return the host decision to Cam before further VM work.
