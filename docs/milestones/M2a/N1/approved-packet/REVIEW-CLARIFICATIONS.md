# Historical v1/v2 review context and current v3 clarification

The numbered text below records the prior conditional proposals. V3 supersedes
the missing-executor limitation: executor/ contains the exact source and runbook
for pre-approval static review. No code may change under the approved manifest.
No approval, build, fixture, input download or VM has occurred for v3.

# M2a-N1 review clarifications

This addendum binds the immutable base proposal manifest
`1f300f4415bfaf1adafd0f4dafd378476a5ef69450619ccfb88b7efed65a37e1`.
It does not change product source commit
`cac8e0ba250f62bcfc34d873489a5d8d8f63e374` or increase effects/budgets.

1. In packet.json, `effects.new_guest_packages=false`, and in inputs.json,
   `new_guest_packages=[]`, mean **no additions beyond the seven listed exact
   official packages**. A fresh guest still installs all seven: HAProxy 3.2.15,
   PCRE2 10.44, bzip2 1.0.8p0, curl 8.19.0, ngtcp2 1.22.1, nghttp2 1.68.1 and
   nghttp3 1.15.0. Their frozen archives total 10,761,544 bytes. No Go/compiler
   package is installed inside the guest. Curl's QUIC libraries are existing
   official dependency closure; no UDP test or additional engine is authorized.

2. The immutable base packet is a **conditional preparation-and-one-run approval
   proposal**, not a runnable launcher or a dispatch authorization. Before any
   launch, separately review and hash-bind the actual fresh coordinator, guest
   bootstrap, CLI/config custody and explicit Phase A assertion code. The copied
   old supervisor cannot run against its historical path/deadline. Missing source
   review, unknown inputs, incompatible binary or failed admission blocks launch.
   Materialization is allowed only after explicit approval and counts against the
   single 60-minute clock and 1 GiB simultaneous staging/build/download bound.
   Review cannot broaden the frozen product source, package set, network effects,
   resource budget or native cases; a material deviation returns for approval.

3. Default-deny's body oracle concerns only the **current unknown-Host response**:
   exact exit/status and absence of the origin witness in that response body.
   To additionally claim no origin request, retain a bounded before/after HTTPD
   access-log byte delta or a per-case nonce that cannot match previous positives.
   Never search the whole log for a witness after positive requests. If that
   origin-log oracle is unavailable, record origin-request absence as inconclusive;
   a 404 body alone must not be promoted to a stronger WAF/bypass claim.

4. Prior independent agent review is complete for the source compiler's lexical
   escaping/closed schema and meaningful portable assertions/diagnostic handling.
   Supplemental static packet checks confirmed all 29 manifest entries, Git blob
   identities and precisely disclosed pristine/instrumented/mTLS config diffs.
   Native HAProxy syntax, actual wire TLS/ALPN/diagnostic behavior and the new guest
   integration are still unrun. This is not independent human/security acceptance.

5. Source publication remains pending and separate. No push, build, product/fixture
   execution, network acquisition, guest key creation or VM launch occurred during
   packet preparation. The owning repository is clean on its unchanged local
   `feat/offline-plan` commit. Existing product/native gates and not-pledged status
   remain unchanged.


Verification-input completeness update (v2): all retained base manifest/signature,
base/package public references, historical verifier source and syspatch public
reference now accompany the packet under verification/. The syspatch reference
record matches M1a's receipt; exact native key-record comparison remains mandatory
after authenticated base boot. These are additional small cached verification
inputs, not additional network download objects/packages. The 43 acquisition/cache
objects and 667,283,801 missing bytes remain unchanged. The helper/preparer are
historical source references; their top-level research/old-job flows must not run.
