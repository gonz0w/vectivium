# ADR-0001: provisionally select HAProxy as the beta engine

Status: accepted direction, feasibility pending. Date: 2026-10-18.
Decision owner: Cam (@gonz0w). Requirements: RP-02–RP-07. Gates: G01–G07.

## Context and decision

The owner approved HAProxy and OpenBSD base tools where they fit. Use one HAProxy
beta engine, with Go management and a narrow helper. Prioritize h2 on client and
backend sides and h3 on the frontend. Use official OpenBSD ports for all additional
runtime dependencies. Prefer the base LibreSSL integration provided by the port;
do not substitute custom-built TLS libraries. Evaluate base acme-client/httpd for
the persistent certificate lifecycle. No redundant relayd frontend is justified.

## Evidence and consequences

The [source ledger](../SOURCES.md) pins upstream v3.2.0 INSTALL/config/management
and both the historical 3.2.23 and observed newer ports recipes. The historical
recipe enables QUIC/PROMEX and links base SSL/crypto. Upstream explicitly shows
OpenBSD with LibreSSL/QUIC, but describes frontend QUIC as experimental. This
supports investigation; it does not establish a selected stable package or native
HTTP/3 operation. The 3.2 protocol boundary does not include upstream HTTP/3.

The v3.2.0 ACME reference is experimental, HTTP-01 limited and depends on
external dumping of generated certificate/key material for persistence. Base
acme-client is therefore the preferred lifecycle candidate, subject to exact
target/recovery tests. Runtime API operations are selected controls, not a complete
configuration interface. No upstream HAProxy pledge calls have been verified;
beta must be described as not pledged. Initial 0-RTT stays disabled.

## Alternatives and revisit trigger

Base relayd remains a base capability but does not justify adding a redundant
frontend to the chosen engine. Caddy is a fallback evaluation only if a recorded
material HAProxy blocker prevents required protocol, package, TLS, recovery or
resource acceptance on a coherent supported target. Bring the exact failure,
official-port alternative, dependency/license consequences and proposed scope to
the owner before changing engines. Convenience alone is not a blocker, and beta
will not ship both engines. Post-beta pledge patching belongs to a separately
authorized reusable repository under the user's GitHub.

## Exact-version follow-up — 2026-10-18

The static proposal recommends OpenBSD 7.9 amd64 with its official stable
HAProxy 3.2.25 package, pending target/fixture approval. Its own bundled manual
adds DNS-01 support through an external DNS-provider tool and still requires
external certificate persistence; the HTTP-01-only limitation above applies to
the original v3.2.0 reference, not all 3.2 maintenance versions. Use the
[exact-version proposal and evidence](../feasibility/2026-10-18-static-proposal.md)
for the next experiment. No 3.4 behavior or qualification is imported.
