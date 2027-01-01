# AGPAIR2: distinct CONTROL/DATA source integration

The owner approved a versioned common descriptor with distinct CONTROL and DATA
endpoints, preserving AGPAIR1 and existing control/resource semantics. This is
source-only authority. No port, root/helper, TLS, credential, image or native
service runs are authorized. Historical checkpoints and refusal remain.

This is the Vectivium byte definition and implementation target for joint Aeg
source acknowledgement. Do not claim a completed joint freeze until the Aeg
owner confirms matching bytes. Aeg source basis is73ed590. The packed
[connection-facts profile](connection-facts-profile.md) and its literal vectors
define the required engine facts without new user approval or field-slot growth.
This document supersedes only their earlier endpoint-decision/D/Q implementation
status; their source freezes remain unchanged historical evidence.

## Exact wire definition

All integer lengths/ports/limits are unsigned big-endian. Strings have no NUL or
padding. Preserve the existing string grammar, ordering, anchor and global caps:

```text
8 ASCII bytes "AGPAIR2\n"
32 ASCII lowercase-hex generation G
7 ASCII profile bytes "M2-H1/3"
u8 route_count,1..8; routes strictly sorted by ID, each:
  u8 ID_length, ID[1..32]
  u16 public_DNS_length, public_DNS[1..253], u16 public_port
  64 ASCII lowercase-hex policy/CRS pin bytes
  u8 frontend_peer_count,1..8; sorted unique peers, each:
    u16 DNS_length, frontend_role_DNS[1..253]
  u8 CONTROL_address_length, canonical numeric address[1..45], u16 CONTROL_port
  u8 DATA_address_length, canonical numeric address[1..45], u16 DATA_port
  u16 inspector_DNS_length, inspector_DNS[1..253]
  32 raw SHA256 inspector-server trust-anchor DER bytes
  32 raw SHA256 frontend-client trust-anchor DER bytes
fixed u32 limits:4096,5120,2048,4096,4096
fixed u8 request/data-socket limits:4,8
EOF, total descriptor<=8192 bytes
```

Both ports are1..65535. Each numeric address retains AGPAIR1's canonical IP
rules: no hostname, zone, mapped IPv6, unspecified, multicast or IPv4 broadcast.
The address/port tuples must differ; equal port numbers on distinct numeric
addresses are not inherently the same endpoint. No inferred port+1, alias,
fallback or shared listener. Same inspector DNS role and existing server anchor
apply to both internal operations; no new key, role issuer or trust store field.
Every production pair must have the same CONTROL/DATA tuples, inspector role
and two anchor pins across its routes; the selected frontend role must be
permitted in every route. Structural parsing alone is detached data and cannot
grant that production binding or lifetime.

AGPAIR1 remains byte-for-byte its CONTROL-only grammar and M2-H1/1. It has NO DATA
endpoint, and no caller may infer one. AGPAIR2 requires M2-H1/3; it never makes
AGPAIR1/profile3, AGPAIR2/profile1, or unadopted M2-H1/2 valid. No downgrade or
version guessing. The additional endpoint consumes existing8192-byte capacity;
the whole cap may dominate per-field maxima and is never raised.

## Control and lifetime binding

Keep the existing fixed control operation `POST /_aegvium/m2-h1-1/pair`, exact
104-byte body and close-only HTTP/1.1 response grammar. The historical path names
the control protocol, not an inferred application profile. The immutable local
descriptor chooses P; no wire-supplied header selects a capability:

```text
D = SHA256(ALL descriptor bytes, including version, P and BOTH endpoints)
C = SHA256(P)                  # P1 or P3 as explicitly validated above
Q = "AGCHECK1"[8] || G[32] || D[32] || C[32]  #104 bytes
```

The actual control client dials only CONTROL and uses the existing explicit TLS
identity/anchor and frontend role. DATA changes must change D/Q even if CONTROL
does not change. A successful comparison remains past DATA after one close,
never an allow, history token, Ready result or actual HAProxy/inspector owner.
Existing one attempt, original2s total, one-second stage bounds, cancellation,
one-close semantics and sticky uncertainty stay intact. Public startup refusal
and default required-WAF refusal stay until actual complete admission qualifies.

Protected consumed-generation inventory must recognize historical C1 and new C3
without deleting/resetting/partitioning its namespace. The current local consume
record must still derive from its exact validated local descriptor. The same G
cannot be reused for another profile; actual O_EXCL, not C or tuple equality,
enforces nonreuse. Unknown capability/history/ownership refuses. This is source
compatibility work, not a migration/write or rollback-free storage proof.
The uncalled private paired-HAProxy launch leaf additionally refuses a C1-only
local record: C3 profile eligibility is necessary, never DATA/engine/containment
readiness. Public RunSource remains an unconditional pre-effects refusal.

## Finite behavioral TDD and integration boundary

1. Retain the independent313-byte AGPAIR1 fixture and104-byte Q exactly. No DATA
   projection exists, and the old complete control request stays exact.
2. Freeze independent literal AGPAIR2 bytes/Q before builder tests. Builder,
   parser, projection, local record and actual control-request source agree on
   BOTH explicit endpoints, full D and P3 C. Returned data is copied/inert.
3. DATA-only address/port mutation changes D/Q but never the selected CONTROL
   destination. CONTROL-only mutation changes D/Q and CONTROL, never DATA.
   Reject same tuple, port0, noncanonical/invalid address, profile/version swap,
   truncated/trailing bytes, altered fixed limits, bad order and whole-cap+1.
4. Cross-route role/anchor/CONTROL/DATA mismatch refuses the actual pair binding.
   Parser/builder success alone grants no authentication or transport authority.
5. Mixed historical C1/new C3 records remain bounded inventory DATA. Unknown C,
   malformed G/magic/length or partial records refuse; no generation namespace
   reset. Keep existing4096 records,104 bytes each and original clocks.
6. Run only bounded cached pure Go/source cross-build/vet and independent source
   review. Never call NewSource/Match, TLS/X509 credential constructors, protected
   history/writer/child/launcher/native bodies or listeners. Portable byte controls
   are not original-wire/no-second-effect/resource qualification.

Actual DATA is frontend HAProxy -> Aeg's same-verified-connection receiver ->
one private fixed backend attempt. Descriptor projection is configuration, not
that DATA receiver. The receiver must retain the same request/body/socket/engine
lease through inspection, attempt barrier, exchange, terminal logging/Close and
actual join before release. No transferable allow record or release/reacquire.
Vect still needs closed typed frontend configuration/actual observation binding
and first-DATA/retirement control; Aeg owns receiver/private backend/job source.
The prior raw-header guard stays partial and unqualified; P3 preserves the same
strict original-wire requirements and supplies no normalization exemption.
Only compatible adopted source may be wired. Missing owner acknowledgement or
actual admission contracts block that dependent integration; no equality-only
surrogate, native activation or new generic model framework fills the gap.
