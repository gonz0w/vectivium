# N3 behavioral evidence plan

Tests exercise real corrected functions under a private translated namespace.
`release-output.json` records exact M1a native spans and their original console
digest. Payload mount text is explicitly derived from the pinned mount source;
matching native key files are explicitly constructed controls. Neither is
misrepresented as a captured successful N3 output.

Required cases:

- Source-derived `local, read-only`, order permutations and extra approved flags
  pass; absent/substring/duplicate/contradictory readonly, wrong device/type/target,
  unresolved aliases, malformed annotations and duplicate targets fail.
- Failed/empty/oversize mount observations fail with bounded preceding diagnostic
  output. Actual RAMDISK root/target rows are replayed.
- Both installed phases verify kernel, mount, configuration bytes, local install
  source, nonempty keys/context and interfaces before mutation. Wrong/missing
  inputs fail without repairing configuration. Package glob expansion survives.
- Retained 31-patch and seven-package outputs pass exact closure. Extra items and
  producer failure with otherwise valid stdout fail before later phases.
- Retained firmware listing and #211/#16 boot output replay across split chunks;
  wrong build, partial filename, missing/stale context/hash receipt forbids reboot.
- OpenBSD zombie `lstart=-` is reaped without signal. A recycled zombie remaining
  after wait fails; live wrong-birth/command and unknown state never get signals.
- Existing host failure/finalizer/recovery cases continue passing. Actual-image
  command closure includes the shared source and invalidates on any source drift.

The independent review must challenge each bootstrap assumption against actual
release output/image or explicitly labeled reference implementation. A green
mock suite is insufficient to declare native dispatch readiness. The final
ledger and minimal discovery proposal must name remaining unknown outputs and
the diagnostics that would expose them without another product-case attempt.
