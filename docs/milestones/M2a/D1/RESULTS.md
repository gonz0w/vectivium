# D1 source-only preparation results

Historical v1 preparation record. See [native outcome and source correction](correction/README.md) for current state.

The finite discovery entry passes **36 offline tests**. A fresh exact-packet
human approval is still required before ISO acquisition or guest launch. No guest,
firmware copy, disk, package, key or live listener was created during this work.
Only a small immutable OpenBSD source text reference was downloaded for audit.
No native observation, product gate, beta or pledge claim follows.

## Source and test evidence

Entry base is PR6 canonical `b5d07103f13814a7a8376e6cb16ccda5486bbc5c`, tree
`84c83746e348d52d5771ebc1aaf4ae1827f4137c`. The [source/test manifest](audit/reviewed-sources.json)
SHA-256 is `1b047dcc29d4f7f41001857f6f9fb32f4de90c71f9b80c9786f40638d494d420`.
It binds all 14 runtime/test files. Every file matches the successful final
sandbox receipt. Full-fixture tools/tests, Go product code, standards pin and
all M1a/N1/N2/N3 historical evidence remain byte-identical to the base.

The [final receipt](evidence/final2/receipt.json) has SHA-256
`0a37b08dcd364df1acd0884afa6faf958d51215a42ee8c4a840ace55cc715e1d`; [test log](evidence/final2/tests.log)
SHA-256 `723aa18d2dd20a34878599d987f5eb06cdece33eeb55bb2eb287774d0312a770`.
All 36 tests passed in 29.322 seconds. The envelope completed in 29.576 seconds,
exit 0, remaining group empty, no cleanup errors, run path removed. No native or
product binary executed. The restricted [envelope](evidence/offline-envelope.py)
is a retained one-off test controller, not a qualified general suite backend.

| Run | Result | Interpretation |
| --- | --- | --- |
| first | 31 passed; cleanup confirmed | Initial source snapshot, before final drained-console/envelope regressions and timing retention. |
| review1 | 33 tests, one failure; cleanup confirmed | New end-to-end collection test exposed a constructed transcript missing command echo/newline between prompt and diagnostic records. Fixed the mock framing; did not relax the production parser. |
| final | 36 passed; cleanup confirmed | Semantic source complete; later Git whitespace check found an extra EOF blank line in verify_inputs.py. |
| final2 | 36 passed; cleanup confirmed | Removed only that EOF LF; refreshed source-bound audit and repeated affected suite. Final exact source snapshot. |

The finite [command audit](audit/command-closure.json) covers 13 external commands
and 15 shell builtins, including fixed MAKEDEV cd1 transitive commands. Removing
each required inventory entry is detected by the negative controls. Existing
exact-image availability records remain under N2; immutable dated primary source
supports options and syntax, not exact next-run output. The [supplement](audit/command-closure-supplement.json)
is a pre-final review observation with its then-current hashes. Retained
[ls.c provenance](audit/references/ls-provenance.json) binds the new complete
upstream text and license. [Static syntax checks](evidence/static-checks.json)
passed for the 14 runtime/test files. Final documentation/standards/whitespace
and independent review receipts are retained with this source before integration. The pre-whitespace independent report is retained as historical
evidence; the current raw report binds the final2 source. No test failure or
whitespace finding was converted to a passing result.

## Resolved decisions and remaining observations

The dedicated entry physically omits full-fixture build, patch, package, product
and installed-boot dispatch. It uses one ISO and the known installer geometry,
records bounded device/mount diagnostics before strict guards, and transports
27 exact records (3 setup plus 24 script). Optional unavailable files remain
observations. Readonly public files under /mnt may be inspected before boot;
there is no persistent bootstrap configuration staging or repair. After receipt
and fresh prompt, owned host stop/drain occurs without a guest reboot command.
Whole-console boot output and failed command/cleanup envelopes cannot yield
complete collection. Preparation/download timings survive an interrupted fetch.

An actual newly approved run must still observe raw mount/device output, exact
readonly flags and public install-state records. D1 cannot verify persistence
across reboot, runtime installed/firmware root mapping, _syspatch access, patches,
packages, daemon ownership, native syntax or product protocols/reload/rotation.
The prior missing-raw-mount diagnosis remains a likely source-based explanation,
not proof of N2's actual failing output. Full-fixture dispatch remains held until
the new observations are reviewed. Source-only review is distinct from human
approval and from an independent native teardown observation.

The [effect plan](EFFECTS.md) discloses one synthetic guest root password, normal
installer writes, one ISO download, resource/deletion/evidence bounds and no
retry/repair/extension. The frozen packet will bind canonical source commit/tree,
all executor/public metadata bytes and the exact approval request. No approval
receipt is manufactured by source preparation. Shared cache/image contracts
remain with the suite coordinator; D1 records no shared cache use.
