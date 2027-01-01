# Minimal DATA interface binding proposal

Current source status: distinct CONTROL/DATA and P3 facts were subsequently
approved and implemented; see [descriptor2](descriptor2-source.md) and the
[closed frontend continuation](paired-frontend-source.md). The proposal text
below records its earlier basis; it is not an outstanding direction decision.

Status: **joint source decisions proposed, not adopted**. Aeg loader source has
advanced to73ed590; the earlier reviewed interface basis was52bab9d. Existing AGPAIR/M2-H1/1 bytes,
strict framing, limits and all execution holds remain. Root lifecycle-helper
SOURCE direction was separately approved; that does not answer these bindings.
No Aeg file, listener, key or backend operation is changed here.

## 1. Explicit separate CONTROL and DATA: coordinated proposal pending

The coordinator has now proposed a jointly versioned common descriptor with
explicit DISTINCT numeric CONTROL and DATA endpoints. User adoption is pending.
Preserve AGPAIR1's existing CONTROL-only semantics rather than reinterpret its
sole endpoint as DATA. Do not implement a new descriptor/parser/builder yet.
The earlier separate-local-CONTROL recommendation is retained outside the source
tree as historical proposal evidence; it is superseded by this coordinated path.

The proposed source work preserves M2-H1/1, AGCHECK's104-byte response, fresh
generation, full descriptor digest and8192-byte descriptor cap. New descriptor
bytes require new parser/builder/binding vectors and recalculated D; exact
capability/profile bindings must be frozen jointly before implementation.
No port+1 inference, endpoint fallback, path-derived listener, same-socket binding
or CONTROL/DATA multiplexing is introduced. The existing explicit inspector TLS
DNS identity/anchor and frontend role remain; this proposal provisions no key.
Historical tuple equality still does not prove listener ownership or DATA
readiness. The current client continues to dial AGPAIR1's CONTROL endpoint and
remains unlinked. A shared-listener alternative would change isolation and
budgets; it is not adopted here.

## 2. Actual DATA receiver and private backend snapshot

Aeg owns one real TLS accept/handshake/read lifetime for each DATA connection.
Derive peer identity from that SAME verified connection, admit strict framing and
complete body, then retain its socket and generation through the charged job.
No parsed engineInput, previous AGCHECK, supplied Peer or wire-proof Boolean is
accepted as authentication/original-wire authority.

Load one immutable Aeg-private backend snapshot under the existing protected
inspector owner before DATA admission. Bind common descriptor/generation and
exact route-ID coverage, at most8 routes, to each route's numeric application
address/port, explicit TLS DNS identity/trust and distinct inspector backend-client
certificate/key. Missing/extra/duplicate routes, absent material, mutable config,
ambient roots/proxy/DNS fallback, role reuse, redirects or retries refuse.
Exact protected encoding/path belongs to Aeg's finite loader source design.
These are already required private route semantics, not fields to add to AGPAIR.
Vect never receives the inspector's backend client secret or chooses destinations.

One job owns inspect -> single backend-attempt barrier/exchange -> terminal
logging/transaction Close -> actual socket/body join -> lease release. Recheck
current generation, role/trust, cancellation/retirement immediately before the
attempt; afterward record possible effect and never retry. No callback, allow
receipt, release/reacquire or inert released EngineOutcome can transfer authority.
Keep four requests/eight data sockets, existing wire/body limits, original clocks
and Aeg's four-second S/I shutdown bound. This source path remains unimplemented.

## 3. Honest engine connection metadata: material carrier choice

Aeg internal/bodyowner/metadata.go currently requires nonzero client/server IPv4
AddrPort pairs for ProcessConnection. The six selected fields give public client
IPv4, SNI and Host/port, but not the frontend-observed client source port or numeric
local socket address. DATA peer/local addresses identify the internal hop. They
must not be substituted or combined with dummy ports and labeled original-public.

Recommend a new jointly versioned **strict connection-metadata profile** with
three bounded frontend-observed fields:

| Proposed field | Meaning |
| --- | --- |
| Aegvium-Client-Port | Actual public connection's remote port, canonical decimal1..65535, at most5 bytes. |
| Aegvium-Local | Actual frontend accepted socket's local IPv4 address, canonical at most15 bytes. This is not a claimed pre-NAT Internet address. |
| Aegvium-Local-Port | That actual socket's local port, canonical decimal1..65535, at most5 bytes. |

The authenticated frontend already supplies Client/SNI observations; these three
values have the same explicitly limited provenance, not independent inspector
observation. Require all fields exactly once, bind them to that same actual
request/connection, reserve their names against browser input, and strip them
before application forwarding. Internal hop addresses remain separate transport
facts. Keep the total context<=1024/internal headers<=5120 and every other existing
limit; no budget increase is proposed. Freeze complete byte/effect vectors before
implementation rather than assume three fields fit every serializer.

This IS a separate carrier/capability acceptance change. It must not be sent under old
M2-H1/1; old/new peers must mismatch, with fresh consumed startup generation. A
separate name can be frozen jointly (M2-H1/2 is the existing unadopted normalization
proposal and must not be reused accidentally). Freeze the exact profile P
identifier, recomputed full descriptor D, contract/capability C and response Q,
including old/new mismatch vectors. The current parser's profile field is fixed
at seven bytes; a name is not an implementation-compatible choice merely because
it differs in prose. This adds no normalization, new
protocol, listener, trust issuer or credential. Exact profile bytes remain held.

Alternative: retain six fields and adopt an explicitly limited/unknown engine
connection-metadata policy, deferring policies needing unavailable ports/local
address. That requires its own engine/policy review and is not equivalent to
complete ProcessConnection. No zero/dummy value or internal-hop substitution is
an honest shortcut. Recommend the three-field strict profile so the intended
engine connection phase can use complete truthful observed tuples.

The explicit two-endpoint descriptor direction is already pending with the user;
do not duplicate that question or implement it early. The three-field strict
metadata direction remains a distinct material choice for coordinator review,
with joint P/D/C/Q byte freeze before code. Aeg's private backend loader source
has advanced independently; actual receiver and fused job ownership still need
compatible implementation under the selected contract. No direction decision
approves actual TLS, listeners, key generation, root/helper execution or native
qualification. Missing actual receiver, raw guard, admission/retirement and native
custody/resource proof remain indispensable implementation/qualification gates.
