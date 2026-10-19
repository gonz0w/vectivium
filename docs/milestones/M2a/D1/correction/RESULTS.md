# D1 correction results

The discovery-only correction is implemented and its current source passed the
bounded offline regressions. Native authority remains exhausted. No new guest,
acquisition, installed boot, product case or frozen-packet change occurred.

## Root cause and result

The literal v1 mount was `/dev/cd1c on /probe type cd9660 (local, read-only, norrip)`.
The mount command succeeded; the frozen flag allowlist rejected `norrip`, which
controls Rock Ridge interpretation independently of readonly state. That stopped
optional public records. A second collector defect discarded earlier valid blocks
when strict observation completion failed.

The corrected discovery checks exact unique source/path/type/local identity and
positive payload readonly without a writable conflict. It recognizes cd9660
norrip and labels other well-formed flags inconclusive after invariants hold.
Unknown or malformed text cannot supply a missing invariant. Unsafe required
mounts stop reads; an unsafe optional path blocks only dependent records.
Missing kernel/installed shape does not suppress independent safe observations.

The collector retains independently valid bounded records and framing errors.
Complete collection requires the ordered context envelope/receipt, phase-correct
records, exact inventory, successful required checks and command/cleanup envelope.
Interpretation completeness remains separate. Captured v1 replay recovers four
valid diagnostic records but still reports failed/incomplete collection; it never
rewrites the historical outcome or invents the missing optional records.

## Bounded source evidence

| Run | Result | Envelope elapsed | Cleanup |
| --- | --- | --- | --- |
| first | 41 tests passed | 70.811 s | Confirmed; run path absent |
| review1 | Syntax precheck failed before tests; indentation corrected | 0.351 s | Confirmed; run path absent |
| final | 44 tests passed | 159.421 s | Confirmed; run path absent |
| final2 | 46 tests passed | 147.538 s | Confirmed; run path absent |
| final3 | 47 tests passed | 140.539 s | Confirmed; run path absent |

Only `final3` binds the latest runtime/test sources. Earlier runs and the failed
syntax precheck are retained as history, not substituted for current evidence.
The [final log](evidence/final3/tests.log) and [receipt](evidence/final3/receipt.json)
cover literal captured output, constructed safety/unknown flag variants, missing
installed shape, per-path ancestry/overlay rejection, partial/malformed/duplicate/
nested frames, envelope order/phase membership, and existing serial/cleanup bounds.
Python/shell static syntax and the document checker also passed inside the sandbox.

Runtime/test manifest SHA-256: `de25f907ffb48b298d01285a48f204ecf9a3079462cc3f39f4029e748da85b69`.
Final receipt SHA-256: `b526bdc0cca655f0e695daae28299730a98754107418ca37c3f2fc0eed5187e4`.
Each of the 18 [source bindings](reviewed-sources.json) matches both current disk
and the exact final worker snapshot. The [offline envelope](evidence/offline-envelope.py)
retains the existing 300-second total / 240-second work / 90 CPU-second per-process,
fd64, 8 MiB/file and sampled 64 MiB aggregate limits. Network, user-home/signing-key
reads and source writes were refused by canaries; owned group absence and cleanup
were confirmed. This is not hard host-memory isolation or an OpenBSD execution.

All 13 pinned [standards hashes](standards-check.json) match. All 61 frozen-v1
payload entries and the original native evidence remain byte-identical. Full-fixture,
Go product and standards sources are unchanged. Four runtime discovery files
changed; remaining additions are focused tests, documents, licensed official-source
references and preserved evidence. Authored whitespace and final document checks
are required again before commit. Independent review is recorded separately after
binding this exact tested source; the author does not claim self-review is independent.

## Installer warning and remaining native gaps

[Official-source research](d1-correction-source-research.txt) supports one failed
early EFI-format attempt using an unresolved all-zero DUID. The reference prepare
path does not propagate every child failure, so later `done` text cannot prove
formatting succeeded. A later EFI installation path can retry after disklabel
setup. That path was not individually observed. The reference is dated official
source, not an asserted exact release-build checkout. No bootability or permanent
ESP-corruption conclusion follows from this warning.

The original attempt remains failed, with no installed boot and no optional public
install-state records. SMALL-shell/native behavior, actual installed public files,
final EFI state, bootability and product acceptance remain unverified. No source-only
check closes those gates. The independent native teardown receipt retains its
observation limits; this work does not strengthen historical process claims.

A new minimal RAMDISK discovery run is justified only if the still-missing public
install-state observations are needed next. It is unnecessary to prove this captured
parser defect and cannot establish bootability. It requires a new exact packet,
independent review and fresh human approval. No new packet, run, retry or expanded
full-fixture experiment is part of this correction.
