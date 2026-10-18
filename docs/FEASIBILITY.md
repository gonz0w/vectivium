# Exact-package feasibility plan

Status: not executed. This is the M1 entry plan, not native evidence or a package
selection. [Sources](SOURCES.md) distinguish recipe facts from package claims.

## First concrete blockers

1. **Functional fixture approval and eventual product tuple pending.** Keep the
   first functional test on the local Mac, with coherent release/architecture
   and official package inputs; homelab hardware qualification comes later.
   The [read-only follow-up](feasibility/2026-10-18-static-proposal.md) now recommends
   an updated 7.9 amd64 reference and records static checksums/closure. The
   [revised Mac-first packet](feasibility/baseline-fixture-approval.md) recommends
   an ARM64/HVF release-package functional probe with explicit local TCG option.
   No external amd64 host is required; no variant is approved or run yet.
2. **Recipe/version drift.** The provided 3.2.23 recipe is pinned historically at
   `6561d015d65b17972e5c00e581b8813f0c431374`. Read-only pickup found current recipe
   3.4.7 at `2d508744d1d6a2867856f4f5bb3263b38ce5e4f8`, with an added socat runtime
   dependency. Neither proves what the selected stable release packages. Do not
   assume 3.2 docs describe 3.4 behavior or mix -current ports/packages with release.
3. **Required baseline qualification absent.** Need actual HTTP/1.1/HTTP/2
   routing/streaming, TLS identity/trust/mTLS, health checks and bounded reload/
   recovery/cleanup evidence on the exact package. Experimental frontend QUIC is
   optional, disabled by default and never a beta blocker; defer it to O01.
4. **Persistent ACME/apply integration unresolved.** Need base-tool compatibility,
   challenge ownership, restore/rotation and journaled partial-failure proof. No
   certificate, issuer account, native fixture or live endpoint was created.

## Exact selection and qualification record

Record release/support status, `uname`/`sysctl` architecture and kernel/userland,
official mirror/channel, signed package provenance, exact package names/revisions,
archive SHA256, `pkg_info` build/dependency metadata, ports branch/commit/CVS state,
distfile checksums, all port patches/rc scripts, HAProxy `-vv` output, linked SSL/
crypto versions, runtime closure and test-client capability. Record toolchain and
Go modules separately. Establish the target/channel and static package manifest
before native execution; append executable/linkage readbacks only during the
approved experiment. No moving version placeholder is accepted as qualified.

The historical recipe lists PCRE2 as a library dependency, GNU make as build-time,
and base SSL/crypto/zlib/pthreads. The newer recipe additionally declares socat.
These are recipe observations only; capture the transitive closure for the chosen
binary, architecture and version, including architecture-specific dependencies.
Package metadata plus actual dynamic linkage must agree. No Homebrew/Linux binary,
random tarball TLS stack or third-party runtime repository meets the runtime rule.
Build/test-only tools also require an explicit installation approval; none added.

## Ordered, separately authorized experiment

1. Owner chooses exact release/architecture and approves the bounded offline or
   isolated native fixture request in [authority](AUTHORITY.md). Coordinate capacity
   with the suite owner; no extra VM/native experiment in this foundation task.
2. Read matching official package listings/metadata and signed release guidance.
   Prefer official binary packages; pin and audit the complete closure and port
   rc/patch files. If unavailable, record a blocker before considering a matching
   official ports build. No release/current mixing. Never install to inspect.
3. At M1 entry write the EDD/TDD: commands, inputs, protocol clients, resource/
   wall-clock bounds, expected failures, receipts and owned-resource teardown.
   Read manuals and changelogs matching the exact package, including security
   updates. Re-evaluate 3.2 limitations if the selected package is another series.
4. After explicit fixture approval, inspect `haproxy -vv`, linkage, config validation
   and required h1/h2 capability. Match available muxes, LibreSSL and rc integration
   to actual observed behavior. Record QUIC/PROMEX build facts without treating
   QUIC as required or enabling it. NO_TEST in a recipe is not test
   success. Run G01–G06 scenarios with independent clients, then G07–G10 as their
   implementations enter. Record native architecture coverage honestly.
5. Produce a source-bound feasibility report and owner decision: keep HAProxy,
   narrow a proposed feature with approval, or document a material blocker before
   evaluating the Caddy official port. Do not broaden experiments automatically.

## Pass definition

G01 requires a coherent target manifest and actual required capability evidence;
G03 requires explicit h1.1/h2 client/upstream, streaming, gRPC and WebSocket evidence.
Only optional O01 requires real QUIC/UDP proof; it is disabled by default and
excluded from beta. A successful compile/`-vv`/syntax check cannot pass traffic,
TLS, recovery, independence or beta gates. All runtime evidence remains pending.
