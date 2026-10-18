# Primary sources and evidence boundaries

Read 2026-10-18. Immutable GitHub source identities and retrieved-byte SHA256 are
in [source-pins.json](source-pins.json). Reference source files were read in the
task workspace, not vendored into this product. Moving manual pages are recorded
below and must be replaced by exact-target manuals at M1. Retrieval is research,
not package/native acceptance. Do not treat a moving current recipe as stable.

| Source | Observation and limit |
| --- | --- |
| [OpenBSD 3.2.23 recipe](https://github.com/openbsd/ports/blob/6561d015d65b17972e5c00e581b8813f0c431374/net/haproxy/Makefile) | Enables USE_QUIC/USE_PROMEX/USE_OPENSSL, base ssl/crypto linkage, PCRE2; NO_TEST=Yes. Historical research input, not selected stable package. |
| [Observed newer recipe](https://github.com/openbsd/ports/blob/2d508744d1d6a2867856f4f5bb3263b38ce5e4f8/net/haproxy/Makefile) | 3.4.7 and net/socat RUN_DEPENDS at pickup; same QUIC/PROMEX intent. This changes the dependency question; 3.2 docs cannot qualify this package. |
| [HAProxy v3.2.0 INSTALL](https://github.com/haproxy/haproxy/blob/e134140d282c006417945d78e7964cc8fa14586a/INSTALL) | OpenBSD/LibreSSL/QUIC example at lines 50–52; frontend QUIC experimental at 501–505. Supports research, not operational proof. |
| [v3.2.0 configuration](https://github.com/haproxy/haproxy/blob/e134140d282c006417945d78e7964cc8fa14586a/doc/configuration.txt) | HTTP mux/ALPN frontend/backend h2 options and h3 frontend boundary; ACME section 12.8 at 30245ff is experimental, HTTP-01 limited and requires external cert/key dumping. Test gRPC/WS behavior separately. |
| [v3.2.0 management](https://github.com/haproxy/haproxy/blob/e134140d282c006417945d78e7964cc8fa14586a/doc/management.txt) | Runtime API has selected certificate/map/server/operational actions, not general full-config replacement. Runtime ACL changes can be lost on reload; persistent model required. |
| [v3.2.0 license](https://github.com/haproxy/haproxy/blob/e134140d282c006417945d78e7964cc8fa14586a/LICENSE) | Records GPL core, LGPL exportable includes, file exceptions and OpenSSL linking exemption. Audit exact-version files before distribution. |
| [Ports guide](https://www.openbsd.org/faq/ports/guide.html) and [testing guide](https://www.openbsd.org/faq/ports/testing.html) | Follow ports layout/style, license handling, patches and real test methodology. Do not adopt their submission/contact steps: user prohibits external contact. |
| [Package FAQ](https://www.openbsd.org/faq/faq15.html) | Keep release/packages/ports coherent; prefer official packages and verify matching target metadata. No actual package fetched/installed here. |
| [acme-client](https://man.openbsd.org/acme-client), [acme-client.conf](https://man.openbsd.org/acme-client.conf), [httpd](https://man.openbsd.org/httpd), [httpd.conf](https://man.openbsd.org/httpd.conf) | Base lifecycle/challenge candidates; exact release manuals, ownership and recovery tests still required. |
| [pledge](https://man.openbsd.org/pledge) | Defines the API; being hosted on OpenBSD does not establish HAProxy sandboxing. No actual upstream HAProxy pledge call verified here. Beta is not pledged. |
| [Suite Standards](https://github.com/gonz0w/suite-standards) | Private canonical source; unauthenticated web returned 404. Existing authenticated GET resolved main to the pinned commit in standards/adoption.json; local Git object read without checkout mutation. |

The v3.2.0 tag resolves through annotated tag object
`2bca48247ad27ba9e68b246a00cd63d72e54970e` to commit
`e134140d282c006417945d78e7964cc8fa14586a`. Hashes describe actual retrieved bytes,
not a cryptographic endorsement of upstream. No absence-of-pledge claim is made
from a partial source review. A full exact-source/port-patch audit remains required.

## Version-specific follow-up

The [static package proposal](feasibility/2026-10-18-static-proposal.md) records
recipe commit dates, exact OpenBSD 7.9-stable HAProxy 3.2.25/package/TLS closure,
archive/file hashes and its bundled documentation. The 3.2.0 observations above
remain historical; notably DNS-01 was added by 3.2.25, while external persistence
and experimental frontend QUIC remain documented. No cross-version functionality
or native pass is inferred. Original immutable source records are preserved.

The [static signature follow-up](feasibility/signature-crosscheck.json) now records
existing-OpenSSL Ed25519 verification of the seven package archives, signed
compressed blocks and 761 packing-list file hashes against official reference
keys, plus the signed base checksum list. It is a developer-controlled static
cross-check, not native acceptance or an independently established offline trust
anchor. Media/errata payload and loaded TLS versions remain unverified.

The [ARM64 Mac option](feasibility/mac-arm64-static-evidence.json) adds a separate
official 7.9 release closure (HAProxy 3.2.15, PCRE2 10.44, curl 8.19.0), exact ELF
imports, SHA256 and signature/block/file cross-checks. It is not blended with the
updated amd64 package record. Media/patch directory sizes are included to bound
the complete input set; their payload verification and actual VM behavior remain
pending. The owner retains local Mac first, homelab later.
