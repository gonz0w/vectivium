# B1 installed-boot and H1/H2/TLS qualification proposal

Status: **review proposal; no execution approved**, 2026-10-19. The owner requested
a fresh bounded proposal after D1v2, with ordinary source PR/review authority.
This is a new request, not reuse of D1/N1/N2 approvals. No VM, acquisition, build,
listener, mount, key or cleanup was performed for this proposal.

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

The effects/inputs are finite and hash-bound here, but **this is not a launcher**.
The held full executor still needs the source-only changes and final preparation recipes and generated-artifact
readback gates listed in EDD before an approval-ready packet can exist. Do not
approve unresolved executor source. Approval must bind the exact build/media
recipes and inputs; generated hashes are recorded during approved preparation
and independently rechecked before guest launch, never fabricated in advance. Those are ordinary engineering
work; they do not require a user architecture choice. A later human approval must
name the final source/manifest and exact effects, including owned logical deletion.
This proposal has no countdown while waiting for review. The proposed launch
window is seven days after explicit approval, with fresh admission immediately
before execution and a separate 60-minute runtime clock starting at preparation.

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
