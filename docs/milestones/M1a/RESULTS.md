# M1a result — bounded Mac ARM64 functional fixture

2026-10-18. **The single approved fixture is finished and removed.** HAProxy
remains the provisional engine. This supplies partial engine observations, not
a Vectivium implementation, beta, full M1 exit, current-version security review,
performance result or qualified untrusted worker. Beta remains not pledged.
HTTP/3 stayed disabled and untested; it does not block beta.

## Exact execution and custody

Entry design/source commit: `cca5c88d27b739cc2563d120356cf09135e0c7c7`, based on
`f51dc3ec52d1405a62251dc88df6c8402eecc8dc`. The [reviewed plan](reviewed-plan.json)
and [entry expectations](TDD.md) preceded execution. Preparation started
20:38:05 UTC, the absolute deadline stayed 22:08:05 UTC, successful guest launch
was 20:47:45 UTC, guest exit 21:04:12 UTC, and cleanup observation 21:04:37 UTC.
No deadline extension, second guest or accelerator fallback occurred.

Installed QEMU 11.1.1 used explicit ARM64 HVF, 1 CPU, 1 GiB guest RAM and one
8 GiB sparse disk. Input staging was 876,982,005 bytes, below 1 GiB. No guest NIC,
host forwarding, shared filesystem, graphical display or QEMU monitor was enabled.
Only serial custody was used. Existing host software/keys/trust settings and
other suite repositories were untouched. Supervisor 70600, QEMU 70620 and guardian
70622 are historical ownership IDs, not instructions to signal those PIDs later.
The tool session was 18679 and has exited successfully.

The fresh host cleanup observer found owned PID/group/handle absence and retained
the five unrelated QEMU PID/command observations. Their initial birth times were
not captured, so this is not a stronger birth-identity attestation. The guardian
recorded maximum RSS 1,902,352 KiB; its 4 GiB abort threshold is a watchdog, not
hard memory confinement. Admission was a manual trusted foreground capacity
decision; no shared scheduler lease or hostile-worker qualification is claimed.
See [cleanup receipt](evidence/cleanup.json), [launch](evidence/launch.json) and
[guardian](evidence/guardian.json). Evidence review is by the implementation
author; a separate observer process is not independent human review.

## Inputs and native readback

The official OpenBSD 7.9 ARM64 installer, all 34 available patch archives and
seven exact packages were authenticated/hashed before launch; full details are
in [input validation](evidence/input-validation.json). Native guest signify and
pkg_add checks succeeded. Native syspatch installed the 31 patches applicable to
the selected non-X sets, including 024_libressl; 001/020/032 X patches were skipped.
After reboot, the kernel read OpenBSD 7.9 GENERIC#16 arm64. Installed closure:

| Role | Exact package |
| --- | --- |
| Runtime | haproxy-3.2.15, pcre2-10.44, bzip2-1.0.8p0 |
| Fixture client only | curl-8.19.0, nghttp2-1.68.1, nghttp3-1.15.0, ngtcp2-1.22.1 |

HAProxy reported TARGET=openbsd, kqueue, LibreSSL 4.3.0, PCRE2 10.44, h2 frontend
and backend mux support. Loaded libraries matched the release closure (base
SSL 60.2, crypto 57.2, pthread 28.1, libc 103.0 and z 7.2). Advertised h2 backend
or QUIC support is not an exercised result. This old release package is useful
for bounded functionality only; it does not resolve current security/package
selection for a future shipping target.

## Observed behavior and oracle limits

The original case tail emitted 17 pass markers and exit 0 after classified setup
repairs. Three targeted observations followed in the same guest. The
[machine-readable result](results.json) distinguishes observed success from the
HTTP/1.1 oracle gap; the [bounded redacted console](evidence/console-redacted.log)
retains command/output history and all failed attempts.

| Observation | Result and practical limit |
| --- | --- |
| Frontend HTTP/2 | Explicit curl version 2, negotiated h2 header and independent base HTTPD origin body; confirmed by a fresh process after reboot |
| Frontend HTTP/1.1 | **Inconclusive oracle.** Original marker was unconditional after an AND-list assertion; neither HTTP version nor body was separately retained. A future authorized fixture must make failure fatal and retain both values. No new run was made. |
| Route and origin health | Unknown host 404; stopped origin 503; restarted origin served witnessed body |
| TLS trust/identity | Client requests with wrong CA/SAN were rejected; verified upstream TLS succeeded and wrong upstream CA/SAN yielded 503. Negative client commands accepted any nonzero curl status, so exact TLS error codes were not independently retained. |
| Frontend mTLS | Missing/wrong client certificates rejected, valid client certificate served the body; same negative-error classification limitation applies |
| Certificate reload/rollback | Observed peer serial changed to the staged certificate and back to known-good; invalid candidate was rejected while the admitted service remained usable |
| Explicit h2 stream reload | Final strict conditional oracle recorded HTTP version 2, h2 header, curl exit 0 and 65,536 completed bytes across soft reload |
| On-disk persistence | Same guest reboot preserved the expected known-good certificate file serial; fresh processes loaded existing files and served trusted h2. The peer serial was not separately re-read after that reboot. |
| Guest cleanup | No HAProxy/HTTPD process or TCP LISTEN row remained before shutdown |

These observations exercise command-driven HAProxy and HTTPD, not the future Go
manager/helper, generation journal or cross-daemon transaction. There is no claim
of atomicity across daemons. HTTPD was an independent origin, using HTTP/1.x
backend connections, including verified TLS; backend h2/gRPC was not exercised.
There was no UDP/QUIC traffic test. Final UDP readback showed four unbound `*.*`
sockets with no concrete port; do not describe this as zero UDP sockets.

## Preserved failures and reversible corrections

1. QEMU rejected the ARM `-boot once=d,order=c` option before guest boot. The
   original process exited 1, disk allocation remained zero and firmware vars
   were unchanged. A guarded one-time correction removed that option, preserving
   the same disk/fixture/deadline. Original and corrected supervisor sources and
   both launch/console receipts are retained.
2. UEFI chose the installer CD after resets. The existing OpenBSD bootloader
   manually booted `sd1a:/bsd`; a wrong `sd2a` lookup was diagnostic only.
   This is not unattended boot/install qualification.
3. The installer CD lacked an inner set signature manifest. Continuing was based
   on the already authenticated immutable outer ISO covering its included bytes;
   the [integrity note](evidence/installer-integrity-note.json) records that choice.
4. Public HTTPD fixture files inherited umask 077, producing 403 and initial test
   exit 1. Only those public files/directories received 0644/0755. Private keys
   stayed 0600. The frozen case tail resumed with existing keys/packages/PIDs.
   A first resume prefix expected a PID file not written by foreground HAProxy
   and exited 1; the next prefix used the already recorded owned PID. Both failures
   remain in the console. The successful tail exited 0. No keys were regenerated,
   packages reinstalled, guest recreated or deadline extended by these repairs.

The executed guest source is retained unchanged, including the HTTP/1.1 oracle
weakness. A future authorized fixture needs a reviewed correction; this report
does not silently repair historical evidence or convert markers into acceptance.

## Cleanup and remaining entry work

Normal guest poweroff returned QEMU exit 0. Fresh host observation found no owned
process group or open fixture handles before removal. Only this job's `inputs/`
and `run/` were unlinked, including disk, firmware vars, staging and synthetic
guest keys; both paths were checked absent afterward. No secure erasure is
claimed. No persistent VM registration or host mount had been created. The
retained evidence/source is small and contains no private-key block or synthetic
password text. No host service/firewall changes, deployments or public release
occurred. The original deadline was met with substantial time remaining.

No material HAProxy baseline blocker was found in the exercised slice. Before M1
can pass, resolve the strict HTTP/1.1 oracle, choose a current coherent target and
package/security disposition, and design/authorize backend h2/gRPC, WebSocket,
expired-certificate/upstream-mTLS and remaining resource/recovery cases. Real
base-ACME persistence/recovery and management/helper crash journaling are still
unimplemented. Homelab AMD64, performance, WAF/PF/DNS/UI/installation and full
security acceptance remain later work. G01–G12 stay not-run; optional O01 stays
not-run, disabled and nonblocking. This run's approval is exhausted.
