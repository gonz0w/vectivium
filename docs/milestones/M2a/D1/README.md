# D1 finite RAMDISK discovery

Historical v1 preparation record. See [native outcome and source correction](correction/README.md) for current state.

A dedicated source-only entry is prepared to resolve the remaining native
mount/device/install-state observations. No guest launch is approved.

- [Design](EDD.md) and [behavioral plan](TDD.md)
- [Exact proposed effects and cleanup](EFFECTS.md)
- [Pinned inputs](input-pins.json) and [public verification](verification.json)
- [Source-only results and remaining gaps](RESULTS.md)

The entry uses one official ISO, stops before first installed boot, and omits Go,
patches, packages, listeners and TLS keys. Full-fixture source/effects and older
frozen packets are unchanged. A canonical source and exact frozen manifest must
be named in a fresh human approval before any download or native execution.
