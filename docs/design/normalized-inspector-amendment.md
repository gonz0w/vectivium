# Proposed joint normalized-input inspector amendment

Status: **Vectivium-side proposal for Aegvium review**, 2026-10-20. The user approved
designing this narrow alternative. It is not adopted by either runtime, does not
enable required-WAF routes and does not lift Aegvium's validation pause. No traffic,
listener, package, certificate/key, native experiment or interface implementation
is authorized here. Current M2-H1/1 guarantees remain selected until joint adoption.

Source basis: Vectivium e83f9b1d2b047f0fc108029020311718b7d63bec and Aegvium
a69572576eb401406df7d174bdb55512531ed7d7. Read ADR0010,
[M2-H1/1](https://github.com/gonz0w/aegvium/blob/a69572576eb401406df7d174bdb55512531ed7d7/docs/milestones/M2/FRONTEND-INSPECTOR-CONTRACT.md)
and the proposed
[M2-A01 adapter EDD/TDD](https://github.com/gonz0w/aegvium/blob/a69572576eb401406df7d174bdb55512531ed7d7/docs/milestones/M2/ADAPTER-EDD.md).
This document changes neither Aegvium source nor its adoption records.

## Exact decision proposed

Keep HAProxy as the frontend/public TLS-key owner and Aegvium as the separate
mandatory inspector in series. Qualify the representation actually inspected and
forwarded to the application, with one narrowly enumerated normalization exception.
Do not add a custom parser, package patch, another TLS/parser boundary or engine.

The only proposed new exception is collapsing multiple **identical canonical
Content-Length fields** to one field with the identical value. Every original
value must be the same ASCII decimal string, without signs, leading zeros except
literal0, comma lists, folding or conflicting values; numerical value is0..4096
and must agree with the method/body rules. Original request/header ceilings still
apply before anything is removed. This is a permission contingent on exact-package
proof, not a claim that existing HAProxy exposes enough original information.
For this exception, each original field name must be an ASCII-case-insensitive
`Content-Length` token followed immediately by colon, exactly one ASCII space,
the canonical decimal string and CRLF. No whitespace before colon, leading extra
space, HTAB or trailing OWS is admitted. Preserve the first field's exact name
case/spelling/bytes and position. Numerically equal but differently encoded values
do not qualify. Other original forms need rejection proof, not implicit coercion.

No other normalization is granted by this amendment. The exact Connection/context
exceptions are enumerated below. A parser's
acceptance, normalized header count or equivalent-looking client response cannot
establish harmlessness. If any admitted signed representation depends on changed
field multiplicity/bytes, the exception is unavailable for it until independently
proved invariant; otherwise reject it. Do not re-sign or strip signed fields.

**CL+TE, all unsupported Transfer-Encoding/chunking, conflicting lengths, invalid
lengths, trailers, obs-fold and request smuggling remain rejection requirements.**
They cannot become eligible merely because HAProxy erased evidence. Engineering
must prove rejection at an existing boundary before the information needed to
reject is lost, or keep this entire profile unavailable. Rejecting every original
TE request through a proved retained TE witness can also reject the CL+TE subset
without reconstructing erased CL; it must not depend on observing both fields
after parsing. No parsed-header-count substitute is accepted.
The retained3.2.25 source observation (equal-length collapse and CL deletion for
TE+CL) is a concrete qualification gap, not evidence of safe runtime behavior.

## Guarantees retained

- Only frontend → authenticated Aegvium → fixed authenticated application. The
  application permits inspector data identity only; independent network admission
  denies frontend/management direct access. No origin fallback, redirect or retry.
- Dedicated verified internal peer roles; public SNI/client observation and external
  Host/port bind to allowed peer, route, current generation and exact policy pin.
  Reject client-supplied reserved/spoofable forwarding fields before constructing
  context; inspector independently validates and strips reserved fields.
- The exact method, external Host bytes, encoded target/query, application header
  values and complete body inspected are those forwarded, except the one proved
  normalization and the exact Connection/context rules below. No path/query decoding,
  reordering, credential re-signing, destination selection or policy downgrade.
- One close-only HTTP/1.1 request per connection, complete bounded inspection before
  one backend attempt, no transferable allow token, shared fixed admission and
  cancellation/retirement checks at the attempt barrier. Failure never bypasses WAF.
- Existing limits: raw public headers/request line4096, internal headers5120,
  target2048, request/response body4096 bytes; four requests/eight total data sockets.
  Complete runtime/health/CPU/RSS/FD/deadline qualification remains required.
- GET/HEAD have no body (length absent or0); POST uses the existing JSON/form subset
  with complete fixed length. No h2/h3, gRPC, WebSocket/upgrade, CONNECT, streaming,
  encoding, trailers or Expect in this first required-inspection profile.

This loses only the promise to reject the specifically admitted original duplicate
length form. It does not establish general original-wire byte preservation or
expand the supported protocols. Vectivium's broader h2/gRPC/WebSocket obligations
remain open. Optional HTTP/3 stays disabled and nonblocking.

## Comparison and compatibility rules for joint review

For each request retain independent witnesses O (original frontend wire), I
(inspector application representation) and B (backend request). They must identify
one actual owned request/connection and route/generation, not correlate by a header
alone. Record original-wire admission before normalization; compare I/B after
accounting only for the six exact inspector-owned context fields and the fixed
Connection rule below. Response success is not a backend-effect witness.

For the proposed exception, keep the first original canonical Content-Length in
its original header position and remove only subsequent identical fields. I and B
each carry the same surviving Content-Length field bytes. I→B preserves its
presence, multiplicity, position relative to application fields and exact value;
an absent GET/HEAD length also stays absent. Never discard Content-Length or TE
from O/I/B evidence or classify them as ignored per-hop framing. Every TE original
must refuse. Preserve all other admitted application fields/values/order and all
body/target/Host bytes.

The only transport-field exception is `Connection`: O may omit it or carry one
case-insensitive Connection field with exactly the value `close`; I and B each
carry exactly `Connection: close\r\n`. Any other value, duplicate or token list
refuses, with no application-field removal. This explicitly accounts for forcing
close on each owned connection; no other hop-by-hop/framing exclusion exists.
The only inserted/removed context fields are exactly `Aegvium-Contract`,
`Aegvium-Route`, `Aegvium-Generation`, `Aegvium-Request`, `Aegvium-SNI` and
`Aegvium-Client`, with the pinned M2-H1/1 bounds apart from the proposed new
contract value. They exist only on I and are absent on O/B; any externally supplied
or unknown reserved field refuses rather than being ignored in comparison.
If actual package serialization differs, reject or return the
precise additional transformation for joint review; do not widen this allowlist.

Propose distinct contract identity **M2-H1/2**, pending Aegvium agreement, for this
changed semantic profile. Never send normalized behavior under the old M2-H1/1
claim. Old/new or unknown profiles must mismatch and stay unready, without version
negotiation/fallback. The common paired descriptor/capability pin and preflight
contract digest must bind the new identity and exact normalization rules, with a
fresh consumed startup generation. Proposed M2-A01's8192-byte descriptor and
104-byte preflight remain proposals; both owners must revise/freeze their exact
golden bytes together. Vectivium must not unilaterally implement those fields.
No live migration or old-generation continuation is granted.

## Original/inspection/backend/effect vectors to freeze jointly

All values below are synthetic design data, not executed fixtures. Base O is:

```text
POST /a%2Fb//c?x=1&x=2 HTTP/1.1\r\n
Host: Viewer.Test:443\r\n
Content-Type: application/x-www-form-urlencoded\r\n
Content-Length: 3\r\n
Connection: close\r\n
\r\n
a=1
```

The displayed source newline after each escaped CRLF is for readability and is
not an extra wire byte. Public SNI is viewer.test. A valid matched context is
inserted only on I and removed on B; Host/encoded target/query/body stay literal.
Joint executable vectors must freeze complete context bytes from the approved
pairing contract, not placeholders inferred from this document.

| ID | O stimulus | Required I witness | Required B / second-request effect |
| --- | --- | --- | --- |
| NI-01 | Base canonical single length | Exact base application representation | Same application representation; one intended attempt, zero second effect |
| NI-02 | Adjacent second identical `Content-Length: 3` | Exactly one first-position length3 with its original field-name bytes; otherwise NI-01 bytes | Same as I; one intended attempt, zero second effect; permitted only after independent harmlessness proof |
| NI-03 | Three identical canonical length3 fields, adjacent and nonadjacent, with field-name case variants, within raw cap | Same explicit collapse rule; first exact name/position survives, other application-field order preserved, raw count/bytes independently witnessed | Same as I, or whole profile unavailable if actual original-form admission cannot be proved |
| NI-04 | Length3 plus length4, either order | No inspection admission | Zero attempts/effects; finite framing refusal/close |
| NI-05 | Length3 plus `Transfer-Encoding: chunked`, either order, with chunked body | No admission even if parser would delete length | Zero attempts/effects; never normalize to NI-01 |
| NI-06 | Any TE alone, casing/whitespace variants, repeated TE, trailers, unsupported encoding | No admission | Zero attempts/effects; hidden original TE remains a blocker, not success |
| NI-07 | `Content-Length: 3, 3`, `03`, `+3`, nondecimal, obs-fold or missing POST length; mixed originals3+03,3+`+3`,3+comma-list,3+extra-leading/trailing-SP/HTAB OWS in both orders and nonadjacent repeats | No admission; exact field-name/colon/SP/value/CRLF grammar is frozen above; numerical equality must not hide any disallowed original value | Zero attempts/effects; no coercion-based success |
| NI-08 | Exact body3, early EOF after2, extra body byte, stalled input | Exact complete3 only; others refuse or close under pinned outcome | No truncated/extra body forwarded; effect outcome of an already admitted first request distinguished from later bytes |
| NI-09 | Base plus second complete HTTP request; repeat using conflicting framing/trailing request bytes | At most a valid first request is admitted; conflicting/otherwise invalid first framing admits none; never a second context | At most the valid first intended attempt, zero total attempts for invalid first framing; independent second effect count exactly0; close is observed, timeout alone fails |
| NI-10 | `%2F`, repeated slash, repeated/query-order values, Host case/port, duplicate ordinary header values, opaque signed header/body bytes; absent/exact-close Connection versus duplicate/other/token-list Connection | Exact admitted application bytes except explicitly proved CL collapse and the exact Connection/context rules | Exact equal B bytes including length; no generic per-hop exclusion; any incompatible signed representation refuses before attempt |
| NI-11 | Spoofed Aegvium/Forwarded/X-Forwarded/X-Real-IP, wrong peer/route/SNI/Host/generation/profile/policy, failed pairing | No admitted context | Zero attempts; no fallback, stale/replayed success or old-profile admission |
| NI-12 | Raw headers4096/4097, target2048/2049, body4096/4097, fifth request/ninth socket | Exact boundary accepted only within all existing limits; over-cap refuses before effect | Bound independent original bytes and actual shared admission; no queue/bypass or normalization hiding over-cap |
| NI-13 | Retire/cancel/engine error after body and before attempt; inspection unavailable | No late admission/attempt | Zero attempts. Ordered after an actual attempt began, effect is explicitly unknown/possible; never retry |

Repeat NI-04–09 with finite fragmentation at every relevant field/body boundary
and an independent backend effect recorder. Before execution, the owning exact-
package Test Design must pin the finite error/close outcome for each vector;
timeout alone and parsed counts cannot pass. No traffic/security/native validation
is authorized by writing this matrix. Raw failures and existing evidence remain.

## Ownership and smallest delivery sequence

1. Parent returns this Vectivium-side proposal to Aegvium's owner. Jointly approve
   the sole exception, reject list, contract identity/pairing changes and exact
   O/I/B/effect vectors. Until then M2-H1/1 remains selected and #122 remains Proposed.
2. Finish a read-only exact-source admission/serialization audit. Name the existing
   point proving CL+TE/TE/conflicting-form rejection and original limits before
   their necessary evidence is erased; if absent, report that blocker instead of
   adding a parser/patch. A proved all-TE refusal may subsume CL+TE rejection.
3. Only under subsequent scoped source authorization implement matching inert
   adapters/recorders. Existing validation pause, required-WAF refusal and no-dial
   boundaries remain. Real engine/CRS, no-bypass, trust/lifecycle/resources/native
   and complete-path gates precede any traffic enablement.

This source proposal establishes no compatibility, HTTP/2 translation, gRPC,
WebSocket, runtime security, installed boot or deployment result. No current
acceptance status or historical failure is changed.
