# Exact first baseline fixture approval request — not yet authorized

This request implements [ADR-0003](../adr/0003-required-h1-h2-optional-h3.md).
Approve only the effects enumerated below after naming the host/backend and
confirming its isolation/limits. No fixture has been started. No live infrastructure,
existing VM, product endpoint or other task's fixture is reused or modified.

## New guest and provenance

Create one fresh disposable **OpenBSD 7.9 amd64** VM/disk on a specifically named
existing x86-64 KVM/vmm-class backend. The exact host/backend remains the one
required owner input; no new hypervisor/software or host access credential is
approved. The suite owner must accept containment, capacity and teardown before
execution. An available hypervisor alone is not a qualification receipt.

Install from official `https://cdn.openbsd.org/pub/OpenBSD/7.9/amd64/install79.iso`
(798,625,792 bytes). The read-only verified signed base SHA256 manifest gives:
`7a4a92e953618035097c796a90b54424a0f3ae775552e1e7d102cf8a5130449f`.
The ISO itself has not been downloaded/hashed yet. Verify its bytes against that
manifest and independently trusted release key before guest installation. Apply
the applicable official 7.9 amd64 binary syspatches through the observed 034 set,
including 024_libressl, after their signatures are verified. Freeze the exact
applicable set and hashes before launch; a changed package/patch set requires
review, not an automatic update. Capture loaded TLS versions/ABIs after patching;
HAProxy's embedded LibreSSL 4.3.0 build string does not prove the running version.

## Hard resource and time bounds

- One VM, 2 vCPU, 2 GiB guest RAM; supervisor-enforced host budget at most 2 CPU
  equivalents and 4 GiB total RAM for the job. If the nominated host cannot enforce
  the reviewed boundary/limits, stop rather than assume guest settings suffice.
- New guest disk at most 8 GiB; download/staging cap 1 GiB; nonsecret evidence cap
  2 GiB; at most 11 GiB total task storage. Seven package archives total 11,422,233
  bytes; media, all 34 listed syspatches and the seven packages total about 824 MiB before
  metadata, so stop if unexpected downloads would exceed the cap.
- 90 minutes end-to-end: up to 45 preparation/install, 30 test, 15 teardown. Stop
  new work at the test deadline. At most 16 concurrent requests, 5 seconds ordinary
  request timeout, 30 seconds per negative/stream/recovery case. No performance
  benchmark or soak in this slice; no automatic retry or budget increase.

## Network, installation and temporary secrets

- Coordinator downloads only HTTPS from `cdn.openbsd.org` under `/pub/OpenBSD/7.9/`
  and `/pub/OpenBSD/syspatch/7.9/amd64/`. All files cross into the guest through
  verified read-only offline media; no host directory sharing. The guest has no
  external/LAN NIC access. If offline staging/update is unsupported, stop for a
  revised request; do not add guest egress, a host file server or forwarding.
- No host port forwarding or listeners. Guest loopback TCP only: HAProxy 8443,
  base httpd origin/health 8080 and TLS origin 8444, and base LibreSSL `openssl
  s_server` 8445 only for a strict upstream mTLS fixture. No UDP, QUIC, h3 Alt-Svc,
  firewall/routing/DNS/WAF changes or production traffic. Bind localhost explicitly.
- Guest installs only official pinned `haproxy-3.2.25`, `pcre2-10.48`,
  `bzip2-1.0.8p0`, `curl-8.22.0`, `ngtcp2-1.22.1`, `nghttp2-1.68.1`,
  `nghttp3-1.15.0`. Verify them with native signify/pkg_add against trusted guest
  release keys. No compiler, Go toolchain or extra port. Curl includes QUIC libraries
  as packaged dependencies, but tests use only `--http1.1` and `--http2`.
- Permit only guest-local disposable synthetic CA/server/client keys, certificates
  and an ephemeral console password if installation requires it, plus automatically
  generated guest OS keys. No SSH service/access credential, agent forwarding,
  host trust-store change, home mount, provider/ACME account, DNS API token or public
  CA request. Secrets stay in the owned guest and are destroyed at teardown.
- Use unique owned fixture paths, protected modes, documented foreground PIDs and
  deadlines; keep rc services disabled. Privileged actions are guest-only install,
  owned test-key/file management, process start/stop and optional bounded loopback
  capture. No host service enablement or guest reboot outside the recorded setup/
  recovery sequence. Use the existing approved console mechanism, not new access.

## Test scope and honest result boundary

Read back kernel/userland/patch/package signatures and closure, dynamic linkage,
`haproxy -vv`, `curl -V` and config validation. Then test explicit HTTP/1.1/h2
frontend route/default-deny behavior and bounded h2 streams against a witnessed
origin; pool health up/down; positive and wrong-identity/untrusted/expired TLS
cases; frontend and applicable upstream mTLS success/missing/wrong-client failures.
Exercise protected synthetic certificate import/rotate with on-disk persistence,
restart/restore, invalid config/cert rejection, active-stream reload/drain and a
known-good rollback after an intentionally failed fixture apply. Track old/new
worker ownership and cleanup. No product management/helper/journal exists yet;
engine-fixture recovery cannot qualify that future implementation.

This slice may contribute G01 and partial G02–G06/G09 only. It does not close
independent upstream-h2/gRPC interoperability, WebSocket, ACME issuance/full
certificate journal, helper, UI, WAF integration or soak gates; those need later
reviewed fixtures/designs. HTTP/3/O01 stays disabled, optional and never a beta
blocker. Beta is not pledged.

## Owned teardown and architecture claims

On success, failure, timeout or interruption, stop only recorded fixture PIDs;
confirm sockets/workers/captures are gone, preserve bounded redacted evidence with
source/environment/input/command/exit/timestamp hashes, and verify evidence
custody. Then delete the newly created guest disk, temporary media/caches/test
secrets and hypervisor registration. Verify no owned VM/process/socket/volume or
mount remains and unrelated fixtures are untouched; retain a cleanup receipt.
Do not release capacity on PID disappearance/timeout alone. Failed cleanup blocks
further work and is reported, not hidden by retrying or deleting unrelated state.

Prefer actual amd64 hardware virtualization for this target. The Mac is arm64;
AMD64 TCG there would provide **functional compatibility evidence only**, no
performance qualification or native-hardware coverage. TCG is not a qualified
security boundary by itself. It is not approved by this default request: a
separately reviewed confinement/functional-only alternative would be necessary.
