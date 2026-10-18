# M2a-N1 — minimum native approval packet

Status: executable-source approval proposal; **not authorized, materialized, launched or
executed**. Source commit is local-only and publication is a separate pending
decision. Product source will not change as part of this packet. Any actual source
defect requires stopping, a new reviewed commit and a fresh dependent packet.

## Exact action proposed for approval

Prepare and run **one** new disposable trusted OpenBSD 7.9 ARM64 functional guest
on the Mac's existing QEMU 11.1.1 ARM64/HVF, 1 vCPU, 1 GiB guest RAM, one 8 GiB
raw disk, at most 60 minutes from the first approved preparation action through
verified cleanup, at most 1 GiB of simultaneously retained input/download/build/
staging bytes. Reserve the final 15 minutes for cleanup; stop new test work at
45 minutes. The deadline is established once and cannot be extended or reset.
Guest RAM is not a hard host-memory bound; a 4 GiB QEMU RSS abort watchdog is the
same disclosed functional-lab safeguard as before. No hostile-worker qualification
or current security/release acceptance is asserted.

Use only synthetic guest TLS keys and TCP guest-loopback endpoints. No guest NIC,
host port forwarding, tap/bridge, shared filesystem, graphical display, QEMU
monitor, UDP/QUIC, external guest DNS/ACME/network, real CA account or persistent
VM registration. No host installation, key/trust/security-setting change, service,
PF/firewall, deployment or public/private Git publication belongs to this action.
No other suite repo/fixture or Codevium lifecycle work is owned by this packet.

The precise source/tool/input identities are in packet.json, inputs.json,
source-manifest.json and verification.json. executor/README.md fixes the actual host/guest entry points and result/cleanup checks.
REVIEW-CLARIFICATIONS.md records historical v1/v2 review and current v3 clarification;
the v3 executor and this plan control the present proposal. Copies under source/ are immutable Git blobs at the approved
source commit; packages/ contains the seven rehashed cached official archives.
No package/source command has been executed to prepare this packet.

## What changes from M1a

1. A fresh single fixture replaces the deleted M1a disk. Prior timing/ownership
   files must never be reused, edited or reset. M1a evidence remains historical.
2. Add the unmodified reviewed Go CLI, cross-compiled from its exact source for
   openbsd/arm64 on the existing Mac toolchain. This is a synthetic lab binary,
   not an official runtime package or shipping Go/toolchain approval. No guest
   compiler/Go package, module download or new official package is needed.
3. Validate and serve pristine CLI-generated config before any test-only
   instrumentation. The first probe used hand-written HAProxy configuration.
4. Corrected HTTP/1.1/TLS assertions retain exact case artifacts and reject
   transport/timeouts/missing evidence. Native diagnostic mismatches stay
   inconclusive; no expectation or source edits during the run.
5. The 60-minute budget is smaller than M1a's 90 minutes. This run omits rotation,
   stream reload, OS persistence and broad recovery repetitions; those prior
   observations are not requalified by this packet. No backend h2/gRPC/WebSocket,
   real ACME, WAF/PF/DNS/UI, performance or whole-product acceptance is attempted.

## Materialization and network/package effects — after approval only

Start the clock before compilation, copying or downloads. Verify local commit,
tree, source file hashes, toolchain/QEMU/firmware hashes and this packet digest.
Fresh host load/headroom and identities of unrelated VMs must pass foreground
capacity admission. No global suite lease is claimed. If capacity is unavailable,
do not start or seize other work; record no dispatch. Admission does not establish
isolation. Manual review remains distinct from independent human acceptance.

Cross-compile in the same reviewed temporary Mac source boundary used for M2a
portable work: frozen read-only source, private HOME/temp/cache, minimal env,
no network/home/agent/token access and scoped process-group cleanup. Use installed
Go 1.27.0 with GOTOOLCHAIN=local, GOPROXY=off, GOSUMDB=off, GOENV=off, GOWORK=off,
CGO_ENABLED=0, GOOS=openbsd, GOARCH=arm64, GOMAXPROCS=1; command:

```
go build -p=1 -trimpath -buildvcs=false -ldflags=-buildid= -o <owned-output>/vectivium ./cmd/vectivium
```

Do not execute this OpenBSD binary on the host. Retain size/SHA256, build command,
source/tool identities and ELF target inspection. Delete and observe absence of
build caches before large media acquisition so their simultaneous bytes remain
within the 1 GiB staging budget. A build failure or unknown target identity blocks
dispatch. Go 1.27.0 is a development pin, not a secure shipping toolchain decision;
Go/OpenBSD runtime compatibility is an explicit native observation, not assumed.

The installer and 34 patch archives were removed by M1a cleanup. Reuse their exact
verified identities, but **reacquire the missing bytes** by host HTTPS GET only to
the URLs in inputs.json, including the pinned patch signature manifest. Do not
fetch moving indexes/current branches, substitute versions, follow unexpected
redirects, install on the host or give the guest network. The manifest lists 43
objects: 36 missing media/patch/manifest objects (667,283,801 bytes) and seven cached
packages (10,761,544 bytes). Rehash copied package bytes; revalidate media/manifest
signatures and all archive checksums. Key provenance retains M1a's published-key
trust limitation; native signify/pkg_add checks repeat in the guest.

Copy existing pinned code/vars firmware into owned inputs, use a fresh private
vars copy, and generate one read-only payload ISO containing exact packages,
patches, CLI binary, frozen fixture sources/models and public verification data.
Count both payload files and ISO, firmware copies, source, binary, metadata and
any download/build temporary files against 1 GiB before launch. M1a's comparable
complete staging was 876,982,005 bytes; the CLI/packet increment is small but its
actual byte count is a dispatch gate, not an assumed allowance. No ISO/payload
image exists yet and no complete-staging claim is made now. A budget discrepancy
blocks launch rather than increasing the limit.

## Host/guest ownership and bootstrap

Use the fixed exclusively created probe-arm64-m2a-n1-v3 job directory,
one-shot lock, owner record and raw disk; no overwrite/reinitialization/retry loop.
The approved coordinator must bind the packet digest, absolute deadline and input
validation receipt before a launch. Launch with explicit -accel hvf and virt-11.1,
-cpu host -smp 1 -m 1024 -nodefaults -no-user-config -nic none -display none
-monitor none -serial stdio; private firmware, raw disk and two read-only ISO drives.
Use the M1a corrected launch recipe: **no unsupported ARM -boot list option**.
No fallback accelerator or additional guest is allowed. executor/host.py and
executor/guest.sh are the exact new coordinator/bootstrap/case sources bound by
this manifest. Historical supervisor sources are references only and cannot run
against their old paths/deadlines. Source changes require a new reviewed packet.

Record QEMU PID, PGID, birth/command marker, supervisor and separate guardian IDs.
The guardian watches supervisor disappearance, wall/monotonic deadline and RSS;
the supervisor stops tests 15 minutes early. Minimal environment/private HOME and
close_fds withhold inherited agents/provider/signing credentials. Native package
code is trusted official-artifact functional input; no hard host sandbox or
general untrusted-worker qualification is claimed. Do not attach other VM state.

Install only bsd, bsd.rd, base79 and man79. Deselect compiler/games/X. Disable
guest sshd/ntpd/smtpd/unwind/sndiod before first installed boot; no user/SSH account.
Use synthetic console password redacted from retained output. The whole ISO's
authenticated outer checksum covers sets if no inner signature manifest is on CD;
retain the same disclosed integrity choice rather than implying inner verification.
UEFI may choose the CD again: use its boot prompt to select the installed disk,
confirmed by listing /etc on the disk before boot (M1a path sd1a:/bsd). Manual
selection is a bootstrap limitation, not an unattended install qualification.

Mount the payload read-only. Use base syspatch's file:// mirror and native signify
with installed release keys. The 31 applicable non-X patches from the pinned 34
archives should apply; 001/020/032 X patches are skipped because X is absent.
Reboot the same guest once. Any unexpected patch/package/ABI/kernel readback blocks
traffic. Install exactly the seven enumerated packages from local files only.
Read back uname, syspatch -l, pkg_info, haproxy -vv, curl -V and loaded libraries.
Do not run rcctl enable/start for package daemons. All fixture servers run in the
foreground as recorded owned children, not persistent rc services.

## Native cases and independent observations

Use only /root/vectivium-probe and owned public HTTPD fixture files. Synthetic
OpenSSL CA/server/client/wrong-CA material remains guest-only (private files 0600,
private directories 0700). Public HTTPD directory/files explicitly get 0755/0644,
fixing M1a's setup error without weakening key permissions. Server SANs include
proxy.test and origin.test; keys/certs expire within two days. The origin body is
exactly VECTIVIUM_ORIGIN_OK plus newline. Base HTTPD binds only 127.0.0.1:8444 TLS,
using its own origin certificate and a diagnostic request log; HAProxy's only bind
is 127.0.0.1:8443. No challenge HTTP port 80, UDP or external address is used.

**Phase A, pristine generated configuration.** Run the exact guest CLI check and
render against models/native-model.json, with fixture paths substituted only by
the fixed model already included. Require CLI exit 0; retain complete stdout/
stderr and hashes. Check output matches the independently frozen expected config
bytes. Validate with the exact package `haproxy -c -f generated.cfg`, retaining
exit and stderr. Do not call validation delivery success. Launch that unchanged
generated file, wait at most five seconds for readiness, and serve requests.

Perform separate --http1.1 and --http2 curls with explicit CA and --resolve to
the loopback address. Capture exact curl exit, version/status, headers/body and
stderr. Each assertion is an explicit if/fail, independent of shell set -e. Require
exit 0, exact version 1.1 or 2, status 200, empty stderr and byte-exact origin body.
--http2 with retained version=2 over this HTTPS endpoint proves the requested h2
result; fallback 1.1 fails. A backend identity/cert route error cannot pass on a
response from another origin because body, endpoint and origin diagnostic log
must agree. Retain the actual candidate hash used by the process. Unknown Host
must return 404; do not infer that from static output alone.

The product output intentionally has no diagnostic X-Vectivium-ALPN response
header. Do not fabricate it, weaken the frozen oracle, or silently alter Phase A
config. Phase A's strict curl version/status/body oracle is distinct from Phase B.

**Phase B, corrected TLS controls with explicit test instrumentation.** Stop/reap
the owned Phase A HAProxy before binding a new one. Make a separate instrumented
copy differing only by a frontend `http-response set-header X-Vectivium-ALPN
%[ssl_fc_alpn]` directive. Retain byte diff and both hashes; exact-package validate
again. This is a fixture-only config, not byte-identical product rendering. Run
the frozen protocol_tls_cases.sh baseline entry with the frozen probe_oracles.sh
at /mnt/probe. The trusted coordinator supplies a fresh context bound to this
fixture/config hash and a fresh empty private case directory. Both h1/h2 positives
must pass before wrong-CA/wrong-SAN negatives. Require the exact peer-trust or
peer-name classes and curl 60 with zero HTTP/body; other errors are inconclusive.

Stop/reap this HAProxy, then validate/start another separately retained test config
whose only further bind change is `ca-file /root/vectivium-probe/ca.pem verify
required`. Use a new context/directory. Frozen mTLS cases require valid-client h2
success before missing/wrong-client failures. Exit 35/56 must have the specific
certificate-required or untrusted-client alert; generic handshake/send/receive
failure or unexpected native spelling is inconclusive and ends testing. Context/
target/artifact rechecks must pass. No inspection of private-key bytes enters
console/evidence. No source/pattern edits or retries to force expected outcomes.

The fixture-only transforms are not privilege/management or auth attachment
implementation. All configurations use the one HAProxy engine. There is no claim
of backend h2, product mTLS policy, helper admission or cross-daemon atomicity.

## Termination, evidence and cleanup

Any hash/readback/validation/oracle ambiguity, duplicate ownership, budget overrun
or unexpected effect stops new cases. No guest rebuild, second run, fallback or
deadline extension. Retain failure/inconclusive status. Do not repeat the old 17
cases or expand into milestone implementation. Successful native observations
will still be partial: G01–G12 stay pending until their whole acceptance is met;
O01 stays disabled/nonblocking and beta remains not pledged.

First stop/reap recorded guest HAProxy and HTTPD children and read back that no
fixture TCP listener remains; record ifconfig showing no external NIC. Then halt
-p. Host supervisor waits/reaps QEMU. On failure/timeout/interruption, verified
birth/marker/PGID cleanup sends TERM only to that owned group, waits at most ten
seconds, then KILL if still owned. A separate guardian closes supervisor-loss and
absolute deadline paths. Refuse ambiguous/reused ownership rather than broad
kill-by-name. Fresh host observation verifies QEMU/supervisor/guardian/group and
open fixture handle absence, plus unrelated VM PID/birth/command identities.

Retain at most 64 MiB redacted evidence (serial at most 8 MiB), exact source/input/
binary/config hashes, versions, stdout/stderr/exits, failed cases, capacity and
cleanup receipts. Extract only owned case/public metadata through the serial
channel or another explicitly read-only custody mechanism in the reviewed job;
do not add a network/file share to retrieve output. Scan for private-key/password
material before copying. Delete only the new job's raw disk, private vars,
ISO/download/build/staging and synthetic keys (keys disappear with guest disk).
No secure-erasure claim. Confirm paths absent and no open handles before closing
manual admission. Failed/ambiguous cleanup quarantines the job and blocks another
run; do not reclaim capacity from clock expiry alone.

## Preparation state and review limit

This packet creation only reads immutable Git blobs and hashes cached artifacts;
it starts no build, product, fixture, package, VM or network command. Cached package,
QEMU, firmware and Go hashes were rechecked; media and binary realization remain
after-approval gates with exact identities/commands fixed here. The exact fresh coordinator, bootstrap and Phase A assertions are included for
static review before approval. The complete payload digest, capacity and all
dynamic checks remain after-approval gates before dispatch. Approval cannot waive
these gates or silently authorize new code/source/package/network scope. Publishing the source commit is separate.

Independent source/evidence review is complete for offline config lexical safety,
strict parsing, deterministic rendering, assertion behavior and negative/error
classification. Native syntax/delivery, literal curl/LibreSSL messages, actual
ownership/perimeter behavior and the Phase A/B integration remain unrun. The
packet's supplemental independent review is recorded separately from prior review.


The strict host custody check requires complete guest status and all case artifacts;
QEMU exit zero alone is insufficient. Both pristine positive request nonces are
observed in the origin log. The default-deny log delta ends after an observed
positive sentinel and is a bounded observation, not a proof about all future
backend activity or a WAF/bypass gate. Durable cancellation prevents host work
from resuming after cleanup; independent final observer checks remain required.
