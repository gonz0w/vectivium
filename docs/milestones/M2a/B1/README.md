# B1 installed-boot and H1/H2/TLS qualification proposal

Status: **review proposal; no execution approved**, 2026-10-19. The owner requested
a fresh bounded proposal after D1v2, with ordinary source PR/review authority.
This is a new request, not reuse of D1/N1/N2 approvals. No VM, acquisition, native cross-build,
listener, mount, key or cleanup was performed for this proposal.

- [Source corrections, review findings and offline results](RESULTS.md)
- [Exact proposed effects and timing](EFFECTS.md)
- [Design, sequence and stopping rules](EDD.md)
- [Behavioral test/oracle plan](TDD.md)
- [Machine-readable limits](proposal.json), [immutable public inputs](inputs.json)
  and [source baseline](source-baseline.json)
- [Retained D1v2 public records](evidence/d1-v2-discovery.json) and
  [sanitized independent-observation summary](evidence/d1-v2-summary.json)

D1v2 completed 27 diagnostic records in 58.097 seconds, ending at 01:38:09 UTC on
October 19; its separate read-only final observer checked cleanup at 01:39:55–56.
The payload mount was cd9660 with `local, read-only, norrip`, and the three public
key hashes matched the pinned references. Installed public files and kernel
metadata were observed under /mnt. The original early all-zero-DUID newfs_msdos
warning remains recorded. No GENERIC installed boot occurred; final ESP/FAT/EFI
health, persistence, patch-consumer access and product behavior were not observed.
The old approval is consumed. These records remove the need to repeat D1 merely
to rediscover its now-known mount/key facts.

The next useful experiment is one fresh ARM64/HVF fixture with two planned
installed boots in the same guest: first release boot, then one post-patch reboot.
Gate traffic on actual boot/config/key/package/ABI readbacks. Test pristine CLI
rendering through HAProxy validation, explicit frontend h1/h2 delivery, exact
negative trust/name classes and fixture-only mTLS controls. It can establish
bounded functional evidence on the historical release package; it cannot qualify
a current secure shipping target or close whole G01–G12 gates.

The finite executor corrections and offline replay are now complete; see
[results](RESULTS.md). This remains an unapproved proposal. The final canonical
source/tool/input/recipe packet and independent whole-packet review are prepared
separately before any human execution request. No placeholder generated binary
is approved: exact build/media recipes and source are frozen, then generated
hashes are observed and independently read back during later approved preparation.
No user architecture decision blocks source review. The human must separately
approve the exact final effects, including future owned logical deletion. The
seven-day maximum launch window is consistent with the pinned policy and remains
a proposal until explicitly chosen; fresh admission and the original 60-minute
runtime still apply. Nothing here creates that approval.

## WAF dependencies returned to the coordinator

B1 uses only the existing explicit `inspection=none` model for isolated synthetic
traffic. It creates no required-WAF bypass and implements no inspector contract.
The network owner must settle: authenticated peer identity and connection lifetime;
HAProxy normalization/framing limits and which layer rejects ambiguity; request,
body, response and deadline limits; fail-closed verdict/error behavior; forwarding
header trust; and backend reachability/ownership that excludes direct-origin
fallback. Its reviewed source contract and tests must be adopted by Vectivium
before required inspection can render/apply. Parsed-header counts alone cannot
prove strict admission of raw framing. WAF #120/#121 do not supply runtime evidence
for these Vectivium obligations. No overlapping WAF file/contract was edited.


Coordinator update: Aegvium draft #122 at ace89cc proposes TLS 1.3 role identities,
HTTP/1.1 ALPN, an 8192-byte pair descriptor, a 104-byte preflight, fresh startup
generations and exact request fidelity. It is pending independent source review.
Vectivium must not treat it as implemented inspection or enable required-WAF.
Compatibility review must distinguish client-facing h2 from the proposed internal
h1 inspection hop, compare role/SAN/trust and ALPN admission on both peers, frame
and authenticate the descriptor/preflight without deadlock or bytes interpreted
as HTTP, bind route/request/verdict to fresh generations, and prove fidelity after
HAProxy normalization or explicitly reject transformations. Descriptor/preflight
caps do not bound request bodies, streaming or concurrent work. Network backend
isolation, deadlines and fail-closed restarts/transport errors remain mandatory.
No proposed protocol byte layout or WAF source is changed here.

## Superseding preparation direction, 2026-10-22

The owner adopted the [prospective baseline and retained-artifact direction](../B1-retained/README.md). It supersedes this proposal's pending historical DCO/proof-scope choice and proposed logical deletion. Old source/effects/results remain historical and unchanged; old finish/assembly paths are not retained-mode executors. No native run or deletion is approved. Remaining source, exact-head replay, custody/resource evidence, complete packet review and fresh execution authority are explicit in the new plan.
