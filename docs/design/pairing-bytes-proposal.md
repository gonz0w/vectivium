# Proposed normalized-profile companion pairing bytes

Status: **PROPOSED for joint Aegvium review; unadopted**, 2026-10-20. This is the
exact-byte companion to [the normalized-input proposal](normalized-inspector-amendment.md),
not an adapter, public configuration format, live control endpoint or readiness
implementation. M2-H1/1 remains selected; required-WAF refusal, the validation
pause and all native/engine/package/containment gates remain unchanged.

Source basis is Vectivium9159b251d159564f2e072157197110a9b15032d9 and Aegvium
a69572576eb401406df7d174bdb55512531ed7d7's proposed
[M2-A01 EDD](https://github.com/gonz0w/aegvium/blob/a69572576eb401406df7d174bdb55512531ed7d7/docs/milestones/M2/ADAPTER-EDD.md)
and [TDD](https://github.com/gonz0w/aegvium/blob/a69572576eb401406df7d174bdb55512531ed7d7/docs/milestones/M2/ADAPTER-TDD.md).
No Aegvium file, accepted interface or historical evidence is changed here.

## Exact proposed differences from M2-A01's old-profile bytes

1. The descriptor's seven contract bytes are literal ASCII `M2-H1/2`.
2. Keep descriptor encoding magic `AGPAIR1\n` and preflight magic `AGCHECK1`:
   their layouts do not change. They identify encoding versions, not permission
   to substitute old-profile semantics. Unknown or mismatched profiles refuse.
3. The preflight's final32-byte capability value is **C**, defined below, rather
   than SHA-256 of only the old seven-byte profile label. This intentionally binds
   the exact reviewed normalization rules, not just the name. Both owners must
   agree on these bytes; there is no old-label hash fallback or negotiation.
4. The proposed control operation is `POST /_aegvium/m2-h1-2/pair`; its body remains
   exactly104 bytes and the successful response body is the locally constructed
   identical tuple. The future `Aegvium-Contract` context value is `M2-H1/2`.

Everything in this section is a proposed joint change, not a claim that the old
M2-A01 design or either runtime already implements it.

## Frozen rule identity and hashes

Let **R** be the32 raw bytes represented by SHA-256
`41552c37cdb549074ef3ff3324264d6dac5c0b353fb9b43c85ae839b741ebad9`.
This is the complete exact `docs/design/normalized-inspector-amendment.md` blob at
the Vectivium source basis above, with its original UTF-8/LF bytes. The entire
frozen proposal is pinned, including its exact CL grammar, rejection list,
Connection/context allowlist and original/inspection/backend/effect obligations.
No current checkout, document reserialization or moving branch is hashed at
runtime. A future implementation compiles in the jointly approved constant.

**C = SHA-256(ASCII("M2-H1/2") || R)**. The hash input is exactly39 bytes:
seven ASCII bytes followed immediately by32 raw digest bytes, with no separator,
NUL, hex encoding, length prefix or newline. The fixed widths make concatenation
unambiguous. Hashing the64 printable hex characters instead is a mismatch.
Pinning this document does not prove an implementation obeys it. Any later rule
revision needs explicit joint review, a new binding and fresh consumed generation;
reusing a name cannot silently preserve the old capability claim.

Let **D = SHA-256(P)** where **P** is the complete validated pair descriptor below.
Digest comparison is over all32 raw bytes. A generation token is neither D nor C.
No supplied digest can replace validation of P or trusted local prepared facts.

## Descriptor P, complete encoding

Use M2-A01's existing proposed field order and8192-byte inclusive global cap. All
integers are unsigned big-endian. Lengths count subsequent bytes, never characters
or terminating NULs. Text is canonical ASCII under the existing M2-H1 grammar;
zero length, unknown/trailing bytes, duplicate entries and noncanonical encodings
refuse. No optional field, alignment, padding, TLV or JSON wire representation exists.

```text
8 bytes 41 47 50 41 49 52 31 0a                  # AGPAIR1 LF
32 ASCII lowercase-hex generation bytes
7 bytes 4d 32 2d 48 31 2f 32                     # M2-H1/2
u8 route_count (1..8)
for each route, sorted by raw ASCII route ID (unique):
  u8 ID_length (1..32), route ID
  u16 public_DNS_length (1..253), canonical public DNS, u16 public_port (1..65535)
  64 ASCII lowercase-hex policy/CRS pin bytes
  u8 frontend_peer_count (1..8)
  for each peer, sorted by raw ASCII DNS (unique):
    u16 DNS_length (1..253), exact canonical frontend-role DNS SAN
  u8 inspector_address_length (1..45), canonical numeric IP, u16 inspector_port (1..65535)
  u16 inspector_DNS_length (1..253), exact canonical inspector-server DNS SAN
  32 raw SHA-256 bytes of inspector-server trust-anchor DER
  32 raw SHA-256 bytes of frontend-client trust-anchor DER
u32 public_headers=4096, internal_headers=5120, target=2048,
    request_body=4096, response_body=4096
u8 requests=4, data_sockets=8
EOF
```

Sort uses byte order, without locale/case folding. An entry with one ID/DNS as a
prefix of another sorts shorter first. Do not sort received bytes into validity;
noncanonical ordering rejects. The total cap may dominate individual maxima.
An above-cap descriptor refuses as a whole, even if all fields fit individually.
Canonical numeric addresses are unbracketed and have no zone/CIDR/port suffix;
IPv4 has no leading zero octets, and IPv6 uses lowercase compressed notation.
The golden examples deliberately use unambiguous documentation addresses.
Future parser admission still needs the complete independently frozen boundary
corpus from M2-A01; two small positive examples do not qualify every grammar case.

P contains public route/role/trust fingerprints and fixed limits only. Inspector
backend endpoints/roles/trust and private keys remain separate immutable local
configuration; no private material belongs in P. The operator startup owner must
consume a fresh generation durably before any serving state. These synthetic
bytes create no history, paired startup, actual TLS role or serving readiness.

## Exact preflight tuple Q

```text
offset  length  bytes
0       8       41 47 43 48 45 43 4b 31           # AGCHECK1
8       32      the exact ASCII generation from validated local P
40      32      D, raw SHA-256 of complete P
72      32      C, raw normalized-profile/rules binding
104     0       EOF
```

No text hex, optional tail, content encoding or chunking is permitted. Request
Content-Length is exactly104. Success returns200 with this same104-byte tuple
constructed from local prepared facts, rather than blindly echoing input.
Malformed tuple returns400; well-formed generation/D/C mismatch returns409;
unprepared state or control-capacity refusal returns503, close-only. TLS role
failure is a handshake failure. These are proposed outcomes, not executed results.
The control capacity/timing and fixed separate listener remain as proposed in
M2-A01. This appendix freezes body bytes, not an invented TLS credential or a
complete HTTP header serialization. No application route shares the operation.

Prepared, pair-matched and serving-ready remain distinct. Exact Q or a replayed
200 response never authorizes a request/backend attempt. Old M2-H1/1, a label-only
M2-H1/2 hash, a different R, mismatched generation/D/C, retired state or absent
history cannot negotiate into the proposed profile. No fallback or origin bypass.

## Independent frozen vectors and review boundary

The companion JSON is **fixture data only**, not product configuration or a new
JSON API. It records complete literal descriptor/preflight hex, lengths, D/C and
semantic inputs so the other owner can independently reconstruct every byte.
Synthetic `.test` names, documentation IPs, generation strings, policy pins and
trust fingerprints are unrelated to any real key, DER certificate or deployed
policy. No certificate/key is generated or asserted by these placeholders.

Two positive descriptors exercise one IPv4 route and two sorted IPv4/IPv6 routes
with sorted multiple frontend peers. Negative exact-byte controls distinguish
wrong generation/digest/C, old-profile and label-only hashes, invalid magic,
truncated/extra tuple bytes, wrong fixed limits and noncanonical route/peer order.
Expected results are independently authored design requirements; no candidate
encoder/parser, receiver, handshake, engine, package or native fixture runs here.

Before adoption, Aegvium must review P, C and Q together, including the deliberate
capability-hash change and complete positive/negative bytes. Parser/source work
requires its own scope. Exact package normalization/rejection and second-effect
proof, engine/backend containment, lifetime/resources and fresh native admission
remain separate gates. No further proof is invented without execution authority.
