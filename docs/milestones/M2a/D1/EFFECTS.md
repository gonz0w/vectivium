# D1 proposed exact effects — execution not approved

| Item | Fixed bound |
| --- | --- |
| Guest | One OpenBSD 7.9 arm64 RAMDISK installation/discovery guest, ARM64/HVF |
| Existing hypervisor | Pinned QEMU 11.1.1; no installation or configuration change |
| CPU/RAM | 1 vCPU, 1024 MiB RAM; 4 GiB QEMU RSS abort watchdog, not hard isolation |
| Disk | One 8,589,934,592-byte sparse raw file, preserving the previously observed installer geometry |
| Total time | 1800 seconds including verification, download, preparation, guest and cleanup; stop work at 900 seconds and reserve the final 900 for cleanup |
| Staging | 805,306,368 bytes (768 MiB), including packet/input/work; raw disk separate; sampled watchdog |
| Retained runtime evidence | At most 8,388,608 bytes (8 MiB), serial at most 1,048,576 bytes; bounded control metadata separate |
| Download | One exact install79.iso HTTPS GET: 613,474,304 bytes, no redirect/retry; no package or patch downloads |
| Host admission | At least 4 CPUs, load below CPU count minus 2, 8 GiB available memory and 12 GiB free disk; fresh observation before work and launch |
| Job | /Users/cam/Documents/Codex/2026-10-18/task-2/probe-arm64-d1-v1; must not exist |

The [input pins](input-pins.json) bind the official ISO and ten existing host
binary/firmware inputs. ISO SHA-256 is
`49786ab82868b6e508a0117c0c1567694a2f6b46caf8972c726868617b8c22fb`.
ISO and the two 64 MiB firmware copies total 747,692,032 bytes, leaving
57,614,336 bytes under staging cap for packet, payload ISO and work. This is an
upper admission budget, not a prediction. No ISO or firmware is copied now.

The guest has no NIC, forwarded port, shared directory, monitor, product socket,
UDP/HTTP3 or guest network. Host network is only the approved official HTTPS
object fetch using existing host trust; no proxy inheritance, trust/key change,
service/firewall/DNS/WAF change or external contact. All package, Go, compiler,
patch, TLS, installed-boot and product-case paths are physically absent from this
entry. Existing full-fixture source remains held and unchanged.

The known installer hostname/prompt remains vectivium-n1.fixture.invalid to match
literal historical observations. Root uses synthetic disposable password
`VectiviumN1Only`, created only inside this owned guest disk. The serial logger
redacts that string, including across chunks. Normal installation creates its
password hash, entropy/seed state, bootblocks and unique kernel state. These
are disposable guest effects. No application TLS keys, CA account or installed
first-boot SSH/iked/isakmpd host-key generation is requested. No host credentials
or real user password is involved.

The installer writes its normal configuration and sets. D1 then creates only
RAMDISK cd1 device nodes, /probe and the readonly payload mount. The script reads
fixed public paths under /mnt and exports no master.passwd, random.seed,
host.random or private key. There is no persistent bootstrap config staging,
permission repair, installed program execution by the script, or sync/reboot.

On success, failure, interruption or timeout: cancel durably, stop/reap only
recorded owned process identities/groups, check open handles, and delete the
owned inputs, work and run directories. This deletes the ISO copy, payload,
firmware copies/variables, raw disk and its guest password/seeds. No shared cache
exists to clean. Preserve the source packet, small redacted public diagnostics,
process/control metadata, source/input hashes, timings and cleanup receipts.
Deletion is unlink/removal, not secure erasure. If identity/absence/handle checks
are unavailable or disagree, quarantine and report; never touch unrelated VMs.
An independent final observer must verify absence/handles/paths and recorded
unrelated identities. No retry, repair, second guest or extension is approved.
