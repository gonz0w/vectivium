# N2 source-only remediation

Owning issue: https://github.com/gonz0w/vectivium/issues/3. Entry base:
35d90566450c7982bc8d9f2954e6ad4544422ed6. The historical N1 failure and its
consumed approval remain unchanged. No new native guest, listener, installation,
TLS key, host configuration change or product execution occurred.

The corrected future fixture uses an audited finite serial controller and minimal
RAMDISK script. It creates/verifies cd1, verifies exact phase/source/context,
stages and reads back persistent service flags and installurl, then admits reboot
as a separate action. The script claims no cross-file/daemon atomicity. Installed
commands are admitted only after the GENERIC boot. No operator repair path exists.

Cleanup now polls/reaps the actual child before mutable argv inspection, handles
watcher-observed zombies as pending, drains descendants under strict PGID custody,
refuses changed live identity/unknown observation, and attempts finalizers
independently. Failed receipts preserve primary/cleanup errors. Recovery cancels
durably, quiesces the exact coordinator, then checks groups/handles before deletion.
A stale state write, failed lock, open handle or ownership ambiguity quarantines.

## Evidence tiers

- The exact official bsd.rd (18,732,300 bytes, SHA256
  ca9da7ec817f5a51dd75dd72a107022bc00290a42e968e205fb37765c1b0c55a)
  matches the retained authenticated release digest. Signature verification used
  the existing pinned OpenSSL and retained public reference, not a new trust anchor.
- Read-only ELF/FFS inspection found 270 entries and 79 executable-mode paths.
  Resolving actual stripped instbin pointer tables found 23+20 shell builtins;
  printf is absent. A printf string elsewhere in the binary is not builtin proof.
  No boot, mount or OpenBSD-binary execution was used for this audit.
- [Assumption ledger](ASSUMPTIONS.md), [source provenance](audit/source-provenance.json),
  [installed commands](audit/installed-command-audit.json),
  [RAMDISK option references](audit/ramdisk-option-audit.json),
  [MAKEDEV closure](audit/makedev-audit.json), actual inventories and reproducers
  distinguish bootloader, SMALL RAMDISK, installed base and official ports.
- The bounded Mac deny-default envelope has private HOME/TMP, no credentials,
  denied outside/source writes and network connection, frozen source, per-process
  CPU/fd/file bounds,64MiB aggregate temporary data and a five-minute total bound.
  It qualifies only these finite offline mocks; no hard memory or hostile-worker
  isolation is claimed.
- The initial outer nested-sandbox refusal, Python launcher refusal and incorrect
  socket-creation canary are retained separately. The latter was corrected to
  verify denied network connection. None passed off as a successful test run.
- Clean historical-source red2 ran 33 tests and failed 5 assertions/15 errors.
  It uses unchanged historical host.py and explicit missing-new-API stubs; these
  are baseline failures, not evidence every new API existed previously.
  Intermediate corrected runs passed 31,34 and 35 tests. Review caught and corrected
  installer-completion timing with an actual retained23-frame console replay.

[Independent source review](independent-review.txt) accepted integration with no
blocking finding; SHA256 f78401eec58f585aaa0c5677aa30bfdbbd7c33202539768260c57348e68c231c.

The final run passed all 36 tests in 7.43 seconds, exit0, with group absence and
disposable directory removal confirmed. The receipt/log and independent agent
review bind exact source identities.
Evidence lives in evidence/; each completed envelope records its own fresh group
absence and disposable run-directory removal. Independent review is agent review,
not independent human/native acceptance. Product Go/compiler/oracle source is
unchanged and its earlier evidence is not relabeled as this test run.

## Outcome and remaining gates

This delivers corrected source plus offline regression/audit evidence. The finite
new packet is frozen separately after canonical source publication; no human
approval receipt or new execution is included. All known command availability/
syntax assumptions have the indicated image/source tier. Runtime gates remain
explicit in the assumption ledger: fresh bootstrap, firmware mapping, native keys/
packages/ABI, patch/reboot, exact TLS diagnostics/delivery and real lifecycle cleanup.
Any mismatch ends a later separately approved attempt. G01–G12 remain not-run,
O01 is disabled/nonblocking, the target is functional/historical and beta not pledged.
