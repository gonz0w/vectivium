# B1 finite proposed effects

Execution is not approved. See [proposal.json](proposal.json) for exact numeric
limits and [inputs.json](inputs.json) for all 43 official object identities.

| Resource/effect | Proposed bound |
| --- | --- |
| Guest | One OpenBSD 7.9 arm64 guest, installed QEMU 11.1.1 virt-11.1/HVF, 1 vCPU/1024 MiB RAM; no guest NIC |
| Launch/boots | One cold QEMU launch; initial RAMDISK installation, first release installed boot and one post-patch reboot, all on the same disposable disk. No second launch/reset/reinstall |
| Disk | One new 8,589,934,592-byte sparse raw disk under the exact fresh job, no backing chain/passthrough |
| Runtime | 3600 seconds starting before verification/acquisition/build/preparation; stop work at 2700 seconds; final 900 reserved for cleanup. No extension |
| Staging | 1,073,741,824 bytes aggregate packet/input/work, including generated payload media, Go build/cache and copied firmware; raw disk separate. Sum sizes before launch; watchdog during preparation |
| Retention | 64 MiB bounded redacted evidence, including at most 8 MiB serial; bounded ownership/control metadata recorded separately |
| Host runtime | Existing pinned tools only; QEMU RSS abort at 4 GiB, sampled, not hard isolation. Non-QEMU build/helper children: fd64, CPU90s, individual-file128MiB; coordinator/guardian and QEMU governed by whole runtime/custody clocks |
| Guest work | Sampled 128 MiB /root/vectivium-probe tree and <=16 httpd/haproxy/curl/openssl/vectivium command entries; shells/observers and public httpd/key files outside that tree are excluded. These are refusal watchdogs, not hard total-guest quotas. Two daemon instances; one client at a time; curl maximum5s; readiness20 polls with0.1s delay under the600s serial-command deadline. No general hostile-code isolation claim |
| Network | Guest TCP loopback only: HAProxy 127.0.0.1:8443, base httpd 127.0.0.1:8444. No UDP, HTTP/3, host forward/share/monitor socket, external CA or guest network |
| Inputs | ISO, signed patch manifest and 34 patch archives plus seven official release packages: 43 exact objects/678,045,345 bytes. Only exact missing objects may be acquired after approval, one GET each, no redirect/retry/mirror/fallback |
| Host capacity | At least4 CPUs, load strictly below CPU count minus 2, 8 GiB available memory, 12 GiB free disk; observe before preparation and again before guest launch. Preserve recorded unrelated VM identities |

The exact fresh job is
`/Users/cam/Documents/Codex/2026-10-19/task-2/probe-arm64-b1-v1`; it must not exist.
Preparation creates only this private owned tree. Writable state is inputs/work/run
plus bounded evidence/control/state under that job. Shared tool/cache files are
read-only sources, not cleanup targets. The exact input list names historical
identities, not current availability or permission to update hashes. If an object
is unavailable, changed or no longer the intended functional target, stop before
native work and review a new packet. Do not broaden this into security acceptance.

Installation selects only bsd, bsd.rd, base79.tgz and man79.tgz from the verified
outer ISO. No compiler/game/X/site sets. Normal installer effects include guest
account/password hashes, entropy/seeds, bootblocks and unique kernel state. Only a
synthetic disposable console root credential is allowed; keep it out of host
argv/environment and ordinary output and redact serial across chunk boundaries.
Disable guest sshd/ntpd/smtpd/unwind/sndiod before the first installed boot. Normal
base first boot may generate SSH/iked/isakmpd private host keys even with services
disabled. They remain on the disposable disk and are never exported. No real
operator or host credential is used or created.

Persistent guest bootstrap writes are restricted to reviewed service flags and
local file:// patch mirror configuration, each staged/read back/hash-bound before
reboot. Normal signed syspatch application is confined to this guest: expected31
applicable non-X patches from the pinned 34, with 001/020/032 X patches excluded
because X is absent. Native `_syspatch` read access and exact signed manifest must
pass before patch effects. Seven packages are the fixed HAProxy 3.2.15/curl 8.19.0
closure; nghttp3/ngtcp2 are dependencies, not approval for UDP/HTTP/3. No rcctl
persistent package-service enable/start, guest compiler or package download.

Create synthetic guest-only RSA2048 CA, wrong-CA, server and client keys for the
finite TLS controls, with 0600 private files/0700 private directories and certificates
valid at most 2 days from creation. Public httpd fixture files are 0755/0644. They
live only on the disposable guest disk. Create no real CA/ACME account, host key,
trust setting, perimeter/DNS/WAF configuration or persistent host service.

## Cleanup scope to be explicitly included in the later human approval

On success/failure/interruption/timeout, record durable cancellation and stop new
work. Attempt every owned finalizer; failure cannot suppress later finalizers.
Stop/reap only independently revalidated PID/birth/PGID/command identities. After
bounded TERM/ten-second wait, KILL is permitted only if that exact owned identity
still holds. Unknown/mismatched identity or unavailable process/handle observation
means quarantine and a precise report; never broad kill-by-name or automatic reuse.

Successful guest cleanup stops/reaps owned daemons, observes no 8443/8444 listeners,
records no external interface and halts. Failure cleanup can stop the exact owned
QEMU group without an extra boot. Before logical deletion, producer groups and disposable handles must be absent.
Exactly the trusted cleanup coordinator/jobwatch may remain active, executing
only serialized finalization from the retained packet with no disposable file
handles; work is durably cancelled. The jobwatch exits on the durable finished
record. Independent post-return observation must then prove coordinator/guardian
and all recorded groups absent. This is not a claim that the active cleaner was
already absent before deletion. Delete only:

- `/Users/cam/Documents/Codex/2026-10-19/task-2/probe-arm64-b1-v1/inputs`
- `/Users/cam/Documents/Codex/2026-10-19/task-2/probe-arm64-b1-v1/work`
- `/Users/cam/Documents/Codex/2026-10-19/task-2/probe-arm64-b1-v1/run`

This removes the owned disk and guest credential/key/seed state, copied ISO/package/
patch media, firmware copies/variables and build scratch. An independent final
observer must compare paths, recorded identities/groups, open handles and unrelated
VM continuity. Preserve packet/source, sanitized public results, control/state and
all historical evidence. Logical removal is not secure erasure or rollback.
No cleanup is executed or authorized by writing/merging this document.

## Approval timing

The proposal does not expire merely while the user is reading it. Recommend a
single-use final approval with a seven-day launch window after explicit assent.
Recheck policy freshness, exact source/tools/inputs and capacity at preparation
and launch; mismatch invalidates the approval regardless of elapsed days. If
applicable policy requires a shorter window, present that requirement before the
request rather than silently encoding an impractical expiry. The 3600-second
runtime begins at preparation, never at document creation or approval, and cannot
be reset. A consumed attempt cannot be restarted within the seven-day window.
