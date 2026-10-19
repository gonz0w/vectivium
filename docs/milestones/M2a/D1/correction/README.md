# D1 captured failure and discovery correction

The one approved D1 v1 native attempt stopped at payload-source after 44.382768
seconds, before installed boot. The mounted payload reported `(local, read-only,
norrip)`. The fixed flag allowlist rejected `norrip`; the structured collector
then discarded valid preflight records because observation completion was absent.

[Design](EDD.md), [behavioral tests](TDD.md), [results](RESULTS.md), and the
[original native outcome](../evidence/native-v1/d1-native-outcome.json) distinguish
the source correction from the exhausted native run. The original
[serial log](../evidence/native-v1/evidence/qemu.log),
[failed discovery receipt](../evidence/native-v1/evidence/discovery.json),
[frozen manifest](../evidence/native-v1/frozen-manifest.json), and
[independent teardown](../evidence/native-v1/d1-independent-final-observer.json)
are copied byte for byte. Earlier D1 source-preparation evidence is historical
and unchanged. No native retry or new packet has been prepared.

## Interpretation contract

- Exact unique source/target/type, local filesystem and positive payload readonly
  without writable conflict remain required. Wrong/ambiguous/malformed identity
  or flags stop dependent reads. No device alias fallback is added.
- `norrip` is recognized only for cd9660. Well-formed unknown flags produce an
  explicit inconclusive result after required invariants are verified. Their raw
  spelling stays in the bounded mount record; they are not silently accepted as
  fully understood or treated as substitutes for readonly.
- Reading installed public metadata does not require a writable target or a
  kernel file. Missing installed shape and optional files are observations.
  Symlink/non-directory parents and nested /mnt/etc mounts block dependent public
  records with status 125 while independent safe records continue. Leaf symlinks
  and nonregular files remain status 126; missing/unstatable stays 127.
- Structured capture retains each independently valid bounded block on a later
  error. Original raw console and collection failure remain authoritative. A
  partial transcript cannot manufacture a completion receipt or safety result.
- `diagnostic_collection_complete` describes complete valid transport plus the
  command/cleanup envelope. `interpretation.mount_interpretation_complete` is
  separate; unknown flags can leave it false with complete transport.
  `installed_shape` is only observed/inconclusive. Product acceptance stays false.

The full fixture, installer recipe, VM/resource/effect bounds and frozen packet
remain unchanged. This is a source-only discovery correction, not a dispatch
packet, beta qualification or broader bootstrap rewrite.

## Official-source diagnosis and installer warning

The [independent research](d1-correction-source-research.txt) binds immutable
OpenBSD source revision `d1c68a1e3f18d26699de3e99e0ae2a928434d823` and complete
licensed reference texts. This dated source is not asserted to be the exact
7.9 release-build checkout. The [7.9 manual](https://man.openbsd.org/OpenBSD-7.9/mount_cd9660.8)
independently documents readonly cd9660 and Rock Ridge controls.

`norrip` means Rock Ridge extensions are not used; the kernel can set it when
RRIP detection fails. This is separate from MNT_RDONLY. The literal v1 output
therefore supplies the missing real case the older constructed mocks omitted.

The early `newfs_msdos` all-zero device warning matches the official arm64
whole-disk prepare path: `installboot -p` precedes disklabel autolayout, and EFI
preparation passes a disklabel UID/partition to newfs. A failed DUID lookup can
fall back to the observed raw-device spelling. The reference prepare code checks
whether system() itself failed, but does not propagate every child failure.
That explains an error followed by `done`; it does not prove formatting worked.
Later EFI installation can try mount, fsck, and newfs again after disklabel setup.
Those later outcomes were not individually captured. Treat bootability as unknown,
not failed or passed. This warning is independent of safe public metadata reads.
