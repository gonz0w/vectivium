# M1a entry design — approved local trusted ARM64/HVF functional probe

Date: 2026-10-18. Source base: f51dc3ec52d1405a62251dc88df6c8402eecc8dc.
The owner explicitly answered yes to one disposable OpenBSD ARM64 VM on the Mac:
1 CPU, 1 GiB guest RAM, 8 GiB disk, 90 minutes, input staging at most 1 GiB,
synthetic guest TLS keys, guest-loopback TLS/h2/reload/recovery checks and owned
cleanup. No external guest networking, host forwarding, UDP, deployment, public
release or current-version security claim. This approval supersedes the earlier
planning-only prohibition for this exact one fixture; no other run is authorized.

Use installed QEMU 11.1.1, explicit ARM64 HVF/virt-11.1 and SHA256-pinned existing
EDK2 firmware. No accelerator fallback. Exact official OpenBSD 7.9 ARM64 ISO and
all 34 syspatch archives have been checked against Ed25519-verified official
checksum manifests. Seven exact aarch64 package archives are checked against
prior signature/block/file receipts. Native signify/pkg_add checks repeat the
relevant release-key verification inside the authenticated base guest.

The fixed [host source](host-source/probe_supervise.py) launches one new raw disk
and private firmware variables, no NIC/display/monitor or shared filesystem, and
only stdio serial custody. close_fds plus a minimal environment/private HOME
withholds inherited agents/tokens; it is not proven hard host confinement.
The child session/PGID and ps birth/marker observation bind cleanup to this job.
No existing VM is reused/stopped. An outer guardian checks supervisor liveness,
wall/monotonic deadline and 4 GiB RSS abort threshold. That threshold is a watchdog,
not hard memory isolation. Console output is sanitized/bounded and synthetic
password text redacted. One-shot owner/lock files prevent duplicate launch.

The preparation clock began at 2026-10-18T20:38:05Z and cannot be extended. Stop
new test work at least 15 minutes before its absolute deadline. All input bytes,
including ISO/patches/packages/firmware/source and generated payload media, count
against 1 GiB; measured complete staging is 876982005 bytes. Disk has an 8 GiB
logical maximum and evidence 64 MiB (console additionally limited to 8 MiB).
Current host load/headroom and existing QEMU processes are recorded for manual
trusted foreground admission. No shared suite ledger was configured; this record
is explicitly not a global scheduler lease or candidate-worker qualification.

Install offline from the ISO with no NIC, SSH/X/compiler extras; disable unused
guest rc services. Mount the trusted payload read-only and use base syspatch's
supported file:// mirror path, verifying native signatures, then reboot the same
guest. Install only HAProxy 3.2.15, PCRE2 10.44, bzip2 1.0.8p0, curl 8.19.0,
ngtcp2 1.22.1, nghttp2 1.68.1 and nghttp3 1.15.0. Base HTTPD is the witnessed
plain/TLS origin. Synthetic CA/server/client keys exist only in the disposable
guest. HAProxy and HTTPD use fixed loopback TCP ports and foreground owned PIDs;
no UDP/QUIC/Alt-Svc experiment is permitted.

The [guest probe](host-source/probe_guest.sh) validates actual h1.1/h2 frontend
negotiation and origin payload, wrong identity/trust, default deny, health down/up,
upstream TLS hostname/trust rejection, persistent synthetic certificate rotation
with observed peer serial, active-stream reload, invalid candidate preservation,
known-good rollback and frontend mTLS. It does not implement or qualify Vectivium's
future management/helper/journal or full backend-h2/gRPC/WebSocket/ACME integrations.
All product gates stay unrun until their full acceptance evidence exists; this
experiment yields partial engine-fixture observations only. Beta remains not pledged.

On ordinary exit, failure, timeout or interruption, kill only the owned verified
session, reap it, and collect guardian status. A separate host observation verifies
PID/group absence, unchanged unrelated VM identities and no open fixture handles.
Retain bounded redacted results/source/hash/capacity/cleanup receipts, then remove
only the new disk, inputs/staging/firmware copies, guest keys and registration.
Failed/ambiguous teardown quarantines this run rather than freeing capacity or
relaunching. A second observer process is not independent human review.
