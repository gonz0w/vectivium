# Fixed N1 executor: approval required

These sources are a reviewed proposal, not evidence of execution. Never import or
run host.py, verify_inputs.py, guest.sh or the frozen fixture before the explicit
human approval bound to this packet. No approval receipt is included. The receipt
is a trusted coordinator record of that approval, not a way to grant permission.

The product source remains cac8e0ba250f62bcfc34d873489a5d8d8f63e374. Changes to this
executor after approval require a newly reviewed packet and approval binding.
There is one fixture and one clock, including verification, build, acquisition,
manual installation, cases and cleanup. A stop ends the attempt; no retry/reset.

## After approval: exact host entry points

Use the existing Python executable pinned in inputs.json, without -O or inherited
Python options. Run from /Users/cam/Documents/Codex/2026-10-18/task-2 with a minimal
environment (PATH=/usr/bin:/bin:/usr/sbin:/sbin, HOME and TMPDIR the workspace,
LANG=C, LC_ALL=C, PYTHONDONTWRITEBYTECODE=1). Do not use a shell profile, agents, provider credentials or
PYTHONPATH. The pinned Python's installed runtime/stdlib and macOS base are trusted
host dependencies; executable hashes do not establish hermetic runtime isolation.

Record the human approval reference and this packet's final MANIFEST.json hash in
an exclusively created, private external receipt with these fields:

```json
{
  "approved": true,
  "packet_manifest_sha256": "<final approved manifest hash>",
  "source_commit": "cac8e0ba250f62bcfc34d873489a5d8d8f63e374",
  "authorization_reference": "<actual human approval message reference>"
}
```

Invoke `<pinned-python> <packet>/executor/host.py prepare --approval <receipt>`.
The one-hour clock starts before the first packet verification. The fresh job is
exactly /Users/cam/Documents/Codex/2026-10-18/task-2/probe-arm64-m2a-n1-v3; an
existing job path blocks preparation. Preparation verifies source/tools, admits
foreground capacity, checks the build boundary, cross-compiles, validates signed
inputs and creates read-only media. Its independent job watchdog survives between
prepare and run. It stops new work at 45 minutes even if no VM has been launched.

Only after prepared.json and all recorded checks pass, invoke the same Python,
source and receipt with `run --approval <receipt>` in an interactive terminal.
It rehashes every materialized input and performs a second capacity observation.
The exclusive one-guest lock and launched flag prohibit another launch. Do not
run the QEMU argv yourself or modify a file to bypass a gate. Do not attach to
another suite VM or kill by process name.

## Manual serial installer steps in that single run

1. Select Install, keyboard/default console, hostname vectivium-n1.fixture.invalid,
   no network interface, synthetic root password `VectiviumN1Only`, no sshd, no
   X, no user account and UTC. The coordinator redacts that exact synthetic
   password from serial output. No real password, key or credential is entered.
2. Select the observed new 8 GiB sd0 disk only, whole-disk OpenBSD automatic
   partitioning. Sets come from the read-only cd0 installer at 7.9/arm64. Select
   only bsd, bsd.rd, base79.tgz and man79.tgz; deselect bsd.mp, compiler, games
   and every X set. Verify the chosen disk and sets from prompts before answering.
   If the CD lacks inner SHA256.sig, retain the prior disclosed choice: accept
   sets only because the entire ISO passed the pinned authenticated outer digest;
   do not claim inner signatures. Unexpected media/layout is a stop.
3. Before the first installed boot, choose the installer exit shell and append
   these lines to the installed /mnt/etc/rc.conf.local:

   ```
   sshd_flags=NO
   ntpd_flags=NO
   smtpd_flags=NO
   unwind_flags=NO
   sndiod_flags=NO
   ```

   Write `file:///mnt/probe` to /mnt/etc/installurl. No host configuration changes.
   Reboot this same guest. At the OpenBSD boot prompt, verify the installed disk
   by `ls sd1a:/etc` before `boot sd1a:/bsd` if UEFI selected the CD again. sd1a
   is the prior observed firmware mapping, not an unconditional identity: a
   different or ambiguous mapping stops the attempt. Do not reinstall/relaunch.
4. Log in as root with the synthetic password. Run exactly:

   ```
   mkdir -p /mnt/probe
   mount_cd9660 /dev/cd1c /mnt/probe
   /bin/ksh /mnt/probe/guest.sh patch
   ```

   Continue only on `N1_PATCHES_READY_REBOOT_SAME_GUEST`. Reboot the same VM once
   and select the same verified installed disk as above. The script verifies
   native release public records before signatures/patches and compares exactly
   31 applicable patch names; it does not install or boot a second guest.
5. Log in, mount the same read-only payload again, then execute only:

   ```
   mkdir -p /mnt/probe
   mount_cd9660 /dev/cd1c /mnt/probe
   /bin/ksh /mnt/probe/guest.sh all
   ```

   This checks kernel/patch/package/ABI inputs, installs exactly seven local
   official packages, checks/renders the CLI model, creates synthetic guest-only
   TLS keys and runs the frozen phases. It exports only whitelisted public
   artifacts through serial, stops owned services and powers down. No interactive
   repairs, expectation changes, additional diagnostic commands or repeated cases
   are authorized. Failure before the all-mode exit trap needs operator halt;
   host cleanup/guardians still stop and remove the same guest on any failure.

## Result and cleanup checks

QEMU exit zero is never native success. The host requires one successful script
marker, exact status.txt and the complete expected artifact inventory, verifies
every frame size/hash and rejects malformed/duplicate/unsafe export paths. A
partial export or diagnostic mismatch remains failed/inconclusive. Case oracle
artifacts distinguish pristine config from separately instrumented TLS controls.
The access-log claim is a bounded observation through a later positive sentinel
from the single-worker origin; it is not a proof about all future/backend activity
or a WAF/bypass gate. Both pristine positive nonces must be observed as controls.

All exits call scoped cleanup. The independent job watchdog first durably cancels
work and quiesces the exact coordinator before it deletes paths the coordinator
could write. Each external command has a gated birth/PGID owner record and a
separate watcher. TERM/KILL targets only verified ownership. A changed owner or
unknown open handle quarantines instead of deleting. No broader worker-security
qualification or hard host-memory limit is claimed. A 4 GiB RSS threshold is an
abort watchdog; processes have FD/core/file-size bounds, not hard memory isolation.

Inspect cleanup.json, each command result/watch record, guest-custody.json and
failure/quarantine receipts. Disposable inputs/work/run must be absent and were
checked for handles before removal; retained control/evidence files are excluded
from that deletion check because cleanup.lock is intentionally open. After the
coordinator returns, independently observe the recorded coordinator, job guardian,
command guardians and worker groups absent by PID/birth/PGID, and run a fresh
read-only `lsof -nP +D <job>` with no remaining handles. Record observation time,
unrelated VM PID/birth/command continuity and original deadline compliance in a
separate final observer receipt. Do not claim complete cleanup before this check.
No capacity is reclaimed solely because the clock elapsed.

If ordinary execution stopped before automatic cleanup completed, use the same
approved entry point `finish --approval <receipt>` for that job only; this is
cleanup, not permission to restart. Never remove an ambiguous job or reset its
clock/lock. Retain at most 64 MiB of redacted evidence, serial at most 8 MiB.
Delete no other fixture, repository or VM. No secure-erasure claim is made.

## Static review boundary

Only source reading, Python AST parsing, shell -n parsing, immutable Git comparison
and byte hashing are permitted before approval. Parsing does not qualify the
coordinator, sandbox, installer, package compatibility, guest commands, native
message spelling, process cleanup or TCP delivery. Those are the exact dynamic
observations proposed; any failure stops rather than changing this packet.
