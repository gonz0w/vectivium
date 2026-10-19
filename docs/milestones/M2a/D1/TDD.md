# D1 behavior and acceptance plan

Historical v1 preparation record. See [native outcome and source correction](correction/README.md) for current state.

This finite source-only plan precedes a separately approved native observation.
Passing source tests qualifies only review of the proposed entry. No native pass,
full-fixture dispatch, beta, pledge or product acceptance follows.

| ID | Required behavior | Evidence/oracle |
| --- | --- | --- |
| D1-01 | Only exact pinned one-ISO discovery entry can execute | Static import/dispatch, input/file hashes, source/approval binding and single-use job checks |
| D1-02 | Installer stops in known RAMDISK shell | Literal 23 recorded installer frames; split replay; reject wrong loader/kernel/disk/sets/prompts/EOF/timeouts; no reboot/halt response |
| D1-03 | Device and readonly media preserve actual diagnostics on failure | Execute actual inline commands with mocked native tools; nonzero MAKEDEV/ls/mount/dd and wrong block major/minor/type cannot issue READY |
| D1-04 | Exact root/target/type/readonly/context precede public reads | Actual shell script translated into private mock namespace; wrong media, rw payload, context/hash/producer failure stops collection |
| D1-05 | All fixed public records are bounded and accounted for | Strict 24-script-record parser plus 3 preflight records; reject missing/duplicate/extra/wrong identities/counts/export; optional file failures explicitly retained |
| D1-06 | No installed boot or failure disguised by receipt | Real host serial/stop/finalizer function with OS effects mocked; stop at receipt+fresh prompt, drain EOF, reject split late GENERIC banner and failed command envelope |
| D1-07 | Ownership errors never signal unrelated processes or delete uncertain paths | Reused PID, ps failure, zombie/descendant, signal races, finalizer failure, open handles, lock/state failure and guardian cancellation/reaping tests |
| D1-08 | Closure is compatible with exact SMALL image | Source-bound command audit, actual inventory and builtin table; remove each required item and require a missing-dependency result |
| D1-09 | New native observations are honest and independently inspected | After fresh approval only: raw diagnostic records, statuses/hash/console, time/resource/cleanup and independent final observer |

The four public text files are /mnt/etc/{rc.conf.local,installurl,fstab,myname}.
The three public keys are /mnt/etc/signify/openbsd-79-{base,pkg,syspatch}.pub.
Metadata additionally covers /mnt, /mnt/etc, /mnt/etc/signify, /mnt/bsd and
/mnt/bsd.rd. No arbitrary input path or secret-file export exists. Whole-file
hashes and optional missing/unreadable records are observations, not trust proof.

Tests run only in the retained reviewed Mac offline envelope: network/user-home
reads and source writes denied, private HOME/TMPDIR, fixed existing executables,
300-second wall/240-second work, 90 CPU seconds/process, fd64, 8 MiB/file,
64 MiB sampled aggregate temp bound, owned process-group reconciliation and
run-directory deletion. No native or product binary executes. Shell mocks run
/bin/sh with private translated paths and deliberately mocked utilities; that is
not OpenBSD execution. Retained installer frames are literal historical output;
new diagnostic values and expected keys are constructed controls.

At merge, run affected D1 regression suite, static Python/shell syntax, repository
document consistency, 13 pinned standards blobs, source/evidence hashes,
whitespace and independent review. No Go/product/full native rerun is warranted
because those files are unchanged. Re-run affected checks when relevant source
changes; do not treat receipts from older source as final evidence.

After approval, any native mismatch is a bounded failed discovery and must stop
without repair. Product/full-fixture gates remain held until observed discovery
has been reviewed and a separate scope is accepted.
