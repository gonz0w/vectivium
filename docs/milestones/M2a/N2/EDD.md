# N2 source remediation entry

Base: 35d90566450c7982bc8d9f2954e6ad4544422ed6. This work corrects the bounded
Vectivium fixture source after N1 failed; it does not change the product compiler,
historical N1 artifacts or consumed native approval. No guest is authorized here.

Audit the authenticated release bsd.rd as data: bounded ELF rd_root extraction,
FFS1 directory/inode interpretation and stripped instbin builtin-pointer tables.
Retain exact hashes, inventories, primary-source layout references and reproducers;
delete acquired/derived binary data after independent audit. Distinguish bootloader
syntax, SMALL RAMDISK shell/tools, installed base and enumerated ports tools.

Replace manual queued bootstrap commands with a finite serial driver. Each step
admits one exact response only after its expected prompt/receipt, with a fresh
packet context. Verify selected sets, create the payload device using the actual
MAKEDEV script, mount read-only media, execute a RAMDISK-only write/readback script,
then issue reboot separately after its exact receipt and prompt. Unknown prompts,
missing tools, write/readback failures, premature/duplicate/wrong-context markers
and timeouts stop; no interactive repair path. Installed commands remain gated
behind the installed GENERIC boot and explicit local patch/package verification.

Keep live-process ownership strict. For the actual Popen child, poll/wait establishes
exit/reaping before mutable command inspection. A watcher cannot reap: a matching
birth/PGID plus Z state is a known exited identity, not a live command mismatch,
and never alone establishes complete group cleanup. Surviving owned descendants
still drain. Changed live identity or unknown ps observation refuses signals.

Cleanup actions execute independently so a termination error cannot skip child/
guardian reap, log close, group observation or failed-result custody. Preserve
primary and cleanup errors. Guardian recovery cancels durably, quiesces the exact
coordinator, then checks ownership/handles before deleting; ambiguity quarantines.

Offline regression execution is confined to a new temporary Mac deny-default
sandbox, frozen source, private HOME/TMP, no credentials/network/listeners, one
Python test worker with bounded serial Mac-shell/mock-utility children, bounded CPU/fd/files and at most five minutes including cleanup.
Tests replay serial text, inject process observations and run the RAMDISK shell
logic with only private path translation and mock utilities. They never launch QEMU, OpenBSD code, product code, a listener or a real signal target.

Independent review must cover the full command audit, meaningful failure replay,
ownership/cancellation ordering and final source identities before the corrected
packet is frozen. Native behavior, actual TLS diagnostics and product gates remain
pending. A later native request must name the exact new packet and preserve the
one-guest 1 CPU/1 GiB/8 GiB/60-minute/1 GiB staging limits; no request is made until
all known bootstrap assumptions have source/image evidence and no static blocker.
