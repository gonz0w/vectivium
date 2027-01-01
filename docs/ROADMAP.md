# Roadmap and milestone entry policy

| Milestone | Scope | Entry | Exit |
| --- | --- | --- | --- |
| M0 Foundation | Local requirements, boundaries, source pins and gates | Approved local direction | Consistency checks and signed/DCO foundation receipt; no product claim |
| M1 Exact-package feasibility | One release/architecture, official dependency closure, required h1.1/h2 routing/streaming, TLS/cert/health/reload/recovery experiments | Target and fixture authorization; write M1 EDD/TDD | G01 plus secure/simple HAProxy baseline decision and measured budgets; remaining required results recorded; no HTTP/3 prerequisite |
| M2a Offline preview preparation | Strict model check and deterministic candidate rendering, corrected future fixture oracles | Explicit source-only continuation plus partial M1a observations; no M1 waiver | Reviewed portable source/regressions only; G01–G12 remain unrun |
| M2 Control and persistence | Canonical model, Go management/helper, generation journal and base ACME lifecycle | M1 passes; write M2 EDD/TDD and threat/recovery design | G02, G04–G07 against implementation |
| M3 Console and attachments | BSD Classic operator workflows, WAF/DNS/perimeter contracts, independent installation | M2 contracts stable; write M3 EDD/TDD | G08–G10 and protocol regression G03 |
| M4 Homelab beta | Bounded native soak, upgrade/restore/remove and operational docs | G01–G11 evidence reviewed, lab separately authorized | G12 owner acceptance; beta explicitly not pledged |
| M5 Post-beta hardening | Reusable pledge patchset feasibility and reproducible official-port integration | Beta accepted; separate repo name/payload and work approved | Independent sandbox regression/security evidence; no retroactive beta claim |
| M6 Open-source release | Final licensing, provenance, support/security docs, release payload | Homelab validation and explicit public license/visibility/publication approval | Reviewed immutable release with source/license obligations satisfied |
| Optional HTTP/3 lane | Frontend QUIC bonus, outside the baseline/beta critical path | Required baseline takes priority; separate feature EDD/TDD, package/security and effect/resource review before any experiment | O01 before explicit opt-in; otherwise disabled by default. May lag beta/release indefinitely |

These are high-level milestones, not completed features. Write the detailed EDD
and independently specified behavioral TDD only when entering the next milestone.
Each design names acceptance IDs, exact target/toolchain, budgets, privilege and
storage effects, recovery, evidence capture and cleanup. Resolve contradictions
before execution. Acceptance IDs can be refined in review, never deleted to
convert a failed run to success. No other suite project or Codevium work is owned
by this roadmap. Auth attachment remains optional later; upstream h3 and HA are
uncommitted future directions requiring separate requirements.

The owner explicitly prioritized security and ease over HTTP/3 adoption. No M1–M6
exit depends on O01. A missing/experimental QUIC feature is not a baseline blocker
or reason to add a second engine. HAProxy remains selected unless evidence shows
a material required-baseline feasibility or secure-simplicity problem.

Standalone core operation, optional explicitly configured attachments and minimal
documented/versioned extension boundaries are acceptance requirements, not M3
polish. M2's standalone install/start/apply/recovery critical path must progress
without waiting for an Aegvium or other suite attachment to qualify. M3 adds
integration evidence without converting another product into a core prerequisite.
Counterpart-specific qualification gates support/enabling of that optional
feature; until then the feature refuses. The standalone G09/G10 boundary and
all other applicable core safety/native requirements remain mandatory.
The offline no-inspection renderer and
[standalone foreground source MVP](design/standalone-supervisor-source.md) are
independent of paired source. Their native acceptance gates remain open. The
[required standalone completion backlog](STANDALONE-BACKLOG.md) covers automated
installation/service integration, certificates, safe updates/recovery and non-suite
qualification; manual foreground/stopped-apply steps are not the finished product.

The current finite [D1 preparation](milestones/M2a/D1/README.md) is source-only
setup discovery for M2a. It stops before installed boot and carries no product
acceptance. Do not expand or dispatch the full fixture before reviewing actual
bounded discovery under a separately approved exact packet. Shared cache/image
optimization contracts are owned by the suite coordinator.

The [normalized-input inspector amendment](design/normalized-inspector-amendment.md)
is a Vectivium-side proposal for joint Aegvium review. It retains mandatory
inspection and permits only independently proved, enumerated normalization.
It does not adopt a new contract, lift the validation pause or enable traffic.

Its [proposed companion pairing bytes](design/pairing-bytes-proposal.md) and
[independently authored complete vectors](design/pairing-byte-vectors.json) freeze
the descriptor, profile/rules capability binding and104-byte preflight for joint
Aegvium review. They remain unadopted fixture data, with no parser, TLS, package,
engine, generation-history or serving-readiness evidence.

## Suite service reuse

At milestone entry, check existing Suite services and planned capabilities before
building a parallel implementation. Prefer qualified reuse. Record any gap, local
fallback and recovery test in the owning issue. Preserve standalone operation and
all native gates.

- [#29](https://github.com/gonz0w/vectivium/issues/29) Qualify standalone routing first. For Aervium ELBv2 (gonz0w/aervium-core#130), evaluate existing listeners and target health before adding proxy logic. Prefer Aegvium for required inspection. Reject bypass on inspector failure and verify origin isolation.
- [#23](https://github.com/gonz0w/vectivium/issues/23) Prefer an admitted issuer for private links. Retain endpoint key custody, local import, ACME and standalone recovery. Test rotation at the relying peer and preserve verification during issuer loss.
