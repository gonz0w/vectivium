# Traceable acceptance gates

All product gates are **not run**. This table specifies future acceptance, not
test results. G01–G12 cover the required HTTP/1.1/HTTP/2 baseline; O01 is a separate
optional HTTP/3 lane, disabled by default and excluded from beta acceptance.
[Machine-readable status](acceptance.json) carries the same IDs.
Evidence must bind requirement/design/test ID, source base/head/tree, standards
pin, package/environment/input digests, command/exit/start/end, observed result,
failure artifacts, reviewer identity and owned-resource cleanup. Unknown/skipped
is never passed. Numeric budgets are set before each milestone's experiments.

| Gate | Requirements / entry | Required independent observation | Current state |
| --- | --- | --- | --- |
| G01 | RP-01 / M1 | Exact release/arch/package closure, verified provenance/linkage/flags and required h1/h2 feature readback; coherent ports channel; QUIC capability is not required | Not run |
| G02 | RP-02, RP-03 / M2 | Host/path/default deny, malformed/ambiguous config rejection, pools/health, frontend and backend h2 ALPN with independent origin witness | Not run |
| G03 | RP-03 / M1→M3 | Explicit h1.1 and h2 client/upstream observations with independent origin witness; gRPC unary/bidi/long streams/cancel/trailers, concurrent h2 streams, WebSocket upgrade and lifetime/reload; optional h3 absent/disabled does not affect this gate | Not run |
| G04 | RP-05 / M2 | Correct TLS identities succeed; wrong SAN/SNI, unknown/expired CA, missing/wrong client certificate fail on frontend/backend policies; no insecure retry or silent trust bypass | Not run |
| G05 | RP-02, RP-06 / M2 | Deterministic validate/stage/apply, conflicting writers/stale generations and invalid config rejected; reload with active streams, drain deadlines, forced close reported, old/new worker ownership and rollback observed | Not run |
| G06 | RP-05, RP-06 / M2 | Issuance/renew/import/rotation/restart/backup restore, key/chain mismatch and expiry failures, in-memory/disk divergence; crash/fault at every durable/service boundary, recover last usable generation without account/key loss | Not run |
| G07 | RP-07 / M2 | Helper rejects unauthorized callers, unknown verbs, arbitrary paths/commands, symlink/race/size abuse and replay; bounded operations and secret-free audit; verify privilege ownership | Not run |
| G08 | RP-08 / M3 | Keyboard/no-JS route/cert/pool/recovery tasks, visible focus, light/dark, reduced motion, labels/errors and assistive-tech checks with browser/version evidence | Not run |
| G09 | RP-01, RP-06, RP-08, RP-09 / M3 | Standalone install/upgrade/remove/restore and ordinary proxy/TLS/pool workflow with no other suite product, account or pairing descriptor; bounded CPU/memory/fds/sockets/disk/workers; normal/fail/timeout/interrupt cleanup removes only owned resources; preserves unrelated fixtures and persistent certificates by policy | Not run |
| G10 | RP-09 / M3 | Optional attachments are explicitly selected with documented/versioned configuration and ownership/trust/failure boundaries; unconfigured/absent counterparts do not block standalone core; enabled unsupported/incompatible attachments refuse; WAF-required paths receive every request or fail closed on unavailable/unhealthy WAF, with no direct-origin fallback; spoofed forwarded headers rejected, DNS/SNI associations and PF ownership contracts enforced | Not run |
| G11 | RP-10 / M4 entry | Exact source/dependency/license/advisory inventory, operations/recovery docs, security review and signed/DCO identities; no unapproved dependencies/publication; explicit not-pledged wording | Not run |
| G12 | RP-10 / M4 | Source-bound homelab soak and recovery within preset budgets, G01–G11 reviewed, failures retained, owner acceptance; beta states not pledged | Not run |

| Optional gate | Requirement / entry | Qualification before opt-in | Current state |
| --- | --- | --- | --- |
| O01 | RP-04 / separate optional feature entry | Real h3-only client and UDP capture/counters/origin witness; blocked UDP fails h3-only with explicit h2 comparison; 0-RTT rejection; cert/trust, WAF-required path, reload/drain/recovery and bounded owned cleanup regressions under the optional design. No added resources, dependencies, UDP listeners or network effects without reviewed authorization | Not run; disabled by default; not a beta blocker |

Never promote optional traffic from an advertised Alt-Svc value or silent h2
fallback. Failure or deferral of O01 keeps HTTP/3 disabled; it neither fails G01–G12
nor warrants changing the selected engine. Enabling HTTP/3 later is an explicit
qualified opt-in with a reviewed feature design and actual evidence.

No source-bound runtime receipt exists. Documentation consistency is a separate
foundation check and cannot change any row to passed. Independent review has not
occurred. A second pass by the implementation author is recorded as self-review.

G09/G10 explicitly include owner-confirmed product independence and extensibility.
Future native cases must show the core workflow with all suite counterparts
absent, supported external TLS/backend configuration, and no suite registration
or installer prerequisite. Separately enable an attachment and exercise missing,
incompatible, failed and retired counterparts: refuse the affected required
feature without bypass. An unrelated standalone path must not acquire the
counterpart dependency. Do not infer mixed-mode service support from separate
renderers, or replace these observations with a source import/equality check.
Current standalone preview and tagged pairing tests provide source evidence only.

G10 remains a required boundary gate for standalone core: absence of optional
counterparts must not block ordinary routes, and an unsupported inspection request
must refuse. Positive counterpart-specific qualification is additionally required
before that optional feature can be supported or enabled. An unfinished attachment
stays unavailable; another product's qualification is not a prerequisite for the
independent core. This changes no gate status and grants no runtime activation.
