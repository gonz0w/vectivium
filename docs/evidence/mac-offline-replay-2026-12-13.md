# Mac controller offline replay, 2026-12-13

**16 of 16 passed once.** The [reviewed tests](https://github.com/gonz0w/vectivium/blob/66caf631be812fac5822d9d12362a0a0edf06f47/tools/mac_probe/test_controller.py)
used injected process, clock, console and resource operations and real private
files. No QEMU process, VM, installation or product code ran as part of
this check. The [controller design](../design/mac-boot-controller.md)
still requires real platform integration.

## Capacity decision

[Cam confirmed](https://github.com/gonz0w/vectivium/issues/22#issuecomment-7681296605)
that no shared ledger governs this single-process offline check. The lead
reserved one low-priority local process with an exclusive claim and lock
under a fresh private parent. No VM slot was requested. The [November
restart evidence](mac-custody-2026-12-13.md) still applies to the October
processes only.

| Read-only observation | QEMU guest configuration | Other virtualization |
| --- | --- | --- |
| Initial | Two TCG and one HVF, eight vCPUs and 12 GiB total | Two Apple VM processes |
| Before replay | Two TCG, three vCPUs and 8 GiB total | Two Apple VM processes |

The mix changed. These are separate snapshots of configured resources.
They cannot identify all reservations or bound host memory. No authoritative
VM ledger was located in the checked coordination locations. Keep all prior
claims outstanding until reconciled by their owners. No workload was
stopped, reserved on another owner's behalf or released. **No heavy
reservation was established.**

## Exact replay

The source was commit `66caf631be812fac5822d9d12362a0a0edf06f47`,
tree `6341f1512f9a2e95fb4182f66ef633a0b8050629` on base
`bb34ed529a9c1190349c892cb21004f359d59a47`.
The lead copied the four Git blobs under `tools/mac_probe` read-only.
The guardian and test process checked their SHA256 values before import.
The lead rechecked the copies after the run.

| Input | SHA256 |
| --- | --- |
| `controller.py` | `59398964d6b9520d2492f7f6947c10ae9be733d409c41400e0c95e6ab06b4da6` |
| `limits.py` | `3f0aeff7c08878094747ccdb368dce9e808cc0157d4ba9ee8948a02d165fb527` |
| `records.py` | `45c54ebbafaef77206bde4d84c4054056a2afd43082460d04137ac5406fd0871` |
| `test_controller.py` | `4631d0c6c9260acf57a7ea0e03b44ae61b097ec15b900202a4f0a6d80e4b4578` |

The installed Python 3.14.7 ran on Darwin 27.3.0 arm64 with `-I -B -S`.
The retained single-use wrapper used `sandbox-exec` with a deny-default
profile, an explicit environment and closed inherited descriptors above
standard I/O. It added only the frozen source to the isolated interpreter's
search path and loaded `mac_probe.test_controller.Probe` with unittest.
It required exactly 16 tests, no skips or expected failures, success and
a zero process exit. Independent log readback matched each name once.

The first profile was corrected before execution to permit reading the
entry script. The second passed access preflight only. Separate review
found missing memory enforcement and incomplete interrupted-child handling.
The third added a hard address-space growth limit, cancellation handling
and bounded finalization for the original child. It passed independent
source review. Both its preflight and the replay refused an anonymous
128 MiB mapping with ENOMEM, outside file read and creation, source
creation and modification, and a loopback connection to port zero.
The file probes targeted the private replay area, including a write-open
of a frozen copy without truncation. The network probe used no listener.

| Control | Result |
| --- | --- |
| Niceness 15, 10 CPU seconds, 20 seconds work within 30 total | 0.124 CPU seconds, 0.133 seconds elapsed, no forced stop |
| Soft and hard address-space limit at initial virtual size plus 96 MiB | Read back 500,588,593,152 bytes against 500,487,929,856 initial virtual bytes |
| Resident peak acceptance threshold 256 MiB | 39,616,512 bytes from the consuming wait. This threshold is a post-run check. |
| 64 descriptors, no core, 64 KiB per regular file | Limits read back before import |
| 16 MiB planned peak inside 64 MiB, 200 GB free-space reserve | 278,528 allocated bytes at final readback. No aggregate filesystem quota claimed. |

The guardian observed exit without reaping, then consumed the original
child once. The lead reacquired the local lock for readback and closed it.
The exclusive claim remains spent. The private run area retained 14 test
directories with 58 output files, plus source, wrappers and receipts. The
inventory found only private directories and single-link regular files.
No deletion, access to existing fixtures or global handle claim.

| Retained record | SHA256 |
| --- | --- |
| Guardian v3 | `40acf1138a4b2a9dceb0c0bd566e9be6d9af120935a54cbf5d57f4af4a84ef7d` |
| Profile v3 | `d609ba09abdf29382778233e59abbee59de97bca2ca6029eabaf37b71009bbe1` |
| Entry v3 | `5da72a8996206a34a6aa527a245deb46241eb313a718e80c35438fb75badcf07` |
| Replay log | `a9f6bc84fa8f3dcf8eb506319575cbb591358cc36f11b28a0e5d4455fcc6cd87` |
| Result | `2d2f5da1d9394d9dd102c10a5f6b4c7c3641d2d63dd89ad83e1fdd4f167aea11` |

## Limits of the result

The bounded local reservation and Python limits applied to this check
only. Neither qualifies QEMU or implements the missing trusted launcher
and observer. Require a fresh heavy reservation, scoped writer and
descriptor evidence, independent enforcement and review of the actual
adapter and packet. Follow the [Mac approval sequence](../design/standalone-openbsd-validation.md#before-requesting-a-mac-run)
for media acquisition and a separate one-use boot. No approval was consumed
for either effect.
