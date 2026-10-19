# B1 finite design and dispatch prerequisites

Status: source/evidence review proposal only. No launch command or approval receipt
exists. Base is signed canonical acd5c337230eab11cc65e15b812c9f334e72b49b, tree
fe845b40566b09e616f1bda0f49eeb76388709a7. The [baseline manifest](source-baseline.json)
binds relevant current sources for audit; it does not qualify the held executor.

## Evidence used and sequence selected

D1v2's exact public records show safe RAMDISK/installed/payload mounts, including
cd9660 norrip, and all three public release key hashes. That supports source
correction and removes an invented unknown from preparation. The unchanged early
EFI warning and absent installed boot require an observed boot gate; no repair
may be inferred from installer completion. Do not repeat D1 or assume sd1 mapping
from a previous guest without the finite observed firmware listing check.

1. Before execution approval: implement/review only the finite source corrections
   below, execute bounded offline replay in the existing deny-network envelope,
   and freeze final canonical source/tree, full packet and exact preparation recipes.
2. After exact approval: start absolute/monotonic 3600s clock before preparation;
   verify unused approval/manifest, clean source, absent job, existing tool pins,
   fresh capacity/unrelated identities and independent final-observer readiness.
   Verify outer ISO signature with explicit pinned reference and tamper-negative
   control. Acquire only exact listed missing objects within the staging bound.
3. Build the stdlib OpenBSD/arm64 CLI with the pinned Go toolchain, auto-download/
   network/cgo disabled and private bounded caches. Copy immutable public inputs
   into one owned read-only payload ISO, with byte/hash inventory and source map.
   Fixed build: `go build -p=1 -trimpath -buildvcs=false -ldflags=-buildid=`
   for `./cmd/vectivium`, GOOS=openbsd, GOARCH=arm64, CGO_ENABLED=0,
   GOTOOLCHAIN=local, GOPROXY/GOSUMDB=off, GOENV/GOWORK=off, GOMAXPROCS=1,
   private HOME/TMPDIR/GOCACHE/GOPATH and no inherited credentials. Require
   ELF AArch64/OpenBSD header and `go version -m` metadata, record complete
   hashes/sizes and independent media inventory before launch. This checks
   provenance/target format; it never runs the binary on the host.
   No host mount, native binary execution or shared-cache mutation. Check total
   actual staging <= 1 GiB; failure stops rather than expanding the cap.
4. Launch one 1 CPU/1 GiB no-NIC guest, with the exact installer answers and known 8 GiB
   geometry. Capture installer/EFI warning completely within serial bound. At
   the installer shell, collect bounded real mount/device/context/public key and
   installed-shape evidence before any persistent bootstrap write. Match D1v2's
   required invariants; incidental norrip does not invalidate readonly. Unknown
   unsafe identity, unrecognized consequential output or absent prerequisite stops.
5. Stage and independently read back exact guest service-disable/local mirror
   files. Require context-bound receipt and fresh prompt before the first planned
   reboot. Select the installed disk using the finite firmware directory listing;
   verify actual release GENERIC#211 banner, root/mounted payload, config hashes,
   release public keys and no-NIC interface inventory. This is the bootability/
   persistence checkpoint, not a result inferred from a printed installer marker.
6. Before patches, require exact public-key equality and native `_syspatch` access
   to readonly local signed manifest/archive paths with producer status retained.
   Apply the fixed patch set, record exact inventory, sync and make the second
   planned reboot only after the context/patch-hash receipt. Require expected
   patched GENERIC#16 and inventory readback. Install only the seven fixed local
   signed packages; require exact versions, dependency closure, linkage and build
   flags. Failed installed-state/package/ABI check prevents traffic.
7. Run CLI check/render on frozen model; compare byte-exact independent expected
   candidate, capture exit/stdout/stderr/hash. Validate pristine candidate with
   the exact installed HAProxy. Run the [three phases](TDD.md) sequentially, stopping
   and reaping the prior HAProxy before each replacement; one httpd origin remains.
   No reload/stream/recovery/backend-h2 claim or expansion is included.
8. Stop owned work at 2700s or on any failure/inconclusive observation. Export only
   fixed bounded public files and redacted diagnostics, retaining source/context/
   config/exit bindings. Clean up per [EFFECTS](EFFECTS.md) and independently observe
   teardown within the total 3600s. No retry, second cold launch, reset, repair or
   deadline extension.

## Required packet engineering gates (source corrections now evidenced)

- Correct the held full-fixture bootstrap mount interpretation using D1v2's
  required invariants and exact literal output. Do not copy a discovery-only
  permissive interpreter into a write/bootstrap decision. Retain real diagnostic
  data on failure; fail on conflicting readonly, source/type/path or ancestry.
- Update only the finite B1 job/context/sequence and literal installed-state gates;
  audit RAMDISK command availability and complete future command closure. Do not
  execute old host.py, copy an old approval file or modify frozen historical packets.
- Replay the entire captured D1v2 transport, plus changed/unsafe mount/context/key/
  producer cases, no persistence-before-readback, firmware mapping and expected
  two installed banners. Mocks/source interpretations remain separate from native
  observations. Include failure, cancellation, guardian loss, zombie/reaping,
  late output and every cleanup finalizer under owned bounded portable checks.
- Freeze actual source commit/tree and all packet files, models, expected config,
  command/env allowlist, tool/firmware/public verification bytes, input objects,
  generated CLI and payload ISO hashes/sizes. Generated hashes are intentionally
  absent now; do not invent them or call this proposal dispatch-ready.
- Obtain independent whole-packet review after source fixes/tests. Review must
  include effects, bootstrap/EFI interpretation, trust/patch consumers, TLS
  classification, negative controls, capacity and cleanup. Then obtain a new
  human approval bound to that final immutable packet and exact owned deletion.

These tasks are engineering decisions already inside the requested proposal;
there is no new product-architecture choice to ask the user now. Native execution
and exact target/cleanup permission remain a separate final approval. The corrected source has [offline evidence](RESULTS.md). The final immutable
packet, independent whole-packet review and fresh explicit human approval remain
prerequisites to execution. No native gate is waived.

## Trust and evidence limits

[Immutable objects](inputs.json) retain the historical release identities and
existing reference-key trust limits; no independently obtained trust anchor is
claimed. Validate each signed native consumer using the installed exact release
key before patches/packages. No unsigned fallback, key replacement or live mirror
update may make a failed check pass. Package3.2.15 evidence is functional-only;
current advisory/channel/secure-shipping selection remains a later decision.

Pristine product rendering is distinct from fixture-only ALPN and mTLS transforms.
Actual curl/LibreSSL diagnostics must match the reviewed exact allowlist. Unexpected
native spelling is retained as inconclusive and stops the single attempt; do not
edit patterns during the run. Partial bootstrap/traffic/cleanup observations remain
partial. Whole G01–G12, standalone installation, helper/persistence, certificate
lifecycle, WAF integration, backend h2/gRPC/WebSocket, performance/homelab and beta
acceptance are outside this packet. HTTP/3 remains disabled/nonblocking; beta is
not pledged. This official-artifact fixture does not qualify hostile workers.
