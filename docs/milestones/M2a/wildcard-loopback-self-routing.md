# Reject definite wildcard-to-loopback self-routing

Status: source-only continuation of [issue #13](https://github.com/gonz0w/vectivium/issues/13),
2026-10-20; base `94ee46b3f63df88bf781425a1e2bfb0cd15213f3`.
This refines [SR-01–SR-06](self-routing.md) for one definite wildcard case.
It does not adopt an inspector contract or enter native/product acceptance.

## Requirement and engineering scope

The offline compiler already rejects a backend exactly equal to a concrete
frontend after numeric endpoint canonicalization. It currently accepts, for
example, frontend `0.0.0.0:443` with backend `127.0.0.1:443`, or `[::]:443`
with `[::1]:443`. The same-family wildcard frontend necessarily covers its
loopback destination on that port, so those candidates return to themselves.
This finding comes from the model and source, not a live recursion experiment.

Reject a server before any candidate output when either the existing exact
endpoint equality holds, or all four additional predicates hold:

1. Frontend address is unspecified (`0.0.0.0` or `::`).
2. Backend address is loopback (`127.0.0.0/8` or `::1`).
3. Frontend and backend have the same IP family.
4. Frontend and backend ports are equal.

Retain the existing strict parser: no scoped or IPv4-mapped IPv6 addresses,
zero ports, multicast destinations or unspecified backends. Canonicalize before
comparison and retain deterministic rendered bytes. No schema, dependency,
resolver/interface query, certificate read, listener or helper is introduced.
The check must cover every server of every pool, including a later entry.

Different ports, concrete distinct endpoints and non-loopback backend addresses
remain valid under the other existing rules. A wildcard frontend is not a reason
to reject every same-port remote backend. Cross-family wildcard behavior, other
host-assigned addresses, NAT/interface aliases and indirect loops remain separate
native/admission questions. This closes only the definite same-family loopback
case; it makes no claim that arbitrary wildcard destinations can be identified
offline. Required WAF still rejects, M2-H1/1 remains selected, and the Aegvium
validation pause and all package/protocol/TLS/native gates remain unchanged.

## Independent behavioral Test Design

| ID | Required observation |
| --- | --- |
| WL-01 | Wildcard IPv4 with same-port loopback servers, including another 127/8 address, rejects with no candidate bytes. |
| WL-02 | Wildcard IPv6 with same-port `::1`, including expanded equivalent spellings, rejects after canonicalization. |
| WL-03 | A loopback self-route in a later server or pool refuses the entire model before output. |
| WL-04 | Different-port loopback, non-loopback remote same-port, distinct concrete endpoints and cross-family controls retain existing model admission and deterministic output. |
| WL-05 | Both real CLI verbs reject the definite self-route with status 1, empty stdout and nonempty bounded diagnostics. |
| WL-06 | The exact existing golden output, parser/endpoint/refusal tests and required-WAF rejection remain unchanged. |

Author independent table expectations before execution. Run the new focused
rejection tests against unchanged compiler source and retain the expected red
result before the smallest validation correction. Then run the complete three
Go package suites, vet, gofmt, the existing three-second single-worker FuzzCompile
regression and document/standards checks. No new parser grammar or broader fuzz
campaign is required for this endpoint comparison correction.

Reuse the reviewed portable deny-network envelope, with a unique source worktree
and unique red/green job directories. Installed Go 1.27.0, local-only modules,
CGO disabled, GOMAXPROCS=1 and package parallelism 1 remain fixed. Source is frozen
read-only; private HOME/cache/temp only. Synthetic read/write/source/network
refusal canaries precede candidate execution. Work/total limits remain 270/300
seconds, CPU 90 seconds/process, fd128, CORE0, 104,857,640 bytes/file, 8 MiB log and sampled
512 MiB combined HOME/tmp. The initial 64 MiB/file limit allowed the suites
and vet but blocked the existing fuzz worker before mutation: pinned Go reserves
100 MiB plus a 40-byte shared-memory header. Retain that failed attempt; the
reviewed retry changes only this precise per-file bound and the fresh job name.
Keep the original leader unreaped until the final
owned group stop and consume its actual wait once. Retain source/frozen/log and
terminal-state evidence; no post-consumption signaling or historical cleanup.

Independent source, fixture and exact-envelope review precedes dispatch. Signed
Conventional Commit/DCO, clean exact-head checks, independent final review and
normal PR/canonical verification precede any eligible merge. The evidence is
portable source correctness only, not OpenBSD/HAProxy behavior or native approval.

Actual portable observations and retained failures are in the [results](wildcard-loopback-results.md).
