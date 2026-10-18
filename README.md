# Vectivium

Local foundation for the eighth independent BSD suite product: an OpenBSD
reverse proxy and TLS termination appliance, provisionally using HAProxy.
Management is planned in Go with a narrow privileged helper and a BSD Classic
console. Independent installation must remain possible without other suite products.

**Status: documentation foundation only. No proxy, console, installer or beta is
implemented or qualified. The planned beta is not pledged.** No upstream HAProxy
`pledge(2)` calls have been verified by this work. Source research is not runtime
evidence. HTTP/1.1 and HTTP/2 are the required baseline. HTTP/3 is an optional
bonus, disabled by default until separately qualified, and never a beta blocker.
Initial 0-RTT remains disabled in any future HTTP/3 lane.

## Read and work

- [Product requirements](docs/PRD.md), [architecture](docs/ARCHITECTURE.md)
- [Provisional engine decision](docs/adr/0001-provisional-haproxy.md)
- [Exact-package feasibility](docs/FEASIBILITY.md), [source records](docs/SOURCES.md)
- [Roadmap](docs/ROADMAP.md), [acceptance gates](docs/ACCEPTANCE.md)
- [Testing conventions](TESTING.md), [contribution rules](CONTRIBUTING.md)
- [Console direction](docs/CONSOLE.md), [standards adoption](docs/STANDARDS.md)
- [Authorization and future requests](docs/AUTHORITY.md), [license status](LICENSE)
- [Foundation evidence](docs/evidence/foundation-2026-10-18.md)
- [Completed bounded M1a fixture and limits](docs/milestones/M1a/RESULTS.md)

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
