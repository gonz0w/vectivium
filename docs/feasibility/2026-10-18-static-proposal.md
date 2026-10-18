# First feasibility proposal — static research, 2026-10-18

Updated reference tuple: **OpenBSD 7.9 amd64, official 7.9-stable HAProxy 3.2.25**,
with matching 7.9 base errata/package updates. This is no longer a prerequisite
for the first functional test. Preserve the owner's local-Mac-first plan: the
[revised packet](baseline-fixture-approval.md) recommends a bounded ARM64/HVF
release-package probe, with explicit local amd64/TCG alternative if testing the
updated 3.2.25 package first is preferred. This is the current official release
at observation, released May 19, 2026. It is a proposed native experiment target,
not an installed/qualified product. [Static evidence](static-package-evidence.json)
contains exact archive hashes, dependency declarations, ELF DT_NEEDED and source
hashes. No downloaded code/binary has been installed or executed.

The owner subsequently made HTTP/3 optional: HTTP/1.1/HTTP/2 security, ease,
certificate persistence and recovery now drive the first experiment. HTTP/3 is
disabled by default until O01 qualification and cannot block beta. The concrete
[baseline fixture approval request](baseline-fixture-approval.md) supersedes the
original QUIC-oriented experiment scope; no runtime approval has been granted.

## Local Mac first; homelab hardware later

HTTP/1.1/HTTP/2 do not require amd64. Installed QEMU 11.1.1 advertises ARM64 HVF
and x86 TCG on this arm64 Mac; required firmware is already present. Prefer the
small ARM64/HVF functional probe, whose exact official release closure is
[recorded separately](mac-arm64-static-evidence.json). It uses HAProxy 3.2.15,
PCRE2 10.44 and curl 8.19.0 because the aarch64 stable binary-update directory is
absent. This is not current-version security clearance or qualification of 3.2.25.

The updated 3.2.25 amd64 tuple below remains a coherent official stable reference.
If its exact-version coverage is required for the first probe, use the existing
Mac's bounded TCG alternative after explicit approval, with functional-only,
non-performance/non-isolation claims. A fresh unknown x86 KVM host is not required.
Future actual-amd64 hardware qualification/performance belongs to the homelab
phase. A matching ARM64 stable-ports build would need a separate build plan;
neither architecture is silently qualified by evidence from the other.

## Resolve historical/current/release sources

| Snapshot | Exact source/date | Meaning |
| --- | --- | --- |
| Historical master 3.2.23 | Git 6561d015d65b17972e5c00e581b8813f0c431374, 2026-08-30 16:14:55 UTC | The earlier supplied recipe; not current on this readback |
| Current master 3.4.7 | Git 2d508744d1d6a2867856f4f5bb3263b38ce5e4f8, 2026-10-15 14:24:40 UTC | Current ports research; adds socat; not the chosen release package |
| 7.9 release 3.2.15 | CVS Makefile 1.134, 2026-03-21; official 7.9 release archive listing | Original release package, not stable-update version |
| 7.9-stable 3.2.25 | CVS Makefile 1.134.2.6, 2026-09-29 14:08:46 UTC | Matching stable recipe and official amd64 package proposed here |

Both current-recipe GitHub API and official CVS history agree on the newer master
version/date. The supplied earlier retrieval time/bytes are unavailable, so this
record does not invent a cache explanation. Immutable original research pins are
preserved. Neither master recipe is substituted into a 7.9 release installation.

## Complete declared package and TLS closure

| Role | Official package | Channel | Declared package dependencies |
| --- | --- | --- | --- |
| Engine | haproxy-3.2.25 | 7.9 packages-stable/amd64 | pcre2-10.48 |
| Runtime library package | pcre2-10.48 | 7.9 packages-stable/amd64 | bzip2-1.0.8p0 |
| Transitive package | bzip2-1.0.8p0 | 7.9 packages/amd64 | None |
| Test client only | curl-8.22.0 | 7.9 packages-stable/amd64 | ngtcp2-1.22.1, nghttp2-1.68.1, nghttp3-1.15.0 |
| Test client libraries | ngtcp2-1.22.1, nghttp2-1.68.1, nghttp3-1.15.0 | 7.9 packages/amd64 | None |

All seven archive SHA256 values match their official channel's published SHA256
listing. At the original static snapshot, signatures had not been verified. The
later [read-only signature cross-check](signature-crosscheck.json) now verifies
all seven Ed25519 signatures with the existing OpenSSL, every compressed block,
and all 761 regular payload file hashes against +CONTENTS. Tampered signatures
and blocks were rejected. No signify tool or trust configuration was installed.
The reference public key came from official source and matched the release page;
this is not an independently preexisting offline trust anchor or native pkg_add
acceptance. The approved guest must still verify against its independently trusted
release key and verify media/errata before use.

HAProxy ELF imports exactly libc.so.103.0, libcrypto.so.57.2, libpcre2-8.so.0.9,
libpcre2-posix.so.1.0, libpthread.so.28.1, libssl.so.60.2 and libz.so.7.2. Its
embedded build text identifies LibreSSL 4.3.0, zlib 1.3.2, TARGET=openbsd and
USE_OPENSSL/USE_QUIC/USE_PROMEX/USE_PCRE2/USE_ZLIB. The stable recipe agrees.
USE_OPENSSL is HAProxy's API build flag; it does not mean a ports OpenSSL package
is needed. There is no socat, Lua or separate TLS-package dependency in this
chosen engine closure. Bzip2 is installed transitively for the PCRE2 package's
tools, although HAProxy itself does not directly import libbz2. Across the full
package payload, base libcurses.so.16.0 and libreadline.so.6.0 are also required.

The curl archive declares the same base SSL/crypto ABI and ngtcp2's LibreSSL
adapter. Static feature strings include HTTP2, HTTP3 and http3-only. These are
stronger than assuming a client capability from its name, but are still not
execution. Actual library loading, `haproxy -vv`, `curl -V` and protocol behavior
remain native gates. No Go management dependencies are selected by this packet.

## Use exact 3.2.25 documentation

Use the bundled package configuration/management manuals and INSTALL from the
official **3.2.25 source tarball**, whose SHA256 matches the published upstream
checksum. The package configuration manual is byte-identical to that tarball's
manual. The upstream haproxy/haproxy repository did not expose a v3.2.25 tag;
do not invent a Git pin for this maintenance release. Hashes bind the archive
and files instead. No v3.4 manual is used to qualify v3.2.25.

The exact INSTALL still describes frontend QUIC as experimental and explicitly
shows OpenBSD/LibreSSL/QUIC. The exact ACME section is experimental and supports
HTTP-01 **and DNS-01**; DNS-01 needs external DNS-provider integration. It also
requires an on-disk starting key pair/certificate, external dumping for durable
cert/key state, and has no EAB support. The earlier HTTP-01-only observation was
v3.2.0-specific. Prefer the base acme-client lifecycle evaluation; this research
does not approve a dataplaneAPI, DNS provider integration or account creation.
Runtime API remains selected operations rather than full persistent config.

Upstream 3.2.26 was released October 14; the selected official stable package is
3.2.25 at this observation. Review its outstanding upstream fixes/advisories
before fixture admission and before beta; do not silently install a master recipe
or custom newer binary. This is a feasibility recommendation, not a safety claim.

## First baseline experiment — superseding scope

Use the [exact approval packet](baseline-fixture-approval.md). It permits no
execution by itself. The first slice focuses on explicit h1.1/h2 frontend routes
and bounded streams, correct/wrong TLS identity/trust and configured mTLS policy,
health transitions, persistent synthetic certificate import/rotation/restart,
reload/drain/recovery and owned-resource cleanup. No UDP bind, h3 advertisement
or QUIC experiment is included. Curl's packaged QUIC libraries remain part of
its official unmodified closure, without enabling optional product HTTP/3.

This can contribute G01 and partial G02–G06/G09 evidence only. Independent backend
h2/gRPC interoperability, WebSocket and the eventual management/helper/journal,
WAF/PF/DNS/console and soak gates need their proper milestone designs. The first
slice does not pretend the product control plane exists or close all baseline
gates. Optional O01 stays separate, disabled and outside beta acceptance.

No fixture has been created or approved. All product gates remain not-run; beta
is not pledged. No package payload has been installed or executed.

## Primary reference URLs

- [Official release](https://www.openbsd.org/79.html), [errata](https://www.openbsd.org/errata79.html)
- [Stable package directory](https://cdn.openbsd.org/pub/OpenBSD/7.9/packages-stable/amd64/), [release packages](https://cdn.openbsd.org/pub/OpenBSD/7.9/packages/amd64/)
- [Stable architecture availability](https://cdn.openbsd.org/pub/OpenBSD/7.9/packages-stable/)
- [Exact stable recipe](https://cvsweb.openbsd.org/checkout/ports/net/haproxy/Makefile?rev=1.134.2.6), [recipe history](https://cvsweb.openbsd.org/log/ports/net/haproxy/Makefile)
- [Exact upstream release source](https://www.haproxy.org/download/3.2/src/haproxy-3.2.25.tar.gz), [source checksum](https://www.haproxy.org/download/3.2/src/haproxy-3.2.25.tar.gz.sha256)
- [Upstream maintenance changelog](https://www.haproxy.org/download/3.2/src/CHANGELOG), [OpenBSD package rules](https://www.openbsd.org/faq/faq15.html)
