# M2a behavioral specification — before implementation

| Oracle | Required observation |
| --- | --- |
| Minimal useful flow | Valid stdin model checks successfully and renders complete deterministic candidate with exact host routing, default deny, frontend h1/h2 and verified backend TLS |
| Stable plan | Reordering pools, hosts and server lists preserves candidate bytes; uppercase DNS normalizes without duplicate aliases |
| Model ambiguity | Duplicate keys at every nesting level, unknown fields, null, trailing values, over-limit bytes/depth/counts and invalid UTF-8 all fail with empty stdout |
| Bad routes | Duplicate host, missing pool, unused pool, unsupported required-WAF/path/auth/h3 input and injection attempts fail before output |
| Unsafe resources | Missing cert/CA/SNI, relative/traversing/injected paths, malformed/scoped/zero-port endpoints, multicast/unspecified backends and duplicate addresses fail |
| Authority | CLI supports only check/render; stage/apply/recover/shell/raw config are unavailable; tests use missing certificate files to prove compilation does not depend on reading them |
| HTTP oracle | Wrong version, status, ALPN, body or nonzero curl status never emits PASS, including when the function is used in an if-condition |
| TLS oracle | Each case retains distinct exact exit and stderr; expected peer trust/name exit 60 passes only with its corresponding diagnostic; success, timeout, connect, unrelated handshake and generic receive error cannot pass |
| mTLS oracle | Expected certificate-required/unknown-CA/bad-certificate TLS alerts and predeclared exit statuses classify; generic receive/handshake errors and delivered origin body fail/inconclusive |
| Evidence loss | Missing/empty/malformed metrics, duplicate case directory, wrong positive-control case or missing files cannot produce a negative-case pass |
| Portable boundary | Synthetic denied read/write/network checks precede candidate execution; source cannot be written; owned temporary output only; wall/resource/process limits and cleanup recorded |

Use table-driven adversarial inputs and golden expected config, not assertions
that duplicate implementation logic. CLI tests invoke its command dispatcher
with in-memory streams. Shell-oracle tests execute the real shared library using
a fake curl with deterministic status/files; no live endpoint, TLS key or VM.
Tests fail first against absent implementation; then run the same tests on the
implementation. Native delivery, error strings/versions and storage/helper
semantics are explicitly outside the portable claim.
