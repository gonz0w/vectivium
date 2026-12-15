# Testing conventions

Current execution boundary: [PROJECT.md](PROJECT.md#current-execution-boundary)
controls every command below. Classified portable documentation/source checks may
run on a permitted development host under the
[host and target policy](docs/policy/verification.md#portable-checks-and-target-verification).
OS-dependent and native checks retain their target and separate effect authority.
Historical results remain tied to their actual source and environment.

[PROJECT](PROJECT.md) records the method and settled verification policy. A named
command does not authorize its effects. Retained/native artifacts follow the latest
zero-deletion direction in [AUTHORITY](docs/AUTHORITY.md); generic fixture cleanup
cannot authorize their disposal or reuse a frozen historical executor.

## Foundation checks authorized now

Run `make verify` with the existing Python 3 (pickup: 3.14.7). It parses JSON,
checks local Markdown links, requirement/gate consistency, retained token hash
and unchanged not-run product status. `make standards-check` also reads immutable
Git blobs from `~/DEV/Suite-Standards` to check adopted file hashes without fetch,
checkout changes or executing that repository's scripts. Review `git diff --check`
and the full diff. These are document checks, not product/native/security tests.
For method updates, also compare the complete `.agent-temper` inventory and exact
upstream bytes, verify its SHA256 manifest and check local heading anchors. Source,
policy and independent reader review establish document acceptance; no Go/native
matrix or manufactured red test is required for a documentation-only change.

The one explicitly approved [M1a fixture](docs/milestones/M1a/RESULTS.md)
completed and was removed. Its narrowly scoped approval is exhausted; ordinary
work authorizes no new install, listener, VM, key or native experiment.

## Later milestone design

Before candidate execution, use an approved qualified boundary under the pinned
suite CI trust/capacity policy. No worker receives home, signing/SSH agent,
provider credentials or live-LAN authority. No worker is qualified merely by a
manifest, clean tree or available hypervisor. Capacity reservations are accounting,
not isolation. Coordinate with the suite owner without taking over its lifecycle.
Mac portable evidence does not establish OpenBSD behavior; emulated/architecture
coverage must be labeled accurately. No extra native/VM tests in this task.

For standalone amd64, follow the [Mac functional plan](docs/design/standalone-openbsd-validation.md#functional-testing-on-this-mac)
before [final hardware qualification](docs/design/standalone-worker-qualification.md).
Record the host, guest, accelerator and tested inputs for each result.
The [proposed first trial](docs/design/mac-arm64-linux.md) is Linux-only.
The [Mac containment gaps](docs/evidence/mac-host-qualification-2026-12-15.md)
block even that first boot. Direct TCG remains held. Candidate execution
still requires an independently qualified boundary. Keep
emulated observations separate from hardware, isolation and timing claims.
The [offline controller replay](docs/evidence/mac-offline-replay-2026-12-13.md)
records 16 passing mock cases. It grants no VM operation approval and does
not establish actual VM resource limits or final qualification.

At each milestone entry define independent fixtures/oracles for [G01–G12](docs/ACCEPTANCE.md),
exact commands/packages/clients, wall-clock/CPU/memory/disk/fd limits, failure
injection points, expected errors and cleanup. Retain failed/interrupted outputs.
Use synthetic hostnames and disposable lab state. No real CA account or public
endpoint without approval. Baseline tests require HTTP/1.1/HTTP/2, negative TLS
identity/trust/mTLS, h2/gRPC streams, WebSocket, health checks, persistent certificate
rotation and reload/drain/rollback/cleanup. HTTP/3 is optional, disabled by default
and never a beta blocker. Only a separately reviewed O01 lane may add UDP/h3
experiments; h3-only plus UDP evidence is required there because browser success
may be h2 fallback. Do not broaden the baseline fixture to attempt optional QUIC.

Tests own unique fixture IDs, paths, PIDs and sockets and record creation/removal.
Bound supervisors and cleanup under success/failure/timeout/interruption; never
kill by broad name or reclaim a resource solely because time elapsed. Reconcile
actual ownership before teardown and never touch another task's fixture. Test
cleanup preserves durable account/key/cert state according to the designed policy.

When Go exists, use gofmt, affected-package tests, vet/static analysis, targeted
race checks and bounded fuzzing of parsers/protocols as justified by behavior and
the milestone threat model. Pin toolchain/modules; review advisories/provenance.
Do not add placeholder implementation-mirroring tests or install a blanket tool
suite. Native security/recovery and browser/accessibility evidence remain distinct.

Record tested base/head/tree, standards/verifier/plan/input hashes, OS/arch/package
closure, results, time bounds and cleanup receipts. Changed source/base/verifier/
policy/environment invalidates dependent deep evidence. Require reviewed current
gates before beta; no skipped result is converted into success.

## Approved M2a source-only regressions

Use installed Go 1.27.0, `GOTOOLCHAIN=local`, `GOPROXY=off`, `GOSUMDB=off`,
`GOENV=off`, `GOWORK=off` and `CGO_ENABLED=0`. Inside the reviewed portable boundary,
run `go test -count=1 -timeout=60s ./...`, `go vet ./...`, and the bounded parser
fuzz command `go test -run=^$ -fuzz=FuzzCompile -fuzztime=3s -parallel=1 ./internal/plan`.
Format with gofmt. Tests use in-memory model/CLI streams and a fake curl driving
the real shell assertion library. No listener, VM, TLS key or native package runs.
The fixture entry under tests/native is future source, not a test to execute here.
The entry [EDD](docs/milestones/M2a/EDD.md) and [TDD](docs/milestones/M2a/TDD.md)
bound these checks. Go 1.27.0 is a development pin, not a shipping security claim.
Race/native/toolchain-security qualification and full product gates remain pending.

## Subsequent one-run N1 outcome

The separately approved [M2a-N1-v3 attempt](docs/milestones/M2a/N1/RESULTS.md)
completed preparation/cross-compilation, then stopped on a RAMDISK bootstrap
error before native product cases. Its approval is exhausted; no repair/retry or
additional guest is implied by standing PR authority. Historical coordinator source
has a known exiting-process cleanup defect and must not be reused as a launcher.
Product/native gates remain pending.

## N2 source-only bootstrap/custody regressions

The owner authorized the bounded correction after the preserved N1 failure.
[EDD](docs/milestones/M2a/N2/EDD.md), [TDD](docs/milestones/M2a/N2/TDD.md),
[assumption audit](docs/milestones/M2a/N2/ASSUMPTIONS.md) and
[results](docs/milestones/M2a/N2/RESULTS.md) bind the exact reviewed offline
Mac sandbox/replay envelope. All 36 final tests passed; source/image/option audit
is distinct from native acceptance. The retained one-off envelope has explicit
workspace paths; it is not a general CI worker or permission to execute a native
fixture. No new guest is approved. Do not invoke tools/native_fixture/host.py
outside a separately approved exact packet.

## N3 source-only mount/bootstrap correction

The [N3 EDD](docs/milestones/M2a/N3/EDD.md),
[TDD](docs/milestones/M2a/N3/TDD.md) and
[results](docs/milestones/M2a/N3/RESULTS.md) define the bounded offline replay.
It executes only mocked native interfaces in the retained deny-network Mac
sandbox: 300 seconds total, 240 seconds work, 90 CPU seconds/process, fd64,
8 MiB/file and 64 MiB aggregate temporary files. No native/product execution.
Actual image/source audit and literal historical transcripts remain distinct
from constructed controls. A new native packet and human approval are required;
passing mocks do not close the remaining setup-discovery or product gates.

## D1 dedicated source-only discovery checks

The [D1 TDD](docs/milestones/M2a/D1/TDD.md) defines the affected offline mock suite
and bounded envelope. D1-01–D1-08 support source review only; D1-09 is unrun and
requires fresh exact-packet human approval. No Go/product code changed, and no
extra native/VM test is authorized. Full-fixture source and frozen effects remain
unchanged. See [results](docs/milestones/M2a/D1/RESULTS.md).

## D1 captured-output correction

Follow [DC-01–DC-07](docs/milestones/M2a/D1/correction/TDD.md). The existing bounded
Mac mock envelope adds no native execution. Literal v1 output is hash-bound;
constructed variants exercise invariant/interpretation separation and independent
partial records. Native failure evidence, the full fixture and frozen entry stay
unchanged. A passing source suite grants no native retry or product acceptance.

## Lifecycle custody correction

Follow [LC-01–LC-07, OB-01–OB-02 and FH-01](docs/milestones/M2a/lifecycle-custody.md)
for the source-only issue #11 correction. Start with injected wait/signal and
receipt-alias regressions, then replay both fixture suites in the existing bounded
deny-network Mac mock boundary. No native entry or historical packet is executed
or modified. Observation cannot renew consumed/lost signal authority.
