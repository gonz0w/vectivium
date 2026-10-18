# M2a entry — offline model compiler, preparatory to full M2

Base: `4d282c5b90fc523755c8876669a160a0fb8337e1`; standards remain pinned at
`331e2c22027b3da414b7abfa9d2f4ef08925b883`. Owner continuation authorizes source-only
product development, meaningful portable regressions and independent review;
the prior native VM approval is exhausted. M1 did not pass. This is an explicitly
bounded preparatory slice; it does not waive M1 or enter full M2 acceptance.

Deliver a stdlib-only Go `vectivium check` / `vectivium render` CLI reading one
bounded JSON document from stdin. It validates the complete model before any
candidate output. Rendering is a preview to stdout; it cannot invoke HAProxy,
read certificates, stage files, signal a process or apply a generation. No helper,
daemon, management listener, dependency download or installation is introduced.

Version 1 preview accepts one numeric TCP listener with a certificate file
reference, explicit unique DNS host routes to named pools, and numeric backend
addresses with mandatory TLS CA-file/SNI/identity policy. Each route explicitly
declares inspection=none. Required inspection is rejected until a non-bypass
integration contract exists. Unknown fields/features, raw config, auth, h3 and
ambiguous path routes are rejected. Multiple distinct hostname routes/pools are
supported; input order cannot change rendered bytes. No fallback backend exists.
Every host must match exactly with an optional listener port, and exactly one
Host header must exist. Backend connections are explicitly HTTP/1.1 in this
preview; native backend h2/gRPC remains unresolved rather than silently inferred.

Bound JSON to 64 KiB, nesting depth 8, 64 routes, 32 pools and 16 servers per pool.
Reject duplicate object keys, explicit nulls, trailing JSON and invalid UTF-8,
as well as unknown fields. DNS names are ASCII and normalized lowercase; no
wildcards. Identifiers use a closed grammar. Numeric endpoint parsing rejects
zero ports, multicast/unspecified backend destinations and scoped addresses.
Absolute certificate/CA references have a constrained printable lexical grammar
with no whitespace, quote, comment, traversal or metacharacter. The compiler does
not check existence, trust, ownership, validity or safe opening: those belong to
future native validation/helper admission. These references are not privileged
file authority. No final certificate-store path, journal or helper language is
chosen by this slice.

Use the installed Go 1.27.0 toolchain only, GOTOOLCHAIN=local, no modules beyond
the standard library, CGO disabled. Pin that development toolchain in go.mod and
evidence; it is not approved as a current secure shipping toolchain. Run portable
tests only within a temporary least-authority Mac sandbox, private HOME/caches,
minimal environment, no network, home/agents/credentials/signing/provider access
or other repository reads/writes. Source is read-only, output is confined to owned
temporary state, one foreground job, GOMAXPROCS=2, 5 minute wall budget and 1 GiB
file-output cap. Check synthetic read/write/network refusal and process ownership
before dispatch; otherwise retain tests unrun. This is not general untrusted
worker qualification or shared-suite lifecycle work. Remove owned test state
after bounded completion and preserve a small receipt.

Corrected future native probes live outside the immutable M1a historical source.
A shared shell oracle captures each curl case's exact status, stderr, protocol,
HTTP status, headers and body into distinct files before classification. Positive
checks explicitly fail on every mismatch. Wrong trust/name require exit 60 and
the exact expected diagnostic class; connection/timeout/general handshake errors
cannot pass. mTLS alerts use an explicit small status/message allowlist; ambiguous
errors remain inconclusive. Portable tests drive that same shell oracle with an
injected fake curl and verify outputs/rejection; no real network or certificates.

Review TDD before implementation and retain red/green runs. Independent agent
review covers the source and evidence; it is not independent human/native review.
Only partial RP-02/RP-05/RP-07 groundwork is delivered. G01–G12 stay not-run, O01
disabled/nonblocking and beta not pledged. Native `haproxy -c`, semantic delivery,
real negative TLS, helper authorization, durable state, ACME, recovery and current
package/security qualification remain unrun. Minimal later native request is one
new bounded offline fixture, prepared after source review, not executed here.
