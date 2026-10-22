# Product requirements — proposed v0

## Purpose and user

Give an OpenBSD homelab operator one independent product to define incoming web
routes, terminate TLS, manage verified backend pools and diagnose delivery safely.
Prioritize a secure, easy-to-operate HTTP/1.1 and HTTP/2 product. HTTP/3 may lag
adoption and is an optional bonus, disabled by default until separately qualified;
it never blocks beta. Requirements below are planned, not claims of delivered
behavior. The [gate matrix](ACCEPTANCE.md) is the acceptance authority.

The owner confirmed product independence and modular/extensible integration as
acceptance requirements on 2026-10-22. Each product must serve its core function
in a supported external stack without another suite product. This confirms the
boundary below, not completion of the planned features or native qualification.

| ID | Outcome and requirement level | Gates |
| --- | --- | --- |
| RP-01 | Independently install/manage/remove on one pinned OpenBSD release and architecture with official ports-only extra runtime closure | G01, G09 |
| RP-02 | One HAProxy beta engine; route by explicit hostname/path to healthy backend pools with strict default-deny unknown hosts | G02, G05 |
| RP-03 | Required HTTP/1.1 and HTTP/2 client/upstream behavior, gRPC including long streams, and WebSocket compatibility; no silent protocol substitution | G02, G03 |
| RP-04 | Optional frontend HTTP/3 bonus only; disabled by default until real UDP QUIC qualification, with 0-RTT disabled. Never a beta blocker; upstream HTTP/3 remains outside scope | O01 (optional) |
| RP-05 | TLS identity/trust verification, explicit upstream SNI and mTLS policy, recoverable persistent certificates and account state | G04, G06 |
| RP-06 | Validate/stage/apply/recover generations, bounded reload/drain and rollback with truthful observed state | G05, G06, G09 |
| RP-07 | Unprivileged Go management and narrowly authorized helper with no arbitrary shell/config/runtime API passthrough | G07 |
| RP-08 | BSD Classic accessible console with no-JS core workflows and independent installation | G08, G09 |
| RP-09 | Standalone core without other suite products; explicit optional, documented/versioned attachments; enabled WAF-required traffic cannot bypass inspection on failure | G09, G10 |
| RP-10 | Source/license/operations evidence and honest not-pledged beta status before promotion | G11, G12 |

## Product scope and exclusions

Proxy owns route selection, TLS termination, backend TLS policy/pools/health,
certificate lifecycle coordination, bounded operational state and optional future
auth attachment. Auth feature selection is deferred; management authorization is
still mandatory before any real write interface. Do not expose an unauthenticated
management plane as an interpretation of optional product auth.

Arxwall owns perimeter and PF policy. WAF owns inspection and its rules. DNS owns
names/records; the proxy validates associations but does not become zone authority.
Ordinary h1/h2 proxy and backend-pool routes can explicitly select no inspection
and operate without a WAF. Only routes explicitly configured to require inspection
must use their declared inspection path. If optional h3 is later qualified/enabled
for such a route, it must use that same required WAF path; no direct-to-origin
escape is allowed. Exact WAF topology is an integration gate, not a prerequisite
for standalone core operation. An absent/unsupported enabled attachment refuses
its feature; it cannot silently select the no-inspection path.
Use base PF only under the owning policy contract, not competing writes.

Integrations use minimal explicit configuration and documented version/capability,
input/output, ownership, trust and failure boundaries. Core routing, certificate
inputs and backend pools must accept supported operator/external-stack inputs
without a suite account, pairing descriptor, suite DNS/perimeter service or suite
installer. This is extensibility within declared supported protocols and security
requirements; it does not promise arbitrary adapters or weaken TLS verification.

No second beta engine, general VPN, DNS server, WAF engine, generic firewall
manager, arbitrary script runner, external identity provider, clustered HA or
upstream HTTP/3 is promised in this foundation. No redundant relayd frontend is
planned. It would need a measured requirement and separate ADR.

## Success and limits

Beta acceptance needs G01–G11 evidence on the selected native target, followed by
G12's bounded homelab soak, recovery rehearsal and owner acceptance. O01 is excluded
from beta acceptance: a missing or failed HTTP/3 experiment leaves it disabled and
does not prevent the required product from shipping. Resource/latency/availability
budgets must be set from the feasibility target at milestone entry, before tests;
do not invent throughput promises now or move ceilings to conceal failures.
Detailed milestone EDDs/TDDs are intentionally deferred to their entry gates.
