# Finite bootstrap assumption audit

This ledger covers the entire proposed host → bootloader → RAMDISK → installed
base → ports bootstrap. “Verified” below means the stated evidence tier. No
source/static/offline result establishes a new native result or authorizes one.
The historical N1 failure is preserved; no retry occurred.

| Phase / known assumption | Evidence / control | Status |
| --- | --- | --- |
| Exact host tools, firmware, seven cached official packages, 36 official missing objects | Future packet inputs/source manifest rehash; prior N1 preparation/signature/build evidence retained; fresh dispatch must recheck | Pins available; no new build/acquisition of run media |
| Mac ps absence versus unknown errors | Existing removed PID observation: return1/empty stdout+stderr; real adapter tests reject all other errors/empty-success | Verified host observation + offline negative tests |
| One absolute clock, exclusive job/guest, capacity and owned cleanup | Corrected source and offline ownership/recovery replay; future one-hour job includes preparation/cleanup, last15min reserved | Source/replay reviewed; new actual run pending |
| Bootloader command language distinct from shell | M1a BOOTAA64 1.24 observed ls sd1a:/ and boot sd1a:/bsd; listing path syntax; exact fresh /etc listing must include both installed files | Prior observation/source-supported; unknown mapping stops |
| Installer prompts, selected disk/sets and completion timing | Retained N1 console, exact23-frame replay including split widths; only bsd/bsd.rd/base79/man79 selected; completion checked before Exit menu | Verified recorded trace + offline replay |
| Inner CD signature absent | Entire install ISO must pass retained authenticated outer digest first; disclosed inner absence remains explicit | No inner-signature claim; prior observed choice retained |
| SMALL RAMDISK has needed commands and builtins | Authenticated bsd.rd ELF→FFS data inspection; actual270-entry image,79 executable-mode paths; actual stripped instbin pointer tables23+20 builtins | Verified actual image, no mount/boot/execution |
| printf/cmp/wc/sort/ps/awk/tr/uname/id in RAMDISK | Actual inventory excludes these; finite source/hash audit rejects unreviewed or installed-only commands | Explicitly prohibited in RAMDISK |
| cd1 device availability | Actual initial image has cd0 only; exact MAKEDEV cd1 closure audited, operator GID5 verified; external tools/options in actual image and exact-pin refs | Known omission corrected in source |
| cd1c identity and payload mount | MAKEDEV yields block6/66; controller checks type+numeric major/minor before read-only cd9660 mount; exact source/context mount receipt | Source/option proof + missing/type/number/mount negatives; new native observation pending |
| RAMDISK shell and installed-root phase | Exact /bin/sh hash; /dev/rd0a root; /dev/sd0a on /mnt FFS excluding read-only; prior actual M1a mount strings | Actual-image/prior observation; negative mocks cover wrong shell/root/media/context |
| Persistent service suppression and local patch mirror before reboot | One-shot staging, exact two file hashes, sequential replacements, exact final readback, sync and context-bound receipt; reboot outside script | Real shell logic under private path/mock utility translation; new native observation pending |
| No command queue or manual repair | Finite controller sends one newline-terminated answer per fresh prompt; no stdin passthrough; unexpected prompt/error/receipt/EOF/deadline/cancel stops | Offline positive/negative replay; no unattended-installer claim |
| Installed base command and exact option closure | Base set manifests and32-command pinned manual/implementation ledger; printf is /usr/bin/printf; stat/lstart/comm, fractional sleep, hash/mount flags supported | Verified primary source + scoped prior M1a observations |
| Daemon startup before exec / exited child command changes | Bounded expected-comm startup capture; birth/state checks; zombie wait/reap before live command check; new host policy polls own Popen first | Real functions under deterministic process/signal mocks |
| Official package commands/configuration | Exact HAProxy3.2.15 and curl8.19.0 archive text-member hashes/options; native key/signature/package readbacks required before cases | Verified docs/previous scope; new ABI/config behavior pending |
| Independent guardian recovery | Durable cancellation → exact coordinator quiescence → fresh owned-group/handle observation → deletion; unknown lock/state/owner/handles quarantines; finalizers independent | Actual coordinator functions with mocked processes/filesystem failures; new live lifecycle pending |
| Native result custody | VM exit alone cannot pass; exact whitelisted frames/hashes/status, native marker and cleanup/final-observer checks required | Existing frozen case oracles retained; actual new output pending |

The actual image hash resolves RAMDISK availability; the dated source pin is a
layout/options reference, not a claim to the exact release-build Git checkout.
Reproducers and hashes are in audit/. No audit binary is installed or executed.
Acquired/derived binary data is deleted after independent verification; public
metadata/reproducers and source/license provenance remain.

Known command availability/syntax assumptions have image/source evidence. Runtime
observations deliberately pending are: this corrected bootstrap on a fresh guest,
firmware mapping, current public-key/package ABI/readbacks, patch/reboot result,
exact native TLS alert spelling, h1/h2 delivery and native process/service cleanup.
Any mismatch ends the one separately approved attempt; no silent fallback or repair.
The functional package target is historical and gives no current shipping-security
acceptance. G01–G12 remain not-run, O01 disabled/nonblocking and beta not pledged.
