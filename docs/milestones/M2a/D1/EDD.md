# D1 RAMDISK discovery entry design

Historical v1 preparation record. See [native outcome and source correction](correction/README.md) for current state.

Status: source-only implementation; a fresh exact-packet human approval is
required before execution. Canonical entry base is
`b5d07103f13814a7a8376e6cb16ccda5486bbc5c` (PR6). No historical N1/N2/N3 evidence
or full-fixture executor is changed. This is a finite diagnostic entry, not a
new fixture framework or product feature.

## Question and limits

N2-v4 failed at payload-source without retaining the raw failing mount listing.
N3 repaired the source assumptions, but passing mocks do not prove the next
native output. D1 collects the actual RAMDISK device/mount/install-state records
needed to decide the next step. It stops before first installed boot. It does
not stage bootstrap configuration, read secrets, build Go, patch OpenBSD, install
packages, start a product listener or qualify any G01–G12 acceptance gate.

## Fixed sequence

1. Verify the approved packet/source and existing pinned tools; observe current
   capacity and unrelated VM identities. Create one new private owned job.
2. Verify the existing signed outer ISO checksum using the pinned public reference
   and existing OpenSSL primitive; require an altered signature to fail. Download
   only the exact official ISO and verify its size/hash. No redirect or retry.
3. Copy existing firmware into owned state. Make installer/payload/code readonly;
   variable firmware and the disposable disk remain writable. Public payload is
   only the two shell files and packet context. Record setup/download/prep timing.
4. Launch one OpenBSD 7.9 arm64 guest using installed QEMU ARM64/HVF. Reuse the
   literal known installer responses for bsd, bsd.rd, base79.tgz and man79.tgz.
   The missing internal SHA256.sig prompt is answered yes only after the host's
   exact outer ISO authentication and tamper-negative check. Keep the known
   8 GiB disk geometry and select the installer shell after completion.
5. Run the audited MAKEDEV cd1 path, then retain status/bounded block-device
   metadata. Mount payload with explicit cd9660 -o ro and retain both the command
   result and actual mount listing, even when setup fails.
6. Validate SMALL shell hash, exact RAMDISK root and installed target sources,
   payload source/type/readonly flags, and context. Read only fixed public paths.
   Collect all 24 bounded observation records with producer status and byte count.
7. After one context-bound completion receipt and fresh shell prompt, the host
   stops only the owned QEMU group, reaps it and drains console to EOF. No reboot
   or halt command exists in this driver; QEMU has -no-reboot. A GENERIC banner
   anywhere in the drained output fails collection, including split late output.
8. Independently run all finalizers, reconcile ownership/groups/open handles,
   delete owned disposable input/work/run paths and retain bounded public evidence.
   Arrange an independent final observer before any future approved launch.

## Collection contract

Three preflight records retain device metadata (1024 bytes), mount command output
(1024) and raw mount table (4096). The script adds one mount snapshot (4096), nine
metadata records (1024 each), four public text records (2048 each), three public
key first-two-line records (512 each), and seven whole-file hash records (512
each). The 24 script records have exact identities: see diagnostics.py and TDD.
Command substitution strips trailing LF in transported text; whole-file hashes
remain separate observations. This is bounded text collection, not a binary copy.

rc.conf.local, installurl, fstab and myname are the four public files. The three
keys are openbsd-79-{base,pkg,syspatch}.pub under /mnt/etc/signify. Optional missing,
unstatable, symlink, nonregular or unreadable paths remain explicit observations.
They never imply a successful installation policy or trusted-key equality. A
false test -e is labeled absent-or-unstatable, not proven ENOENT. Required shell,
mount, context and installed-shape checks must pass to collect all records.

Full record inventory, byte counts, export success and successful command/cleanup
envelope are required for diagnostic_collection_complete. This does not imply
product acceptance. Missing/duplicate/stale prompts, malformed output, failed
producer/export, resource/deadline or changed ownership ends the single attempt.
No alias fallback, repair, second launch, retry or time extension is allowed.

## Effects and isolation

The [effect plan](EFFECTS.md) is part of the approval scope. Only normal installer
writes to the disposable guest disk are permitted; D1 adds RAMDISK /dev nodes,
/probe and a readonly mount. The diagnostic script never writes /mnt or executes
installed programs. The normal installer itself invokes installed utilities and
creates account hashes, bootblocks, entropy/seed state and unique kernel state.
A synthetic disposable root password is disclosed, not a host/user credential.

The controller preserves reviewed N3 process custody and handle checks; lifecycle
and shared bootstrap_checks are byte-identical copies. Unknown observation causes
quarantine, not deletion or broad process matching. A sampled aggregate byte/RSS
watchdog is not a hard disk/memory isolation boundary. This trusted official-image
functional experiment does not qualify hostile-worker isolation or a general CI
backend. Packet metadata/approval files are receipts, not authentication systems.

## Suite optimization compatibility

The suite coordinator owns cache/prepared-image contracts. D1 implements no shared
cache or shared tooling and makes no change to older frozen fixture effects.
It records setup, signature, download, preparation and guest timing, with explicit
shared_cache_used:false and prepared_shared_image_used:false. Copied immutable
media is readonly and writable state disposable. Later cache adoption must use a
reviewed suite contract, exact verified pins and separate scoped effects review.

## Evidence limits

Source audit establishes exact-image command availability and dated reference
semantics. Literal historical installer replay is distinct from constructed new
diagnostic frames and translated Mac-shell mocks. Native values remain unknown
until a newly approved run. Public installed keys may be read before first boot;
this corrects the earlier proposal's scope assumption without altering its record.
D1 does not establish postboot persistence, installed runtime/firmware identity,
_syspatch access, package/patch closure, daemon ownership or product behavior.
