# N3 correction evidence and unresolved setup observations

The source-only correction passes **51 offline replay/mock tests**. It is not a
dispatch-ready packet, a successful native bootstrap, or product acceptance.
No VM, native mount, package installation, product listener or key was created
for N3. The planned beta remains not pledged; G01–G12 remain pending and optional
HTTP/3 remains disabled and nonblocking.

## Preserved N2 v4 failure

The exact approved N2-v4 packet used source commit
`ad7b3ecea8f83af4b3ade1276221b7d1fae7f1fd`, tree
`127d68f9b22c6cee7faf73acd2b850ee997621df`, and manifest SHA-256
`054526c8a88c8df6f16e55c8447451646979ae6be9a0d740fce4f922585cfe59`.
It ran once from 23:05:40 to 23:07:34 UTC on 2026-10-18 (113.992 seconds), then
stopped at `N2_BOOTSTRAP_FAIL payload-source`. Installation and the context-bound
media receipt completed. Persistent bootstrap writes, first installed boot,
patches/packages, TLS keys and product cases were not reached. Approval is consumed.

The exact failed `mount` output was not retained. Frozen source required
`read-only` first, while pinned reference mount source emits `local` first.
That is a source-based likely explanation, not an observed runtime string or
proven exclusive cause. N3 preserves that distinction.

The [original outcome](evidence/n2-result/n2-v4-outcome.json),
[serial output](evidence/n2-result/qemu.log) and
[independent teardown](evidence/n2-result/n2-v4-independent-teardown.json) are
copied unchanged. All 49 recorded process identities were absent, 47 owned groups
empty, no job handles remained, and input/work/run paths were removed. Five
unrelated VMs retained their recorded identities. Evidence was 88,825 bytes;
serial was 20,019 bytes. This observed normal-error cleanup does not qualify
abrupt guardian loss or hostile-worker isolation.

## Corrected source and meaningful evidence

Both phases share exact device/target/filesystem checks with order-independent
whole-token flags; payload read-only is still mandatory. A bounded raw snapshot
precedes failure. Real firmware root-listing and #211/#16 boot transcripts replace
invented setup text. Installed preflight verifies persistent config, media
context, public keys and interfaces before mutation. Failed producers cannot
pass by emitting plausible hashes, keys, inventories or process fields. Reboot
admission binds the patch list and context. OpenBSD zombie cleanup waits without
signals and requires subsequent absence. Public payload modes are deterministic
before ISO creation, with native consumer access still pending.

The [EDD](EDD.md), [TDD](TDD.md), [28-assumption dispositions](ASSUMPTIONS.md),
raw independent challenge ledger and assertion index document the finite review.
The command-closure audit binds the exact authenticated SMALL image inventory
and reachable RAMDISK/controller builtins, including `:`, `continue`, `cd`, `[` and
`echo`. Dated source references interpret behavior; they are not represented as
the exact release build checkout. Literal native replay, source-derived mount
rows and constructed key controls are labeled separately.

The final executor manifest is [reviewed-sources.json](audit/reviewed-sources.json),
SHA-256 `08315f6235e96f871fafa159be380cb2e9b8f1848eb466d1d0d338cf6758cd36`.
The [final offline receipt](evidence/final2/receipt.json), SHA-256
`b148de6e09c2ad0f77d5cbcfe2a51946dad5a41fc8a7f2253bfd23d6e0111884`,
binds all tested source/test files, interpreter and sandbox. All 51 tests passed
in 22.297 seconds; the envelope finished in 22.578 seconds with exit 0, no remaining
process-group members, no cleanup errors and the temporary run path absent.
The [test log](evidence/final2/tests.log) digest is
`b2f043fa043841b09411005108383b03195d0d027839c405052884ae5e036791`.

The reviewed envelope denies network and external user-file access, restricts
executables, limits wall/CPU/fd/file usage and samples aggregate temporary bytes.
The aggregate monitor is a watchdog, not a filesystem quota; no hard memory
isolation claim is made. Mac shell mocks establish branch behavior, not OpenBSD
execution. No Go product change was made, so prior Go checks were not rerun.

## Failed and intermediate checks retained

| Run | Outcome | Correction or limit |
| --- | --- | --- |
| first | 46 tests, 4 failures; cleanup confirmed | Dynamic heredoc needed a disallowed temporary file. Replaced it with pipe/read groups without relaxing the boundary. |
| review1 | 46 tests, 1 failure; cleanup confirmed | The test's global path translation changed literal installurl bytes. Narrowed translation while preserving the required bytes. |
| review2 | 47 passed; cleanup confirmed | Intermediate snapshot, before additional producer-status and builtin-closure corrections. |
| final | Envelope interrupted after 7.157 seconds; cleanup confirmed | Size monitor raced a disappearing mock file. Single lstat observation now tolerates only FileNotFoundError and never follows symlinks. This run is not a test pass. |
| final2 | 51 passed; cleanup confirmed | Final corrected source snapshot above. |

Each run's log/profile/receipt remains under [evidence](evidence/). Historical
N1/N2 source evidence is retained unchanged. Independent review is agent review,
not human approval and not native execution. The [final independent report](audit/n3-independent-review.txt) accepts only
source-only integration and leaves the full fixture held. Its
[JSON bindings](audit/n3-independent-review.json) have SHA-256
`1ad9ef0b22feed9e3e65279906640b1d0816101a0453b0897fa65432ec4917cb`.
The reviewer inspected the author-run receipts; it did not independently rerun
the tests or observe that offline process group. `make verify` and
`make standards-check` passed, including all 13 immutable standards blobs;
18 files passed static Python AST or shell syntax checks. These checks do not
execute or qualify native behavior. Authored source/document whitespace checks
passed; the unfiltered check reports whitespace in four verbatim upstream/log
files. Their exact hashes and preservation exceptions are retained in the
[whitespace receipt](evidence/whitespace-check.json); those evidence bytes were
not normalized.

## Still unknown; smallest next proposal

Actual N3 payload mount text, staged persistence across reboot, the three installed
public-key records and `_syspatch` readability after ISO creation are unknown.
Fresh patch/package/reboot behavior, native daemon ownership, config validation,
httpd log/query grammar, negative TLS output and product oracles remain open.
This is why the full fixture is held despite the passing offline suite.

The [discovery proposal](DISCOVERY.md) starts with one RAMDISK-only diagnostic
variant, omitting the Go build, packages, patch archives, listeners and TLS keys,
and stopping before first installed boot. A separately selected one-boot base
variant is required to learn installed-state/persistence/key access. Neither is
implemented as a frozen packet or approved. A dedicated finite entry, complete
diagnostic review and fresh exact-packet human approval must precede any run.
