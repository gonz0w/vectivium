# Product requirements — proposed v0

## Purpose and user

Give an OpenBSD homelab operator one independent product to define incoming web
routes, terminate TLS, manage verified backend pools and diagnose delivery safely.
Prioritize HTTP/2 and frontend HTTP/3. Requirements below are planned, not claims
of delivered behavior. The [gate matrix](ACCEPTANCE.md) is the acceptance authority.

| ID | Required outcome | Gates |
| --- | --- | --- |
| RP-01 | Independently install/manage/remove on one pinned OpenBSD release and architecture with official ports-only extra runtime closure | G01, G09 |
| RP-02 | One HAProxy beta engine; route by explicit hostname/path to healthy backend pools with strict default-deny unknown hosts | G02, G05 |
| RP-03 | HTTP/2 client and upstream sides, gRPC including long streams, and WebSocket compatibility; no silent protocol substitution | G02, G03 |
| RP-04 | Real frontend HTTP/3 over UDP QUIC, with initial 0-RTT disabled; upstream HTTP/3 is outside the 3.2 baseline | G01, G03 |
| RP-05 | TLS identity/trust verification, explicit upstream SNI and mTLS policy, recoverable persistent certificates and account state | G04, G06 |
| RP-06 | Validate/stage/apply/recover generations, bounded reload/drain and rollback with truthful observed state | G05, G06, G09 |
| RP-07 | Unprivileged Go management and narrowly authorized helper with no arbitrary shell/config/runtime API passthrough | G07 |
| RP-08 | BSD Classic accessible console with no-JS core workflows and independent installation | G08, G09 |
| RP-09 | Explicit suite attachment boundaries; WAF-required traffic cannot bypass inspection on failure | G10 |
| RP-10 | Source/license/operations evidence and honest not-pledged beta status before promotion | G11, G12 |

## Product scope and exclusions

Proxy owns route selection, TLS termination, backend TLS policy/pools/health,
certificate lifecycle coordination, bounded operational state and optional future
auth attachment. Auth feature selection is deferred; management authorization is
still mandatory before any real write interface. Do not expose an unauthenticated
management plane as an interpretation of optional product auth.

Arxwall owns perimeter and PF policy. WAF owns inspection and its rules. DNS owns
names/records; the proxy validates associations but does not become zone authority.
HAProxy may send public h3 traffic onward as h2/h1 into the required WAF path, but
no direct-to-origin escape is allowed. Exact WAF topology is an integration gate.
Use base PF only under the owning policy contract, not competing writes.

No second beta engine, general VPN, DNS server, WAF engine, generic firewall
manager, arbitrary script runner, external identity provider, clustered HA or
upstream HTTP/3 is promised in this foundation. No redundant relayd frontend is
planned. It would need a measured requirement and separate ADR.

## Success and limits

Beta acceptance needs G01–G11 evidence on the selected native target, followed by
G12's bounded homelab soak, recovery rehearsal and owner acceptance. Resource/latency/availability
budgets must be set from the feasibility target at milestone entry, before tests;
do not invent throughput promises now or move ceilings to conceal failures.
Detailed milestone EDDs/TDDs are intentionally deferred to their entry gates.
