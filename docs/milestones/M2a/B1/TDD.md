# B1 behavioral qualification plan

These are required future observations, all unrun for B1. Bind case/context,
source/tool/input/config hashes, exact command/env, start/end/exit, stdout/stderr,
observed version/status/header/body and independent witnesses. Success requires
complete outputs and cleanup; unknown/skipped is never passed.

| ID | Required stimulus and independent observation |
| --- | --- |
| B1-01 input/capacity | Final immutable packet/unused authority, exact object/tool hashes, signature tamper-negative, absence/new owned job and fresh host capacity/unrelated identity continuity. Any mismatch stops before guest launch. |
| B1-02 installed boot | Actual firmware disk listing and release GENERIC#211, correct root/readonly payload/context, persistent service/mirror file hashes, all three exact native public keys and no external NIC. Retain EFI warning separately; boot observation cannot certify every ESP byte. |
| B1-03 patch/package | Native `_syspatch` access and signature producer statuses pass; exact 31 applicable patch IDs, post-patch GENERIC#16 and unchanged inventory, seven exact signed packages/linkage/flags. No traffic on failure. |
| B1-04 pristine | Exact CLI check/render result and byte-exact frozen candidate; HAProxy syntax check passes. Start that unchanged config and prove separate forced h1.1 and h2 requests, curl exit 0, exact observed 1.1/2, HTTP 200, empty stderr, exact origin body and fresh per-request nonce in the independent origin log. H2 fallback fails. Unknown Host returns 404 without origin witness. |
| B1-05 instrumented TLS | Retain pristine/instrumented config byte diff; only add diagnostic frontend ALPN header. Validate and pass both protocol positive controls before separate wrong-CA/wrong-name cases. Each negative requires curl 60, exact reviewed trust/name diagnostic class, zero HTTP/body, matching context/config and no origin request. Timeout/connect/general handshake errors are inconclusive. |
| B1-06 fixture mTLS | Stop/reap earlier HAProxy; only further change frontend ca-file/verify-required in a retained config. Valid-client h2 positive first. Missing/wrong-client negatives require reviewed certificate-required/untrusted-client alert and explicit exit 35/56 allowlist, zero HTTP/body and no origin witness. Generic nonzero exit is insufficient. This does not implement product auth policy. |
| B1-07 budget/failure | Every producer/export status checked separately; malformed/truncated/stale/duplicate context, unknown prompts/identity, resource or wall/work cutoff stops dependent work. Fixed captures and explicit shell if/fail assertions; no repair/retry/extension to manufacture success. |
| B1-08 teardown | Guest children/listeners absent and clean halt where reachable, then every recorded host identity/group/handle absent before scoped deletion; independent observer confirms disposable subtrees absent and unrelated VM continuity. Retain any uncertainty and quarantine on ambiguity. |

The pristine candidate has no synthetic ALPN response header; do not demand or add
one to make B1-04 pass. Separate phases bind different contexts/config hashes and
fresh evidence directories. The existing reviewed native oracle library is a
source baseline; final packet review must bind the exact code actually used.
Producer command failure cannot masquerade as an empty successful capture or a
negative TLS result. Public logs require bounded safe export; never export private
key material, guest credential hashes, entropy/seed state or core files.

Before native request, independent offline controls must falsify each acceptance
condition: h2 fallback, wrong origin body/nonce, stale positive control, missing
artifact, forged/mismatched context, failed key/hash/inventory producer, ambiguous
TLS diagnostic and surviving cleanup identity. Source tests run only in the
existing bounded deny-network Mac envelope; no real native interface, listener or
key is created by testing mocks. Passing those tests permits source review only.

No case qualifies backend h2, gRPC/WebSocket/streaming, full reload/drain/recovery,
ACME rotation, helper authorization, WAF framing/peer identity/backend isolation,
standalone installer, current package security or whole M1/M2/beta. Report exact
subcases and remaining gates; retain original failures without rewriting them.
