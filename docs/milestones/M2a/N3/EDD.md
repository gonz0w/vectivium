# N3 source-only bootstrap correction

The owner requested this correction after N2 v4 stopped at `payload-source`.
That attempt is consumed and removed. No VM, mount, listener, package, key or
native repair is authorized here. N2's exact failing mount string was not
retained. Pinned reference source suggests an option-order mismatch; retain
that inference separately from the observed failure.

One shared shell check reads base `mount` once, checks its status, records at
most 4096 diagnostic bytes, and verifies an exact source/target/filesystem and
an explicit set of mount flags. Read-only is a required whole token for payload
media; conflicting/duplicate/unknown flags, duplicate targets, raw devices and
unresolved DUID aliases fail. The sole optional disklabel annotation is attached
to the exact expected `/dev/sd0a` source. No alias discovery/fallback is added.
RAMDISK has no stat/statfs structured command in its audited inventory. Its base
mount utility formats getmntinfo/statfs data; the grammar must therefore remain
explicit and its actual output must survive a failure. Installed checks share
this finite parser rather than adding an unaudited helper executable.

Installed preflight verifies the actual release's GENERIC#211 then patched#16,
root/payload mount identities, persistent service/installurl hashes, packet
context, three nonempty public key payloads and the observed no-NIC interface
set before patching/installing. It does not rewrite installurl on a failed
readback. Patch/package inventory producers must succeed independently of
sorting/comparison; bounded actual inventories are emitted first. Reboot
admission includes context and the exact patch-list hash.

Firmware listing uses the retained BOOTAA64 root-listing grammar and complete
bsd/etc entries. The two installed boot banners are bound to retained release
builds. New N3 readback markers are protocol specifications, not historical
native observations. Unknown mapping ends a future attempt.

OpenBSD zombie `ps lstart` may be `-`. For only previously captured shell-owned
children, cleanup handles a fresh zombie with wait only, then requires fresh
absence. It never signals a zombie or treats a still-present recycled PID as
clean. Live signals still require matching birth and command. This is not a
general hostile-worker or PID-reuse qualification.

Offline tests run only inside the retained deny-network Mac sandbox envelope:
300s total, work stops at240s, CPU90s/process, fd64, file8MiB, aggregate temporary
files64MiB, no native/product execution, and explicit owned process-group cleanup.
Only fixed shell functions run under translated private paths and mocked native
commands. Mac shell execution does not prove OpenBSD behavior. Historical N2
artifacts remain unchanged. No dispatch-ready packet will be produced while the
remaining native outputs and diagnostic coverage are unresolved.
