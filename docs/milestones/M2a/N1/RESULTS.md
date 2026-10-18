# M2a-N1-v3: preparation passed; native product cases not run

The approved single offline ARM64/HVF attempt stopped during installer bootstrap.
The reviewed CLI source remains `cac8e0ba250f62bcfc34d873489a5d8d8f63e374`, tree
`a00cff3e9d10b0988233906887e60a369192cb6c`. No renderer/oracle/product source was
changed, no repair or repeat case was attempted and no second VM was launched.
This is a failed fixture attempt, not a failed or passed HAProxy delivery result.
G01–G12 remain pending; O01 stays disabled/nonblocking; beta remains not pledged.

## Authority and exact input custody

The [human approval reference](evidence/native-packet-m2a-n1-v3-human-approval.json)
and [exact request](evidence/native-packet-m2a-n1-v3-request.txt) bind
[envelope](evidence/native-packet-m2a-n1-v3-approval.json) SHA256
`61aa26756f6854ad2525e693d9edb426dc236d49b1a2e6922cb59e4eedb37cdf` and
[packet manifest](approved-packet/MANIFEST.json) SHA256
`c7f08156b395cd824b647dc47296e96bbe4d28b7148c81bec3dfc79a5a4b716a`.
The [independent static review](evidence/native-packet-m2a-n1-v3-review.txt)
preceded approval; native failure is preserved rather than retroactively treating
that review as dynamic qualification. The [approved plan](approved-packet/PLAN.md)
and [input identities](approved-packet/inputs.json) are historical, not permission
to rerun. The packet's seven opaque archives are not vendored here; the retained
full manifest records their identities. [Retention records](retained-files.json)
identify the actual small source/metadata/evidence subset retained in this repo.

The separate approved [publication receipt](evidence/vectivium-cac8e0b-publication-receipt.json)
records the unchanged signed/DCO CLI commit on private `feat/offline-plan`.
GitHub returned verified=true/reason=valid and the exact source tree; main was
unchanged at publication. The earlier rejection remains historical in M2a's
source-only result. Current PR authority is recorded in [AUTHORITY](../../../AUTHORITY.md).

## Completed preparation

The one clock began **22:07:52.678 UTC on 2026-10-18**. New work was due to stop at
22:52:52.678, cleanup at 23:07:52.678. One CPU, 1 GiB guest RAM, an 8 GiB raw disk,
no guest NIC, forwarding, shared filesystem, monitor or UDP were used. Initial
capacity admission observed 18 host CPUs, about 67 GiB available memory and five
unrelated VMs; this is trusted foreground admission, not a shared scheduler lease
or hostile-worker isolation claim.

The exact source/tool hashes, boundary refusal canaries, offline cross-build,
ELF/build metadata, positive/tampered signature checks, exact downloaded media/
patch hashes and seven cached package signatures completed. No module/toolchain
download occurred. Build caches were removed before media acquisition. The
[build receipt](evidence/job/build.json) records a 4,198,469-byte OpenBSD ARM64 ELF,
SHA256 `eddc3c183ccbb98edb949168ea582d2eb985f1bd3a2276fe1cafdc9a2aea2be6`;
it was not executed on the Mac or in the guest. Prepared simultaneous packet/
input/staging accounting was **896,389,346 bytes** against 1 GiB. The 4 GiB QEMU
RSS safeguard was a sampled abort watchdog, not hard host-memory isolation;
the QEMU watcher observed at most 1,556,736 KiB RSS before stopping.

## Bootstrap failure and stop

The minimal bsd, bsd.rd, base79 and man79 sets installed on the new disk. X,
compiler and games were deselected. The installer reported success. As disclosed,
the CD lacked inner SHA256.sig; set integrity relied on the already authenticated
whole-ISO digest. The initial whole-disk step also printed a newfs_msdos diagnostic
for a zero-DUID device name; no new EFI repair was attempted or claimed.

At the installer exit shell, the coordinator operator used `printf` to write
rc.conf.local flags and installurl. This RAMDISK shell has no printf utility.
Both writes failed. The operator had queued reboot in the same input batch,
so this same VM rebooted to the installer before the error was observed. This was
an avoidable operator/bootstrap error; the batch should have gated reboot on
successful writes and readback. No installed-system boot, guest.sh patch/all,
package installation, product CLI invocation, HAProxy/HTTPD listener, synthetic TLS
key generation or native protocol/TLS case occurred. The byte-exact
[serial capture](evidence/job/qemu.log) preserves both failures and the reboot.

Testing stopped without interactive repair, source/expectation changes, another
guest, fallback or extension. Ctrl-C requested coordinator cancellation. A later
strictly scoped SIGTERM observation found that coordinator already absent, so no
additional signal was sent. The [custody result](evidence/job/guest-custody.json)
correctly reports incomplete status and no case artifacts; VM exit was not
promoted to a native pass.

## Teardown failure, guardian recovery and final observation

Cancellation exposed a second defect: the coordinator's process-command identity
check reported changed ownership during QEMU termination. An exit/reaping race
is suspected; contemporaneous ps state was not retained to prove a zombie. Its watcher
reported ownership-changed/group_absent=false, and the coordinator preserved a
[quarantine receipt](evidence/job/quarantine.json). A normal qemu.result.json was
not produced. These are teardown failures, not successful coordinator cleanup.
The exact historical [host source](historical-coordinator/host.py) and
[guest source](historical-coordinator/guest.sh) remain unchanged and must not be
used as a new launcher. The pre-run source review did not detect these dynamic
bootstrap/reaping issues.

After coordinator exit, the independent job guardian reconciled fresh ownership,
observed the QEMU group absent and removed only inputs/work/run. Its
[cleanup receipt](evidence/job/cleanup.json) is timestamped **22:13:45.455 UTC**,
well before the original deadline. The earlier quarantine is preserved alongside
that later recovery, not overwritten or relabeled.

A separate fresh [post-return observer](evidence/job/final-observer.json) at
**22:15:46.322 UTC** checked 49 unique recorded PID/birth identities and process
groups absent, no open job handles, all disposable paths absent, and all five
unrelated VM PID/birth/command identities unchanged. The recorded 87,382-byte
evidence count was before that observer receipt, not the final retained total.
Serial was 33,326 bytes with no private-key marker or synthetic password. Retained
evidence remains far below 64 MiB; disk, private vars, downloaded/staged media,
build output and ephemeral guest secrets were removed. No secure-erasure claim.

## Next work and limits

The offline compiler's earlier exact-source portable results and independent
review remain valid within that preview scope. Actual Go/OpenBSD execution,
generated HAProxy syntax/delivery and corrected native TLS message/oracle behavior
remain unqualified. The old release HAProxy 3.2.15 target is functional evidence
only and does not settle a current secure shipping package.

Before another native request, prepare a separate reviewed packet with a
RAMDISK-compatible write/readback sequence (the prior M1a cat heredoc is retained
historical evidence), reboot gated on each result, and explicit zombie/reap
handling that preserves process ownership checks. Do not modify or reuse v3's
approved source, reset its lock/clock or infer another VM from standing PR
authority. Source-only management work and eligible reviewed PRs can continue
without claiming native/product acceptance.
