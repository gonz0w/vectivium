# Exact first local-Mac functional fixture request — not yet authorized

The owner chose local Mac CI now, homelab servers later. **No external amd64 host
is a prerequisite.** HTTP/1.1 and HTTP/2 features do not intrinsically require
amd64. This supersedes the earlier x86-homelab-first proposal while preserving
all required product gates. No VM/start/install/security change has occurred.

## Preferred first probe: existing Mac ARM64/HVF

Use the current Apple Silicon Mac and its already installed QEMU 11.1.1
`qemu-system-aarch64`, explicit `-accel hvf`, `virt-11.1`, existing EDK2 AArch64
firmware and a fresh disposable OpenBSD 7.9 arm64 guest/disk. The installed binary
advertises HVF and the host reports `kern.hv_support=1`; actual guest boot/HVF
operation is not yet tested. Refuse fallback to TCG. Copy mutable UEFI variable
state privately; never write to shared Homebrew firmware or another VM's state.
No existing guest disk is reused. Host capability is not worker qualification.

Read-only inspection found 18 CPUs, 128 GiB RAM, about 598 GiB free disk, and five
existing QEMU processes (one busy TCG process). These are point-in-time facts,
not permission to add load. Coordinate/reserve one foreground fixture slot with
the suite owner and preserve every running task/VM. Do not take over its scheduler.

Official 7.9 aarch64 release closure:
- Runtime: **haproxy-3.2.15 → pcre2-10.44 → bzip2-1.0.8p0**.
- Test client: **curl-8.19.0 → ngtcp2-1.22.1, nghttp2-1.68.1, nghttp3-1.15.0**.

All seven archives match the official SHA256 listing. Existing OpenSSL verified
their Ed25519 signatures against the official reference package key; compressed
block and packing-list file hashes also match. ELF records show base SSL/crypto
ABI `ssl.60.2`/`crypto.57.2` rather than a ports OpenSSL dependency. See
[exact ARM64 metadata and hashes](mac-arm64-static-evidence.json).

**Version limit:** the ARM64 stable binary-update directory is absent; this release
binary is 3.2.15, not the proposed updated amd64 3.2.25 package. The first HVF run
is only a bounded trusted-official-artifact functional probe, not current-version
security clearance, a beta candidate or 3.2.25 qualification. Review known fixes
before admission; no public/LAN exposure or hostile/untrusted candidate code.
A later matching official 7.9-stable ARM64 ports build needs its own source/build
dependency/time plan. Do not silently replace release packages with -current.
Use the 3.2.15 package's own configuration/management manuals for this probe;
the 3.2.25 manual observations belong only to the updated amd64 reference.

## Explicit alternative if exact updated 3.2.25 must be tested first

Use the **same Mac's already installed x86 QEMU with explicit TCG**, `pc-q35-11.1`,
existing x86 firmware and a new 7.9 amd64 guest. Its seven verified packages are
HAProxy 3.2.25, PCRE2 10.48, bzip2 1.0.8p0, curl 8.22.0 and the same three protocol
library versions. No remote x86 server is needed. This alternative needs an
explicit choice/approval instead of automatic fallback; it retains the bounds
below and may be slower. Abort at the deadline rather than expand time/resources.

TCG results are **functional emulation only**: no performance qualification,
physical-amd64 coverage or untrusted-code isolation claim. QEMU's security policy
excludes TCG from guest-isolation guarantees. Both alternatives use only fixed
trusted official artifacts plus reviewed synthetic probes, no arbitrary candidate
program/build script, mounts, agents or provider credentials. Neither qualifies
the suite's untrusted CI worker boundary. Later actual amd64 hardware performance/
native qualification belongs to the homelab phase, not this first test.

## Media provenance and complete byte budget

| Variant | Official ISO | ISO bytes | All 34 matching syspatch archives | Seven package archives | Download subtotal |
| --- | --- | --- | --- | --- | --- |
| ARM64/HVF default | 7.9/arm64/install79.iso | 613,474,304 | 53,805,880 | 10,761,544 | **678,041,728 bytes (646.63 MiB)** |
| AMD64/TCG alternative | 7.9/amd64/install79.iso | 798,625,792 | 53,395,942 | 11,422,233 | **863,443,967 bytes (823.44 MiB)** |

Base prefix: `https://cdn.openbsd.org/pub/OpenBSD/`. The signed base checksum
manifests were checked against official reference base keys; ISO hashes are:
- ARM64: `49786ab82868b6e508a0117c0c1567694a2f6b46caf8972c726868617b8c22fb`.
- AMD64: `7a4a92e953618035097c796a90b54424a0f3ae775552e1e7d102cf8a5130449f`.

Neither ISO nor the syspatch payloads have been downloaded/verified. Before use,
verify each full artifact/signature against independently trusted release keys,
freeze exact applicable patches (including 024_libressl), and record loaded TLS
versions after patching. Embedded build-version strings are not runtime readback.

The **1 GiB cap covers all task input staging**, not only downloads. Conservatively
allowing another 128 MiB for ARM firmware code/vars copies and 70 MiB for a second
read-only package/patch staging-media copy yields 885,659,776 bytes (~844.63 MiB).
AMD64 with a 4 MiB firmware allowance and the same 70 MiB media allowance yields
941,038,591 bytes (~897.44 MiB). Both leave room within 1,073,741,824 bytes for a
separately bounded 5 MiB metadata allowance. Actual construction/temp files also
count; stop rather than hide an overrun. No ports/source build archive is included.

## Exact effects requested for the selected Mac variant

- One new VM, **1 vCPU, 1 GiB guest RAM, 8 GiB disk**, one job; inputs at most
  1 GiB and redacted logs/evidence at most 64 MiB. Total new storage at most
  9 GiB + 64 MiB. Ninety minutes: 45 preparation/install, 30 tests, 15 cleanup.
  At most 16 requests concurrently, ordinary requests 5 seconds and negative/
  stream/recovery cases 30 seconds each. No benchmark, soak or automatic retry.
- Fixed trusted supervisor/argv, minimal environment, private HOME, no inherited
  agent/token/credential descriptors, no shared directory/clipboard/guest agent,
  no VNC/SPICE/monitor listener. Guest has no external/LAN NIC or host forwarding.
  Use an existing approved stdio/serial console, not new remote access.
- The watchdog monitors owned QEMU/children and terminates on deadline or 4 GiB
  aggregate host RSS. This is an **abort threshold, not a proven hard host-memory
  isolation limit**; guest `-m` alone is not such a limit. No new host security
  profile/tool/account is installed. If hard hostile-worker containment is wanted,
  stop and use the separate suite qualification process rather than relabeling
  this trusted functional lab. Preserve interactive headroom via admission first.
- Coordinator HTTPS only to `cdn.openbsd.org/pub/OpenBSD/7.9/` and
  `/pub/OpenBSD/syspatch/7.9/<selected-architecture>/`; verify/stage full artifacts
  on read-only media, then test offline. If offline staging/patch application
  cannot meet the bounds, stop; do not add egress, host servers or port forwards.
- Install only the selected variant's seven enumerated official packages and
  applicable signed base patches inside the guest. No compiler/Go/extra port.
  Curl's packaged QUIC libraries do not enable product HTTP/3.
- Guest-only synthetic CA/server/client keys/certificates, temporary installer
  console password if needed and automatic guest OS keys are permitted only by
  approval of this request. No SSH service, provider/ACME account, DNS token,
  host trust-store change or production secret. Destroy the new guest secrets.
- Guest loopback **TCP only**: HAProxy 8443, base httpd origin/health 8080 and TLS
  origin 8444; base LibreSSL `s_server` 8445 only for a strict upstream-mTLS
  fixture. Foreground owned processes, rc services disabled. No UDP/QUIC/Alt-Svc,
  PF/routing/DNS/WAF changes, production traffic or live-infrastructure effects.

## Functional scope and owned cleanup

Read back OS/patch/package identity, native signature checks, loaded dependencies,
`haproxy -vv`, `curl -V` and config validation. Test explicit h1.1/h2 frontend
routes/streams, default deny, pool health transitions, positive/wrong TLS identity
and trust, configured frontend/upstream mTLS, protected synthetic certificate
import/rotation/persistence/restart, invalid config/cert rejection and active-stream
reload/drain/known-good rollback. Collect partial G01–G06/G09 evidence only for the
exact version/architecture actually run. No product management/helper/journal
exists; independent upstream-h2/gRPC, WebSocket, actual ACME, integration/UI and
soak qualification remain later work. O01 stays optional, disabled and nonblocking.

On success/failure/timeout/interruption, stop only recorded owned PIDs, verify
workers/sockets/captures stopped, preserve bounded redacted evidence with exact
input/source/environment/result identities, then delete the new VM registration,
disk, mutable firmware vars, temporary media/caches and secrets. Verify no owned
process, socket, mount or volume remains; unrelated VMs/tasks must be unchanged.
Retain a cleanup receipt; failed cleanup blocks another run/capacity release.

**Approval still needed:** select ARM64/HVF default (accepting its 3.2.15 functional-
only version limit), or explicitly choose updated amd64/TCG functional-only; approve
the exact Mac-local effects/bounds above and obtain capacity admission. No homelab
host name is needed. No VM or runtime experiment has run; beta is not pledged.
