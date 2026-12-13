# Vectivium

Local foundation for the eighth independent BSD suite product: an OpenBSD
reverse proxy and TLS termination appliance, provisionally using HAProxy.
Management is planned in Go with a narrow privileged helper and a BSD Classic
console. Independent installation must remain possible without other suite products.

Standalone operation is a product acceptance requirement. Ordinary proxy/TLS and
backend-pool operation must not require Aegvium, Arxwall, another suite service or
suite-managed installation. Integrations are explicit optional features with
documented configuration and versioned boundaries. Once inspection is required
for a route, its failure must refuse that route rather than bypass inspection.

**Status: offline Go model compiler preview and unlinked standalone supervisor source. No running proxy, console,
installer or beta is implemented or qualified. The planned beta is not pledged.** No upstream HAProxy
`pledge(2)` calls have been verified by this work. Source research is not runtime
evidence. HTTP/1.1 and HTTP/2 are the required baseline. HTTP/3 is an optional
bonus, disabled by default until separately qualified, and never a beta blocker.
Initial 0-RTT remains disabled in any future HTTP/3 lane.

## Read and work

Start development with [project policy](PROJECT.md), the pinned
[Agent Temper method](.agent-temper/METHOD.md) and a ready
[GitHub issue](https://github.com/gonz0w/vectivium/issues). The
[contribution guide](CONTRIBUTING.md) explains delivery; the
[delivery index](docs/engineering/backlog.md) links existing Suite extensions.
The method is available offline and needs no agent plugin or runtime dependency.

- [Product requirements](docs/PRD.md), [architecture](docs/ARCHITECTURE.md)
- [Provisional engine decision](docs/adr/0001-provisional-haproxy.md)
- [Exact-package feasibility](docs/FEASIBILITY.md), [source records](docs/SOURCES.md)
- [Roadmap](docs/ROADMAP.md), [acceptance gates](docs/ACCEPTANCE.md)
- [Testing conventions](TESTING.md), [contribution rules](CONTRIBUTING.md)
- [Console direction](docs/CONSOLE.md), [standards adoption](docs/STANDARDS.md)
- [Authorization and future requests](docs/AUTHORITY.md), [license status](LICENSE)
- [Foundation evidence](docs/evidence/foundation-2026-10-18.md)
- [Completed bounded M1a fixture and limits](docs/milestones/M1a/RESULTS.md)
- [Offline model compiler and reviewed results](docs/milestones/M2a/RESULTS.md)
- [Subsequent native preparation/bootstrap failure and cleanup](docs/milestones/M2a/N1/RESULTS.md)
- [Source-only bootstrap/reaping correction and audit](docs/milestones/M2a/N2/RESULTS.md)
- [N2 native failure and N3 source correction; no dispatch readiness](docs/milestones/M2a/N3/RESULTS.md)

- [D1 native failure and source-only discovery correction](docs/milestones/M2a/D1/correction/README.md)
- [Post-D1v2 installed-boot and H1/H2/TLS proposal](docs/milestones/M2a/B1/README.md) (unapproved)
- [B1 external controller/observer source correction](docs/milestones/M2a/B1-v4/EDD.md) (source only; native assent held)

Run `make verify` using the existing Python 3 interpreter for offline documentation
consistency only. It starts no listener, VM, daemon or external connection. There
is no installation or service command yet. Do not use this repository to handle
traffic or certificates.

The local owning repository is `~/DEV/Vectivium`. The approved private source
destination is https://github.com/gonz0w/vectivium. See the
[identity decision](docs/adr/0002-vectivium-identity.md) and
[first feasibility proposal](docs/feasibility/2026-10-18-static-proposal.md).
Open-source release is intended only after homelab validation and a separate
licensing/publication decision. Private foundation publication does not approve
runtime effects or public release.

## Offline configuration preview

The stdlib-only Go CLI accepts `vectivium check < model.json` and
`vectivium render < model.json`. Use [the example](examples/model.json) for the
version 1 preview schema. `check` validates the model; `render` emits a complete
HAProxy candidate to stdout. Both reject invalid input before producing candidate
output. In an approved portable development boundary with installed Go 1.27.0,
the source entry is `go run ./cmd/vectivium check < examples/model.json` (or render).
No dependency download or installation is required.

The preview supports explicit DNS host routes and verified-TLS backend pools,
frontend HTTP/1.1/h2, numeric endpoints and deterministic rendering. Required WAF,
path routing, auth and HTTP/3 are rejected. Backend connections
whose canonical numeric endpoint equals the frontend listener are also rejected;
see the [source correction and portable evidence](docs/milestones/M2a/self-routing-results.md).
Other routing-loop and actual delivery checks remain native/admission gates.
Backend connections in this preview
are HTTP/1.1; backend h2/gRPC remains a native gate. Certificate/CA references are
lexically checked but their files are never read. The example paths are illustrative,
not a final certificate-store decision. There are no stage/apply/recover commands,
helper or service effects. Native syntax, certificate validity and actual delivery
must be qualified before use. Do not feed this preview to a live service.

The tagged [standalone supervisor source](docs/design/standalone-supervisor-source.md)
adds protected immutable candidates, one foreground child, stopped-service apply
and explicit previous-generation recovery. Its operational entry still refuses;
no native service or installation was executed. The
[required completion backlog](docs/STANDALONE-BACKLOG.md) tracks automated
installation/service integration, certificates, updates, safe recovery and
standalone/non-suite acceptance. Manual MVP steps are intermediate limitations.
The separate [paired frontend PR](https://github.com/gonz0w/vectivium/pull/21)
covers optional Aegvium-required routes; it is not a prerequisite for this source.
