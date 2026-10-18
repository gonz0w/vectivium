# First feasibility proposal — static research, 2026-10-18

Recommendation: **OpenBSD 7.9 amd64, official 7.9-stable HAProxy 3.2.25**, with
matching 7.9 base errata and package updates. This is the current official release
at observation, released May 19, 2026. It is a proposed native experiment target,
not an installed/qualified product. [Static evidence](static-package-evidence.json)
contains exact archive hashes, dependency declarations, ELF DT_NEEDED and source
hashes. No downloaded code/binary has been installed or executed.

## Why amd64 first

The Mac reports arm64. Official 7.9 release packages include HAProxy 3.2.15 for
both amd64 and aarch64/arm64. The official 7.9 packages-stable directory currently
offers amd64 and i386 only; its amd64 HAProxy is 3.2.25. Aarch64 packages-stable
returned 404. Prefer the updated official amd64 binary for this first feasibility
target rather than treating the older arm64 release binary as equally updated.
This requires an approved isolated x86-64 homelab VM/backend; its exact host is
not known. Do not start an emulated AMD64 TCG VM on this Mac or treat that as a
qualified isolation boundary. ARM64 support/coverage is a separate future gate;
an official matching stable-ports arm64 build would need a separate build plan.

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
listing. Cryptographic package signatures were **not** verified on this Mac;
no signify tool or trust configuration was installed. The approved guest must
verify package signatures against the independently trusted release package key,
and base installation/errata against the corresponding release keys, before use.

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

## Minimal bounded first experiment — permissions needed, not granted

1. Nominate one exact x86-64 homelab host and already installed KVM/vmm-class
   backend whose confinement/teardown is accepted by the suite owner. Approve a
   fresh disposable OpenBSD 7.9 amd64 guest: 2 vCPU, 2 GiB guest RAM, 8 GiB disk,
   2 GiB artifact ceiling, one run at a time, 90 minutes total. Host CPU/memory/
   process limits and cleanup must be enforced externally; guest RAM is not the
   host memory limit. No existing VM, fixture or service is reused or stopped.
2. Approve staged official media/base errata and the seven exact packages above,
   signature/checksum verification and installation **inside that guest only**.
   No compiler/Go toolchain/other dependency or host installation. During a
   controlled acquisition phase allow only the approved official mirror/errata
   endpoints; then disable guest external/LAN access for tests. No home mounts,
   shared folders, SSH/signing agent, user credentials or provider tokens. Use an
   approved console/control mechanism without creating user access credentials.
3. Approve guest-only temporary synthetic CA/server/client keys and certificates,
   a unique protected fixture directory, HAProxy TCP+UDP loopback 8443, base httpd
   loopback 8080 and base tcpdump on lo0. Keep rc services disabled: use bounded
   foreground processes. No host listeners, PF changes, DNS changes, WAF bypass,
   public certificate issuer account or real domain. State is synthetic and
   disposable; no trust anchor enters any host or production store.
4. First read back exact kernel/userland/errata/package signatures/closure, dynamic
   linkage, `haproxy -vv`, `curl -V` and config validation. Then curl h2 and h3-only
   requests must reach a witnessed httpd h1 origin; capture actual UDP/h3 traffic.
   Remove the UDP listener while leaving TCP available: h3-only must fail and
   the explicitly h2 request may succeed. Keep 0-RTT disabled. Exercise wrong
   certificate name/trust and restore a known-good fixture generation. Limit to
   16 concurrent requests, 5 seconds per ordinary request, 30 seconds per negative
   case, and 30 minutes total traffic checks within the 90-minute run budget.
5. Preserve source/environment/input/command/exit/timestamp/output hashes and
   observed protocol/origin evidence. Stop only owned processes; confirm PIDs,
   sockets and capture ownership, archive bounded nonsecret outputs, remove the
   guest and its temporary secrets/disk after evidence custody is confirmed.
   Failure/timeout/interruption all require the same owned-resource teardown.

This first slice can contribute G01 and partial G03/G04 evidence. It does **not**
pass all gates: backend h2, gRPC/bidirectional streams, WebSocket, real ACME
issuance, persistent journal crashes, full reload/drain/rollback, helper security,
WAF/PF/DNS attachments, console, ARM64 and homelab soak require subsequent
milestone designs/fixtures. All product gates remain not-run now; beta is not
pledged. No native experiment or package installation has occurred.

## Primary reference URLs

- [Official release](https://www.openbsd.org/79.html), [errata](https://www.openbsd.org/errata79.html)
- [Stable package directory](https://cdn.openbsd.org/pub/OpenBSD/7.9/packages-stable/amd64/), [release packages](https://cdn.openbsd.org/pub/OpenBSD/7.9/packages/amd64/)
- [Stable architecture availability](https://cdn.openbsd.org/pub/OpenBSD/7.9/packages-stable/)
- [Exact stable recipe](https://cvsweb.openbsd.org/checkout/ports/net/haproxy/Makefile?rev=1.134.2.6), [recipe history](https://cvsweb.openbsd.org/log/ports/net/haproxy/Makefile)
- [Exact upstream release source](https://www.haproxy.org/download/3.2/src/haproxy-3.2.25.tar.gz), [source checksum](https://www.haproxy.org/download/3.2/src/haproxy-3.2.25.tar.gz.sha256)
- [Upstream maintenance changelog](https://www.haproxy.org/download/3.2/src/CHANGELOG), [OpenBSD package rules](https://www.openbsd.org/faq/faq15.html)
