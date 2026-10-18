# Traceable acceptance gates

All product gates are **not run**. This table specifies future acceptance, not
test results. [Machine-readable status](acceptance.json) carries the same IDs.
Evidence must bind requirement/design/test ID, source base/head/tree, standards
pin, package/environment/input digests, command/exit/start/end, observed result,
failure artifacts, reviewer identity and owned-resource cleanup. Unknown/skipped
is never passed. Numeric budgets are set before each milestone's experiments.

| Gate | Requirements / entry | Required independent observation | Current state |
| --- | --- | --- | --- |
| G01 | RP-01, RP-04 / M1 | Exact release/arch/package closure, verified provenance/linkage/flags and real feature readback; coherent ports channel | Not run |
| G02 | RP-02, RP-03 / M2 | Host/path/default deny, malformed/ambiguous config rejection, pools/health, frontend and backend h2 ALPN with independent origin witness | Not run |
| G03 | RP-03, RP-04 / M1→M3 | h3-only client plus UDP capture/counters and backend witness, blocked UDP must fail h3-only; explicit h2 fallback separately; 0-RTT rejection; gRPC unary/bidi/long streams/cancel/trailers, concurrent h2 streams, WebSocket upgrade and lifetime/reload | Not run |
| G04 | RP-05 / M2 | Correct TLS identities succeed; wrong SAN/SNI, unknown/expired CA, missing/wrong client certificate fail on frontend/backend policies; no insecure retry or silent trust bypass | Not run |
| G05 | RP-02, RP-06 / M2 | Deterministic validate/stage/apply, conflicting writers/stale generations and invalid config rejected; reload with active streams, drain deadlines, forced close reported, old/new worker ownership and rollback observed | Not run |
| G06 | RP-05, RP-06 / M2 | Issuance/renew/import/rotation/restart/backup restore, key/chain mismatch and expiry failures, in-memory/disk divergence; crash/fault at every durable/service boundary, recover last usable generation without account/key loss | Not run |
| G07 | RP-07 / M2 | Helper rejects unauthorized callers, unknown verbs, arbitrary paths/commands, symlink/race/size abuse and replay; bounded operations and secret-free audit; verify privilege ownership | Not run |
| G08 | RP-08 / M3 | Keyboard/no-JS route/cert/pool/recovery tasks, visible focus, light/dark, reduced motion, labels/errors and assistive-tech checks with browser/version evidence | Not run |
| G09 | RP-01, RP-06, RP-08 / M3 | Standalone install/upgrade/remove/restore; bounded CPU/memory/fds/sockets/disk/workers; normal/fail/timeout/interrupt cleanup removes only owned resources; preserves unrelated fixtures and persistent certificates by policy | Not run |
| G10 | RP-09 / M3 | WAF-required path receives every request or fails closed on unavailable/unhealthy WAF; no direct-origin fallback; spoofed forwarded headers rejected, DNS/SNI associations and PF ownership contracts enforced | Not run |
| G11 | RP-10 / M4 entry | Exact source/dependency/license/advisory inventory, operations/recovery docs, security review and signed/DCO identities; no unapproved dependencies/publication; explicit not-pledged wording | Not run |
| G12 | RP-10 / M4 | Source-bound homelab soak and recovery within preset budgets, G01–G11 reviewed, failures retained, owner acceptance; beta states not pledged | Not run |

No source-bound runtime receipt exists. Documentation consistency is a separate
foundation check and cannot change any row to passed. Independent review has not
occurred. A second pass by the implementation author is recorded as self-review.
