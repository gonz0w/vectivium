# Strict connection-facts profile: owner coordination freeze

Status: Vectivium source definition for joint Aegvium acknowledgement, not a
runtime implementation or a claim of completed joint adoption. This is routine
representation of the actual connection facts already required by the adopted
engine contract. It requires no additional user direction decision. Preserve the
26-file r4 checkpoint. This document supersedes section3 of the earlier
`data-interface-binding-proposal.md`: three additional header fields and a new
user-approval question are not the selected source recommendation.

The distinct CONTROL/DATA descriptor decision is still pending. No descriptor,
parser, builder, control path, listener, TLS constructor or serving code changes
here. Aeg source basis is clean73ed590a9caa81692c9c4298ea225b11ae3ea348;
`internal/bodyowner/metadata.go` requires complete IPv4 client/server AddrPorts.
Current `requestctx` admits at most64 total fields, including six context fields.

## Exact version and representation

Freeze application profile P as the seven ASCII bytes `M2-H1/3`:

```text
P_hex = 4d322d48312f33
C = SHA256(P)
C_hex = 78fc979225e6781530d791eb6156d06949a083313d02f6cf3cc0b1b68bbd0b35
```

This remains the strict original-wire H1 profile. It adds no normalization,
method/content/streaming capability, persistence, retry, destination or role.
`M2-H1/1` remains the historical six-field profile. `M2-H1/2` is the separate
unadopted normalization proposal and is not reused. No negotiation or downgrade.
Both producer and receiver must bind P to their immutable startup configuration;
an old/new mismatch refuses before serving. C binds format/capability, not truth
of an individual observation. Fresh consumed G remains mandatory.

There are still EXACTLY six unique case-insensitive reserved context names:

| Canonical emitted name | Value |
| --- | --- |
| Aegvium-Contract | Exact `M2-H1/3`, seven bytes. |
| Aegvium-Route | Existing configured route ID grammar,1..32 bytes. |
| Aegvium-Generation | Existing32 lowercase-hex G; zero is DATA, never freshness. |
| Aegvium-Request | Existing1..64 ASCII alphanumeric/underscore/hyphen correlation ID. |
| Aegvium-SNI | Existing canonical lowercase ASCII DNS,1..253 bytes, actual public TLS SNI. |
| Aegvium-Connection | Exact `remote-ipv4:remote-port/local-ipv4:local-port`, at most43 bytes. |

The last field REPLACES `Aegvium-Client`; it is not a seventh field or an alias.
Under this profile old Client or separate Client-Port/Local/Local-Port names are
unknown reserved fields and reject. Required names occur exactly once; reject
duplicates before map insertion, missing/unknown names, comma joining, folding,
NUL/control bytes and unexpected whitespace. Canonical emission order is the
table order, with `Name: Value\r\n`; receiver acceptance does not require order
or canonical name casing. Values themselves are exact canonical ASCII.

Connection value grammar, with no brackets, zones, escaping or whitespace:

```text
connection = ipv4 ":" port "/" ipv4 ":" port
ipv4      = four decimal octets separated by "."
octet     = 0..255, no leading zero except the single byte "0"
port      = 1..65535, canonical decimal, no sign or leading zero
```

Require canonical IPv4 roundtrip and exact nonzero16-bit port roundtrip. Reject
IPv6/mapped IPv6, DNS, hexadecimal forms, extra delimiters and suffix bytes. Do
not invent a new address-range policy: these are existing IPv4 connection facts,
not a claim that every lexically possible tuple corresponds to a real socket.

## Provenance and engine mapping

The frontend derives all four components from the SAME actual accepted public
TCP/TLS connection whose SNI, request and complete body it forwards. The remote
tuple is that connection's observed peer; the local tuple is its actual accepted
local socket endpoint. Capture immutable facts before any address rewriting.
They are not Host/route/inspector/backend endpoints, configured wildcard binds,
Forwarded/PROXY claims, browser input or inferred pre-NAT Internet endpoints.
No set-src/set-dst/transparent/proxy metadata may silently substitute for these
facts. Actual producer binding remains a source/native qualification obligation;
stock fetch names alone do not establish provenance. Missing facts refuse the
affected source path; no dummy port, fallback, recovery from a receipt or guess.

Keep route public port separately for the existing SNI/Host authority check. A
local socket port can differ from that public port after translation; do not
rewrite it to make them equal. Under the same owned request lease, Aeg maps:

```text
engine client = AddrPort(remote-ipv4, remote-port)
engine server = AddrPort(local-ipv4, local-port)
publicPort    = immutable selected route's public authority port
```

The actual DATA receiver independently authenticates the allowed frontend from
its SAME verified internal connection, checks current G/P/route/SNI/Host and
owns the body/socket/engine lease through its one backend attempt and terminal
join. TLS authenticates the frontend's observation claim; Aeg does not thereby
independently observe the public connection. There is no new issuer, transferable
allow receipt, supplied Peer constructor or independent public-client attestation.
Parsed tuples alone do not grant admission or become backend destinations.

## Limits, disclosure and byte fidelity

Three added fields would consume three of the existing64 total field slots,
reducing possible application fields from58 to55. Packing the required facts
into the replacement field keeps six context fields and58 application slots.
No field-count or allocation ceiling is raised.

For the same maximum route/request/SNI/G lengths, canonical context wire bytes
increase from514 to546: each field charges name +2 bytes ": " + value +2 CRLF.
The additional32 bytes fit the unchanged1024-byte context ceiling. At4096 public
request-line/header bytes, the combined maximum is4642, below the unchanged5120
internal header ceiling. Generic field-name128/value4096 limits and64 total fields
remain unchanged; the new field's narrower43-byte limit is explicit above.
Do not reserve the full1024 and then omit real allocations;
copies/engine storage stay charged to existing resource ceilings. Actual hard
allocation/CPU/FD/storage measurements remain unqualified.

Public methods, targets, Host, signed field values and body bytes retain the
existing strict admission and byte-fidelity obligations. Context insertion cannot
repair or re-sign them. The frontend rejects ALL externally supplied Aegvium-*
and existing spoofable forwarding fields; it never accepts these observations
from application headers. Aeg removes every reserved context field before
application forwarding and never projects these values into responses or logs.
The existing inspector/engine is the only recipient of these already required
facts. No new external destination, backend disclosure, raw-value log, diagnostic
receipt, metric label or persistence is added. Keep only existing bounded error
classes/counts. All application signature/hop-by-hop fidelity and no-second-effect
gates remain; this representation supplies no exemption.

## Pair binding and finite completion boundary

P/C and the literal carrier vectors are fixed here for owner coordination.
AGPAIR1 remains CONTROL-only/M2-H1/1; no AGPAIR1 profile3 descriptor is made valid.
The pending versioned distinct-endpoint descriptor must eventually bind the same
P and BOTH explicit endpoints in its complete bytes. Its D and Q cannot honestly
be frozen before that descriptor is selected:

```text
D = SHA256(complete selected new descriptor bytes)
Q = ASCII("AGCHECK1") || ASCII(G)[32] || D[32] || C[32]  #104 bytes
```

Do not hash a patched old fixture and call it the new two-endpoint descriptor.
Control HTTP path/version and parser/builder compatibility must be frozen jointly
with that source change; none is selected or implemented by this document.
Fresh G, full D,8192 descriptor bytes and every existing runtime limit remain.

The protected consumed-generation namespace stays continuous across profile
changes. Never create a new namespace or ignore an older record to reuse G.
Future source must distinguish the active local profile's tuple from inventory
of explicitly recognized historical profiles: preserve old C1 records and their
generation exclusions while accepting the new C3 record shape. Do not simply
replace the current C1 inventory constant with C3, delete records, infer a new
capability from wire input or treat a migration as evidence of rollback-free
custody. The present helper/client/parser remain unchanged and refuse P3; this
compatibility work belongs to the later jointly bound source implementation.

The [literal vectors](connection-facts-vectors.json) are inert public synthetic
oracles: canonical carrier, engine mapping, exact maximum accounting, invalid
values and old/new reserved-name/profile mismatch. They execute no parser and
prove no socket observation, TLS, header fidelity, effect or resource behavior.
Aeg owner acknowledgement and matching source bytes are still needed to call
this a JOINT freeze; the parent coordinates that acknowledgement. No new user
permission is requested. Endpoint-dependent integration stops pending its
existing decision; actual DATA/root/native/credential/network execution stays
held. No generic schema engine or new model framework is introduced.
