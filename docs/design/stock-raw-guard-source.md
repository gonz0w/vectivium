# Stock initial-header guard: finite source design

Scope: candidate configuration fragment for the already selected close-only,
one-request M2-H1/1 profile. This does not narrow the general Vectivium h1/h2/
keep-alive baseline or enable required WAF. No engine patch, new runtime/parser,
listener, credential operation or contract normalization is adopted. Complete
framing/byte fidelity and native enforcement remain unqualified.

Use one explicit local TCP frontend rule list with the upgrade-capable default
TCP mux, verified TLS and h1-only upgrade. Do not force `proto none`. No defaults
capture rules, HTTP fetch or HTTP upgrade may precede the guard. The enclosing
qualified configuration must provide finite inspection/parent deadlines and
scratch space for at least8193 ASCII bytes. This fragment owns no deadline or
parent clock, and cannot be installed as a complete configuration.

## Actual stock-rule source

Each ordinary ACL MISS restarts this local list. First wait for input or reject
at WAIT_END. Clear every namespaced capture/count variable on each evaluation.
Copy req.len to an integer capped4096; derive expected hex length by multiplying
by2. Capture req.payload(0,0),bytes(0,4096),hex,lower in a set-var action: FINAL
sampling clips short binary input without a BIN-to-string/NUL truncation. Every
capture must exist; its ASCII length minus expected length must be exactly0.
No current raw byte is treated as a C string. Converter/variable errors fail
closed; no stale variable or silent truncated hex can become evidence.

The complete-prefix expression is over hex ASCII: one nonempty request line,
CRLF, zero or more HTTP token-name/colon/value/CRLF lines and the first empty
CRLF. It excludes NUL, bare CR/LF, folded lines and non-header control bytes;
field values permit HTAB, space/visible bytes and obs-text. It does not parse a
method, authority, numeric length, body or policy, or impose the unadopted
normalization proposal's field whitespace/Connection grammar. Those existing
M2 obligations remain separate. Incomplete prefix waits; final incomplete/full/
error input rejects. A complete header ending at4096 is eligible; a terminator
past4096 is not. Body and coalesced next-request bytes are never counted as header.

After positive completeness, retain exactly that first header as bounded hex.
Require its full grammar/length and capture presence again using ONE positive
policy expression: ordinary field lines exclude CL and forbidden field names;
zero or one distinct CL line may occur between ordinary lines, with no comma in
its value. Thus duplicate CL, comma lists and unsupported Transfer-Encoding,
Content-Encoding, Trailer, Expect or Upgrade cannot produce a positive match.
A regex error/limit failure must fail the positive gate, never masquerade as a
negative forbidden-field test. Do this before HTTP parsing can erase evidence. This is a partial original-framing guard, not full
M2 acceptance: valid single-field numeric/method/body/target/route/reserved-field
and signed-byte preservation checks are still required. In particular this does
not claim leading-zero/OWS serialization preserves signed Content-Length.

Set a private seen marker then switch-mode http proto h1, which ends the TCP
rules. Reject any later TCP-rule entry with that marker. Require HTTP first-request
refusal and close semantics in the enclosing selected profile. No guard covers
raw bytes of later keep-alive streams after permanent upgrade. That is already
outside M2-H1/1 and remains a general-baseline limitation, not a newly adopted
restriction. No default backend, HTTP acceptance or Ready result is added. Session storage
charges two hex strings of at most8192 bytes each plus count/expected/seen and
variable metadata; transient conversion scratch is additional, not hidden in
the4096-byte wire ceiling. Actual allocation and CPU/FD limits remain unqualified.

## Independent behavioral TDD before code

- Frozen literal request bytes and complete prefix length; extra body/next-request
  header-like bytes do not create duplicate-field evidence.
- Every prefix fragmentation, short requests,4096/4097 header boundary, long body,
  NUL/control/obs-fold/bare-LF and non-ASCII values through real byte encoding.
- Equal/conflicting/nonadjacent/case-varied duplicate CL; comma lists; every
  unsupported framing header; harmless CL-like text inside another value/body.
- Configuration rule ordering: all fresh captures and truncation checks before
  grammar, original-framing rejects before first HTTP fetch/upgrade, explicit
  WAIT_END terminal rejection, first-request marker and no defaults/global mode.
- Actual production regex literals must run in an already installed PCRE2 tool
  using memory/stdin public fixtures only; no new installation. This is portable
  regex evidence (Mac10.47), not HAProxy3.2.25/OpenBSD PCRE2-10.48 configuration,
  quoting, action/capture/quota, TLS/mux, timing, second-effect or resource proof.
- No Go parser simulator, fake authenticated connection or positive Ready is
  created. Config generation and pure regex controls never call TLS, helper,
  writer or launcher. Required-WAF preview refusal stays unchanged.

Stop if the rules cannot remain small/auditable or a failure path cannot be
expressed honestly. Any newly necessary acceptance restriction or parser-policy
change returns for joint review rather than being hidden in a regex. Exact
HAProxy config syntax/regex build and full wire/effect qualification remain gates.
