# ADR-0003: secure/simple h1.1 and h2 baseline; optional HTTP/3

Status: accepted owner direction. Date: 2026-10-18.
Scope: requirements and acceptance priority; no runtime enablement.

The owner stated that HTTP/3 is a bonus and may lag ecosystem adoption if that
means a secure, easy product. HTTP/1.1 and HTTP/2 are required. Keep HAProxy as
the one provisional engine and prefer the simplest secure exact-package/base-tool
lifecycle. This is an explicit requirements change, not a response to a failed
test: no runtime tests have run and no prior gate is being relabeled passed.

RP-04 now maps only to optional O01. G01–G12 remain required baseline gates, with
G03 preserving h1.1/h2, gRPC and WebSocket obligations. HTTP/3 is disabled by
default: no QUIC listener, h3 advertisement or early data. Only separate exact-
package/security/WAF/recovery qualification and explicit opt-in may enable it.
Missing/failed/deferred O01 never blocks beta and is not an engine-switch trigger.

First feasibility prioritizes TLS identity/trust/mTLS, h2 routing/streaming,
health checks, durable certificates/rotation, reload/recovery and bounded owned
cleanup. The fixture request includes no UDP/QUIC effects. Optional research may
not widen its CPU/RAM/time/network/dependency budget. The package choice remains
7.9 amd64 HAProxy 3.2.25 as a proposal, not a native qualification.

The read-only signature follow-up is static evidence against official reference
keys; it cannot pass runtime or isolation gates. All gates remain not-run. No VM,
guest installation, key generation or service/network change is authorized here.
