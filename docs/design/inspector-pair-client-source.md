# Owned M2-H1/1 control client: source-only integration

This finite source slice implements the client half of Aegvium's existing
M2-H1/1 prepared-pair control operation. It introduces no frontend acceptance,
generation/history writer, helper, HAProxy process owner, serving readiness,
listener, forwarding, privilege, credential provisioner or new trust issuer.
The normal check/render preview and required-WAF refusal remain unchanged.
M2-H1/2 and the [normalized-input proposal](normalized-inspector-amendment.md)
remain unadopted and are not implemented here.

## Source API and ownership

The explicit `vectivium_pair_source` build exposes `internal/inspectorpair`:

- `NewSource(context.Context, Materials) (*Source, error)` consumes one process
  construction attempt before validation. It owns copies of the existing public
  AGPAIR1 descriptor, selected frontend DNS role, explicit inspector-server and
  frontend-client trust-anchor DER, certificate chain and private key PEM.
  These inputs are ordinary configuration, not evidence that a real Vectivium
  owner exists or consumed a generation. No path, caller connection, TLS state,
  verification Boolean, callback, provider or PID is accepted. Before allocating
  copies or performing crypto, require all fields nonempty and bound descriptor
  to8192, canonical frontend DNS role to253, certificate-chain PEM to65536,
  private-key PEM to16384 and each of the two DER roots to16384 bytes. PEM has
  exactly1..8 certificate blocks and one supported key block. A bounds failure
  still consumes the construction attempt.
- `(*Source).MatchPreparedSource() (PreparedMatch, error)` consumes one match
  attempt and owns its actual numeric TCP dial, `tls.Client`, handshake, control
  request/response and endpoint closure. A Source copy shares private pointer
  state; its zero value is unavailable. No endpoint or credential is exported.
- `(*Source).RetireSource()` permanently cancels this preparation. It neither
  retries a close nor closes concurrently with the match owner. Cancellation
  during blocking I/O is bounded by the original remaining stage deadline.
- `PreparedMatch.Tuple()` returns detached AGCHECK104 data plus a validity bit.
  A successful result records a past prepared comparison, after successful local
  endpoint closure. It is not current ownership, freshness, Ready, an allow token,
  actual HAProxy acceptance or an input accepted by any Aegvium launch issuer.

The default package exposes none of these constructors. There is no installed
caller, new CLI mode or runtime flag. The API is real transport source, not a
mock transport that can assert success. Tagged Go compilation/typechecking, package build/vet and the eleven pure
memory controls subsequently passed on the exact r2 Go sources. The owned
transport constructor, credential operations, TLS/dial and native checks remain
unexecuted; pure controls never call those paths.

## Closed existing profile

Validate the complete old AGPAIR1 grammar, maximum8192 bytes, fixed M2-H1/1,
1..8 ordered routes/peers and existing limits. Accept the existing32-lowercase-hex
generation grammar, including all-zero DATA; freshness requires actual exclusive
retained history and is never established by this client. Require
the same inspector numeric endpoint, literal DNS role and server-anchor pin in
all routes, and the selected frontend role with the same client-anchor pin in
every route. The frontend role cannot equal the inspector role. This first
source client deliberately refuses a descriptor needing several client roots.
Copy bytes after numeric preflight and before semantic/crypto validation; later
caller mutation cannot change the request.

Explicit DER bytes must match those descriptor pins. Verify the local certificate
and chain with the client anchor, exact literal frontend DNS SAN and only the
client-auth leaf EKU. Both leaves reject conflicting configured role SANs: the
server cannot also name a configured frontend role; the client cannot name the
inspector or a second configured frontend role. Lexical PEM validation rejects junk, multiple keys and
unsupported blocks before crypto parsing. The client owns TLS1.3/HTTP1.1, explicit
server roots/name, no ambient roots/proxy/redirect/retry, no session resumption.
Its private client-certificate callback must observe an actual certificate
request and choose only that owned certificate. No caller supplies a callback.
After the real handshake, require the actual verified server chain/root pin,
literal inspector DNS SAN, only server-auth leaf EKU, negotiated TLS1.3/HTTP1.1
and no resumption. Recheck both owned chains' validity through completion.
This does not independently prove how a remote server verified its client.

Capture one original total deadline before copying/parsing credential material:
the earlier of caller context deadline and origin+2seconds. No operation renews
it. Dial+handshake use the earlier original total or origin+1second. Response
work uses the earlier original total or its stage start+1second. Construction,
I/O, cancellation, certificate validity, response completion and final closure
check the original total; deadline equality fails. No I/O/crypto runs under the
source state mutex. The original caller deadline is captured once, outside that
mutex. Final historical-result publication takes one lock with a fresh clock,
owned context and certificate-validity check, latches retirement, and then
cancels outside the lock. Retirement before that barrier refuses; retirement
after it cannot revoke past data. Ordinary deadlines do not prove bounded blocked kernel calls,
actual OS resource closure or the future complete frontend owner's lifetime.

Send exactly one `POST /_aegvium/m2-h1-1/pair HTTP/1.1` with the fixed inspector
DNS:port Host, Content-Length104, Connection close and locally constructed body:
AGCHECK1 + generation32 + SHA256(complete descriptor)32 + SHA256(M2-H1/1)32.
The existing Aeg receiver emits a fixed successful response header; require those
exact bytes, the exact local104-byte body and TLS EOF, with a4096-byte header cap.
Wrong status, extra/duplicate/changed headers, encoding, wrong tuple, extra data,
missing EOF, partial/invalid count, non-EOF error, cancellation or late I/O cannot match.
An exact final application-data chunk carrying EOF is valid; partial bytes with
EOF refuse, and EOF observed with the body is retained without another read.
The response result does not relax original application-wire admission.

The one real endpoint is wrapped privately so TLS internals and the outer owner
share one actual Close attempt. All underlying operations are counted; uncertain
close or an active operation prevents a successful final closure observation.
No numeric descriptor recovery, reopen, second dial, replacement endpoint, retry,
cleanup receipt or global absence claim exists. Retain partial/error ownership.
The future execution envelope must account for actual TLS/runtime goroutines,
blocked calls, CPU/RSS/FD/capture and no-descendant/custody behavior.

## Pre-implementation behavioral test design

Use the independently frozen public Aeg fixture in
`internal/inspectorpair/testdata/m2_h1_1.json`: descriptor313 and AGCHECK104,
descriptor SHA2565ec0935b94a4a4541abaa76768731aaccbc772a02e0dd926b36dde2660ef6e9d.
It contains opaque configuration pins, not certificates or keys. Source basis:
Aegvium5a1215e48eb34a3f2a5655b559a3a5b43e5b074c, `pairmodel/pair.go`,
`requestctx/pair_snapshot.go`, `pair_protocol.go`, `pair_tls.go` and Draft126's
`inspectorstartup/run_openbsd.go`. Reused parser/projection code retains Aegvium's
BSD-3-Clause notice; no module or runtime dependency is added.

| ID | Independent outcome; pure memory only, not TLS proof |
| --- | --- |
| PC01 | Frozen descriptor yields the literal AGCHECK104 and exact fixed request. Caller byte mutation after capture cannot change it; returned tuple mutation cannot change owned state. |
| PC02 | Wrong/unknown/M2-H1/2 profile, malformed generation, trailing/truncated/over-cap descriptor, bad limits/order/role/anchor coverage refuse before transport. All-zero generation remains permitted DATA with an independently fixed tuple; it grants no freshness or transport authority. |
| PC03 | Exact literal successful response and EOF match data only; 400/409/503, wrong generation/digest/capability, duplicate/extra headers, trailing body and absent EOF refuse. |
| PC04 | Fragmented memory reads/writes and every partial/error/invalid count remain bounded and cannot invent completion. No positive authentication is mocked. |
| PC05 | Original deadline equality, cancellation/retirement and clock advance during I/O stop dependent progress; stage time never extends original total. |
| PC06 | Shared Close attempts exactly once; close errors/panics/active calls retain uncertainty and cannot establish a result or permit a retry. |
| PC07 | Actual TLS/material construction is reviewed/compiled only, NOT executed. Pure controls must never call NewSource, dial, X509 parsing/verification, TLS construction/handshake or use real credentials. |
| PC08 | Required-WAF preview refusals, default package/CLI and all existing tests remain unchanged. No forwarding or actual frontend acceptance is exposed. |

Independent fixture/design review preceded implementation. Source formatting,
byte/data/link checks and independent source review are distinct from execution.
The subsequent direct tagged package build/vet and all eleven pure memory
controls passed, bound to the r2 Go/fixture hashes. Full-repository, race, owned
transport/TLS and native checks remain unrun. The earlier blanket routine-Go
hold was removed after parent clarification; no Go command had been denied.
No denied observer or old supervisor was retried. Shared-host containment
clearance and all actual native, credential, observation and disposal holds
remain. These package controls confer no frontend acceptance or operational authority.

## Remaining production handoff, explicitly not fabricated

Vectivium still needs a concrete operator-owned immutable-generation/history and
actual HAProxy lifecycle owner. That owner must consume a fresh generation
durably, bind the same reviewed descriptor and internal-role material to the
actual frontend instance, own this control exchange and revoke admission on
retirement, trust loss or uncertain history/process closure. A supplied consumed
Boolean, opaque invented owner object, matching tuple, AGSTART diagnostic or
saved receipt cannot create this authority. Its helper/process/history contract
needs a scoped source EDD/TDD before implementation; this client selects no new
privilege actor, journal path or cross-process capability.

Aegvium's actual source constructor and same-child bootstrap exist; its receiver
still needs an actual TLS Accept/serve caller. The prepared control exchange,
actual frontend-owner acceptance, authenticated request/inspection/backend path,
original-wire proof, independent backend isolation and native/resource acceptance
are distinct prerequisites. This source half cannot enable required WAF.

## Source review corrections

Frozen r1 remains retained. The current revision repairs PC-S01 through PC-S04:
atomic publication/retirement, an independent literal response oracle, exact
final bytes plus EOF, and ordered descriptor plus deterministic clock-boundary
controls. Those eleven pure controls now pass with the exact reviewed Go
sources. No TLS, authentication, backend-effect or actual frontend ownership
result is inferred from them.
