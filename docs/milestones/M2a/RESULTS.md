# M2a result — working offline model preview

Source base: `4d282c5b90fc523755c8876669a160a0fb8337e1`. Dedicated branch:
`feat/offline-plan`. [Entry design](EDD.md) and [behavioral specification](TDD.md)
preceded implementation. This is useful preparatory M2 work; M1 did not pass and
no full M2 entry/acceptance is claimed. Historical M1a source/results are unchanged.

## Delivered behavior

The stdlib-only Go CLI now checks or renders one bounded stdin model. A valid
model produces deterministic HAProxy candidate text with exact host routing,
unknown-host deny, frontend h1/h2 and explicit upstream CA/SNI/identity checking.
No certificate is read. Unknown/ambiguous JSON, unsafe paths/addresses, missing
trust or explicit inspection policy and unsupported features fail before output.
This is candidate generation, not admission or an actual running proxy. Backend
connections in the preview are HTTP/1.1; backend h2/gRPC remains a native gate.

No file store, service, management listener, helper, arbitrary command/config,
stage/apply/recover verb, auth mechanism or HTTP/3 behavior was added. Required
WAF routes cannot be rendered until the non-bypass contract is implemented.
The example paths/timeouts are preview inputs/defaults, not final installer,
certificate-store or performance decisions. Independent product installation
remains a requirement; this slice adds no dependency on another suite product.

The future [protocol/TLS cases](../../../tests/native/README.md) replace the weak
HTTP/1.1 assertion and generic nonzero curl acceptance. They retain per-case exact
exit, stderr, HTTP version/status, headers/body, arguments and context/target.
Trust/name failures require the intended diagnostic; expiration, timeouts and
generic transport errors cannot masquerade as wrong trust. mTLS requires an
explicit certificate-alert class. Positive control artifacts are rechecked in the
same fixture/config context; missing artifacts are inconclusive. No native case
was executed, so actual curl/LibreSSL messages remain unqualified. Upstream 503
tests still need an actual engine TLS reason before a specific classification.

## Portable TDD and independent review

Installed Go 1.27.0 (darwin/arm64), no third-party modules, CGO disabled, toolchain
auto-download/network disabled. Development use is not shipping security approval.
The [final receipt](evidence/final/receipt.json) binds the frozen tested source and
logs. All final source hashes were checked against the integrated source. Tests
exercise the real compiler/CLI dispatcher and shell oracle library, with fake
curl and in-memory synthetic inputs, not a duplicate classifier implementation.

- Red: refused-access canaries passed; meaningful valid-flow/compiler/CLI/oracle
  tests failed against stubs. The red output is preserved.
- Green: three package test suites, vet and gofmt checks passed. Final tests cover
  exact bounds, alias/injection cases, deterministic routing, I/O failures and
  falsified/missing TLS evidence. Parser fuzzing passed 39,497 executions; its
  requested 3-second mutation window included approximately 61 seconds total
  worker termination/minimization. The 5-minute outer deadline remained enforced.
- Independent agent review found and verified fixes for Go's case-insensitive
  JSON field aliases, Unicode case folding, missing artifacts treated as empty,
  loose trust classification and lifecycle/test gaps. Its [raw report](evidence/independent-review.txt)
  is retained verbatim. This is not independent human or native/security review.

Execution used a temporary deny-default Mac sandbox with frozen read-only source,
private HOME/cache/temp, minimal environment, no credential/agent inheritance and
no network access. Synthetic outside-read, outside-write, source-write and network
refusals were observed before tests. Metadata/existence/system runtime reads were
permitted; user-file content and other-repository content were not. No general
hostile-worker qualification, hard memory isolation or suite scheduler integration
is claimed. The 1 GiB aggregate output abort is a sampled watchdog, not a hard
global quota; per-process CPU/fd and per-file limits supplement the wall deadline.

Failures remain visible: initial sandbox startup aborted before candidate tests
because the system runtime needed a root-directory read (diagnosed using only
system true); the next red run passed the boundary checks. First green tests/vet
passed, but fuzz needed Go's documented 100 MiB shared-memory file, exceeding the
64 MiB per-file limit. Subsequent fuzz alone used 128 MiB per-file allowance under
the unchanged aggregate watchdog. No network/credential permissions were relaxed.
The intermediate review-fix run also passed; final rerun was justified by the
reviewer's last missing-artifact regression. Earlier results are not relabeled.

## Cleanup and remaining native request

Final portable run: 21:27:00–21:28:26 UTC, before deadline 21:32:00 UTC. Each owned
process group was reaped and observed absent; private run/cache/temp/canary state
was removed. All five recorded portable attempts retain only bounded logs/profile/
receipts, including failures. No VM, real TLS key, listener, installation, host
security setting, service/firewall mutation, deployment or public release occurred.
The temporary sandbox profile affects its child process only. It is retained as
historical test coordination source, not a new Codevium/general CI implementation.

The next useful native request is **one new disposable offline OpenBSD 7.9 ARM64/
HVF fixture**, 1 CPU, 1 GiB guest RAM, 8 GiB disk, at most 60 minutes including
preparation/cleanup, at most 1 GiB complete input staging. Revalidate exact official
release media/patches and the same seven package closure before dispatch. Stage a
reviewed cross-compiled OpenBSD CLI without installing a guest compiler; check
target/toolchain compatibility and immutable hashes before requesting execution.
Create only guest synthetic TLS keys and TCP loopback services. Exercise the actual
CLI output through `haproxy -c`, then strict h1/h2 delivery and the corrected
negative TLS/mTLS oracles; record exact diagnostics and clean owned state. No
external guest networking/host forwarding/UDP/ACME accounts. This request has not
been granted or run. Release HAProxy 3.2.15 remains functional-only evidence and
does not settle the current secure shipping package target.

Before that request is actionable, freeze the exact next native EDD/TDD/input and
capacity/ownership packet; do not infer permission from this result. No further
source-only development requires a VM. Continue management model work without
claiming helper/persistence or full lifecycle behavior. G01–G12 remain not-run;
O01 remains disabled/nonblocking and beta remains not pledged.

## Local delivery and publication status

Source and evidence are delivered on the local `feat/offline-plan` branch.
Automatic approval review rejected remote publication of this new source payload
because current approval does not cover it. No source-branch push executed.
Publishing this reviewed source/evidence branch to the existing private
`gonz0w/vectivium` destination requires explicit approval. The unaffected local
source work and signed commit can be completed without a remote mutation.
