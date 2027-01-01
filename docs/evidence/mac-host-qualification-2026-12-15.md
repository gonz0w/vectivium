# Mac host qualification, 2026-12-15

**Hold the diskless boot.** The direct Mac path does not yet meet the
[controller requirements](../design/mac-boot-controller.md#required-host-controls).
A real child reached the descriptor limit between two observations. Both
observations missed the peak. The tested memory control could limit virtual
growth but could not enforce the proposed absolute 4 GiB memory ceiling.

This assessment covers the [launch proposal](../../tools/mac_probe/launch.py)
at `6687222f4d720f4829a6935d612fe366bc0061fe`, tree
`f550c90aa0a38aeca2516071625c8f41041362e1` on base
`bb34ed529a9c1190349c892cb21004f359d59a47`. The earlier
[27 injected cases](https://github.com/gonz0w/vectivium/issues/22#issuecomment-7683102071)
remain separate. No QEMU, guest or product code ran in this check.

## One local capability check

On Darwin 27.3.0 arm64, a trusted parent launched one low-priority Python
3.14.7 child through a deny-default sandbox. The child had an explicit
environment, no project imports, no network permissions and no writable
files. The parent retained the private claim and the only wait rights.
The child could not read the claim. Neither process accessed a VM fixture.
A separate process-name snapshot found an Apple VM process. No quiet
window was claimed and no other reservation was released.

| Check | Observation | Decision |
| --- | --- | --- |
| Memory | The initial virtual map was 500,475,445,248 bytes. A limit of that size plus 96 MiB read back correctly and a 128 MiB mapping failed with `ENOMEM`. Lowering the soft limit to 4 GiB raised `ValueError`. | Growth control demonstrated for Python. The required hard memory bound for QEMU remains unavailable. |
| Descriptors | The child filled slots 4 through 63, got `EMFILE` on the next duplicate and closed them before the second sample. Both parent samples saw only 0 through 3. | The 64-descriptor ceiling worked. Polling missed the peak even with a correct limit. |
| Independent measurements | The parent verified the executable path and matching process start time twice. The kernel lifetime maximum physical footprint rose from 8,372,656 to 16,794,032 bytes across an 8 MiB allocation. | External measurements worked for this direct child. They do not establish continuous coverage or final peak accounting after exit. |
| Channels and exit | A private socket pair exchanged two request and reply pairs on child descriptor 3. Separate output and diagnostic pipes reached EOF. Non-consuming exit observation preceded one consuming wait. | Normal exit 0, no forced stop, 0.045 seconds elapsed, 0.023 CPU seconds and 23,101,440 bytes maximum RSS at wait. No QMP or interrupted handoff was exercised. |
| Other limits | The child read back five CPU seconds, zero core and zero regular-file output. | No CPU exhaustion, process creation or file-size enforcement trial. No claim for the proposed QEMU CPU budget. |

The installed SDK defines `RLIMIT_RSS` as an alias of `RLIMIT_AS`.
Apple's [resource definitions](https://github.com/apple-oss-distributions/xnu/blob/main/bsd/sys/resource.h)
and [limit handling](https://github.com/apple-oss-distributions/xnu/blob/main/bsd/kern/kern_resource.c)
explain the result. The [VM map check](https://github.com/apple-oss-distributions/xnu/blob/main/osfmk/vm/vm_map.c)
rejects a ceiling below the current map size. Virtual size, resident
memory and physical footprint are different quantities. A later stop on a
high reading cannot prevent an overshoot. These public sources explain
the mechanism without identifying the running kernel's exact source.

## Launch and remaining evidence

The installed arm64 QEMU 11.1.1 executable matched the recipe's SHA256.
A recursive read of absolute Homebrew references using `otool -L` found
29 objects including the executable and 24 distinct system references.
The installed `bios-256k.bin` was 262,144 bytes. This static inventory
cannot prove which libraries, plugins or firmware a real launch would
load or prevent changes before launch.

| Retained input or observation | SHA256 |
| --- | --- |
| Local single-use check | `b556605bec08ed664f40b7c2c6aa298baf8664b93bde4e6b511d063ae19c1d1d` |
| Captured result | `2a037426578e5c62f984136ac8e1b42b69a4eb0e59a4a3f0248d01a90f058ff8` |
| Sorted Homebrew object digests and reference paths | `13b2677f72ab125f7a8daec1424f52a79afa7b6580cd423c470dbe4a471f6ef1` |
| Candidate BIOS | `ae6f6aa973aaccc143f57aa960fb035fd9de4daee4ad0cd713322f8c259e7650` |

The private claim lock was available again after exit. The five retained
files occupied 24,576 bytes under a 1 MiB budget. Keep the spent claim
and inputs with the result. Do not reuse this check as a launcher.

Before a boot request, demonstrate an enforceable memory and process
boundary and independently account for peaks through exit. A guardian
must keep sole custody and enforce deadlines even when a controller call
blocks. Exercise cancellation, failed handoff and observer loss. Reconcile
the final writes after the controller closes. Verify the exact QMP channel,
paused devices and [OpenBSD console selection](https://www.openbsd.org/faq/faq7.html).
A host serial connection alone does not select the guest boot console.

The [outer ARM64 guest option](../design/standalone-openbsd-validation.md#later-mac-functional-tests)
requires a separate design and owner decision. It must account for both
layers, including the Mac-side process. Neither this check nor a quiet
window approves that design, media acquisition or any VM start.
