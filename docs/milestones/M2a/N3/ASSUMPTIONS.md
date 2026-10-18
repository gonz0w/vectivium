# N3 bootstrap assumption dispositions

This is a source correction, not a dispatch-ready fixture. The preserved
[independent challenge ledger](audit/n3-bootstrap-challenge-ledger.txt) records 28
material assumptions. The dispositions below distinguish implemented corrections
from outputs that still need native discovery.

| ID | Disposition and remaining limit |
| --- | --- |
| C01 | Both mount checks share a strict set parser; read-only is mandatory regardless of option order. N2's missing raw mount output prevents an exact runtime diagnosis. |
| C02 | Exact source, target and filesystem are required. Only an optional 16-hex disklabel annotation on `/dev/sd0a` is accepted; aliases and duplicate targets fail. |
| C03 | Command availability is checked against the authenticated RAMDISK image. N2 observed the device receipt and successful mount command, but not its raw mount listing. |
| C04 | Exact staged hashes/readback remain required. No N2 persistence write occurred. |
| C05 | Firmware parsing now uses retained native root-listing output and complete `bsd`/`etc` entries. A listing does not prove installed file content. |
| C06 | Replay uses actual installer and installed-boot spans. New N3 protocol receipts are specified controls, not captured native successes. |
| C07 | First boot can check patch availability before the payload is mounted and creates private SSH/iked/isakmpd keys even with sshd disabled. Future scope must disclose this. |
| C08 | Exact historical release builds are GENERIC#211 before patches and #16 afterward. Synthetic #13 expectations were removed. |
| C09 | Installed preflight checks both persistent config hashes and context before mutation. Patch mode no longer repairs installurl silently. |
| C10 | All three public key payloads must be nonempty and equal the pinned references; producer errors fail. Exact installed native key records remain uncollected. |
| C11 | Native `signify -Vz -p ... -x archive -m /dev/null` succeeded historically; `/dev/null` is the verified-message destination. Fresh inputs still require verification. |
| C12 | The local mirror's exact 31 non-X patches out of 34 archives are historical evidence. Nonzero/no-change/reorder-kernel outcomes cannot silently pass or retry. |
| C13 | Payload directories/files receive deterministic public modes before ISO creation. Actual ISO modes and `_syspatch` readability remain unobserved. |
| C14 | Seven exact package names are retained historical output. Package scripts and a fresh ABI closure remain native concerns; package installation is not a service-start instruction. |
| C15 | Only the observed `lo0`, `enc0`, `pflog0` interface set passes. No NIC does not imply absence of base daemons or PF. |
| C16 | No global noglob setting remains. A regression verifies the seven-package glob still expands after preflight. |
| C17 | Mount/hash/key/inventory/process producers propagate failure independently of comparison or trimming. Plausible stdout with nonzero status is tested. This does not qualify every later product oracle. |
| C18 | OpenBSD zombie birth may be `-`. A captured shell child is waited without a signal, then must be freshly absent; a still-present recycled zombie fails. |
| C19 | Real native daemon parent/child ownership is still unknown. Parent/listener disappearance alone does not establish complete descendant cleanup. |
| C20 | The proposed httpd prefork, custom log and nonce-query grammar remain unobserved. |
| C21 | The rendered HAProxy configuration still needs native syntax validation. A fixed sleep is not a readiness oracle. |
| C22 | Pristine-origin, sentinel and no-bypass product oracles remain unobserved. |
| C23 | Exact fresh curl negative TLS/mTLS exit, stderr and metrics remain unknown. Generic failure cannot replace the narrow expected classifier. |
| C24 | Guest key generation and clock validity remain native gates. Never export private key material. |
| C25 | Early bounded mount/device/platform diagnostics precede assertions. Failures before the full guest export trap still require serial evidence; no success receipt is fabricated. |
| C26 | N2 preparation was observed. Historical package/tool pins are not current shipping security approval. |
| C27 | N2 normal-error teardown was independently observed. Abrupt guardian loss has mock evidence only; RSS is a watchdog, not isolation. |
| C28 | Backend h2/gRPC, WebSocket, ACME persistence/rotation, reload/drain/rollback, optional H3 and other product gates remain unqualified. |

The [release replay](../../../../tests/native_fixture/release-output.json)
contains literal CR-normalized spans from the retained M1a console, with original
source digest. Its payload mount line is explicitly source-derived; matching key
payloads in tests are explicitly synthetic. Neither is native acceptance.

The source references use OpenBSD revision
`d1c68a1e3f18d26699de3e99e0ae2a928434d823`, a dated implementation reference, not
an asserted exact release build checkout. Actual image hashes and the extracted
command/builtin inventory establish availability separately. Reference license
headers are preserved. The [reference provenance](audit/challenge-reference-provenance.json)
and [guard inventory](audit/guard-inventory.json) are review aids, not formal
proof of completeness. The latter indexes assertions in the frozen source so
future changes can be reconciled with this audit.

The smallest next evidence collection is described in [DISCOVERY.md](DISCOVERY.md).
No native run is approved by these corrections or passing mock tests.
