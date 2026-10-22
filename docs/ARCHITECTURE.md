# Architecture direction

The offline Go preview compiler in `internal/plan` and `cmd/vectivium` is
implemented as [M2a preparatory work](milestones/M2a/EDD.md). The service/helper,
storage and integration architecture below remains proposed. [ADR-0001](adr/0001-provisional-haproxy.md)
and [feasibility](FEASIBILITY.md) constrain the engine and package decision.

```mermaid
flowchart LR
    client[Clients TCP HTTP1.1 and HTTP2] --> edge[Arxwall perimeter PF]
    edge --> proxy[HAProxy TLS and routes]
    proxy --> waf[Required WAF inspection path]
    waf --> origin[Backend pools]
    operator[Operator] --> console[Unprivileged Go console and control]
    console --> helper[Narrow local privileged helper]
    helper --> proxy
    helper --> cert[Persistent certificate generation store]
    acme[Base acme-client plus httpd challenge path] --> cert
```

The diagram shows a WAF-required route. A route may be explicitly declared without
WAF only as an intentional policy choice before apply; an attached required WAF
can never be silently bypassed. Network reachability and origin access controls
must enforce the chosen path. Other valid WAF topologies need an integration ADR
and G10 evidence. DNS supplies names externally. PF changes belong to Arxwall or
an independently managed perimeter, never implicit proxy apply side effects.

Standalone core operation is a required acceptance path: operator-configured
public TLS and ordinary backend pools work without another suite product or a
pairing descriptor. Optional attachments have minimal explicit, documented and
versioned interfaces; selecting a counterpart is a feature-level dependency, not
a product-wide prerequisite. An unavailable required inspector must refuse the
affected inspection path; it must not fall back to an ordinary pool. G09/G10
require separate standalone, unconfigured-attachment and enabled-failure evidence.

Implemented source is narrower than that architecture. The default CLI renders
only explicit `inspection=none` routes directly to configured backend pools.
The separate paired PR consumes AGPAIR2/P3 for its optional inspection path; it
is not a prerequisite or mixed-mode service. The independently based
[standalone source MVP](design/standalone-supervisor-source.md) now implements
protected generation/journal ownership, validation, foreground child lifetime,
stopped apply and explicit recovery. Its operational entry refuses before effects.
Native delivery and turnkey installation/service integration remain unqualified
or unfinished. [Required completion work](STANDALONE-BACKLOG.md) automates routine
MVP steps; uncertain ownership still refuses. No universal-adapter framework is selected.

HTTP/3 is optional and disabled by default: no baseline UDP bind, h3 Alt-Svc
advertisement or early data. It is not a beta prerequisite. A separate O01 feature
design must qualify the exact package and required inspection/recovery path before
explicit opt-in. Existing QUIC build capability does not enable the feature, and
optional experiments cannot broaden resource/network effects without review.

## Process and ownership model

- HAProxy: sole beta traffic engine, TLS/routes/pools/health and selected metrics.
  Official OpenBSD package and rc integration must be qualified unchanged first.
- Go management: planned `cmd/` and `internal/` layout, canonical desired model,
  console, immutable generation rendering, validation results and audit metadata.
  The M2a preview has an explicit entry design and a stdlib-only Go module;
  it does not start management services or claim full M2 entry.
- Privileged helper: local authenticated/authorized typed requests only. Constrain
  operations, paths, generations, sizes, owners/modes and deadlines. No arbitrary
  command, file, signal, Runtime API string or shell execution surface. Audit
  caller/request/generation/result without secrets. Choose implementation language
  and exact privilege transitions in M2 EDD after ports/rc facts are known.
- Base tools: `acme-client` for issuance/renewal evaluation, `httpd` for a narrowly
  scoped HTTP-01 challenge path, `rcctl`/rc scripts for owned daemon lifecycle when
  later authorized. Use base LibreSSL where the exact package does. No custom TLS
  stack builds or parallel relayd frontend to paper over package gaps.

## Configuration lifecycle

1. **Validate:** parse a bounded canonical model; reject conflicting names/ports,
   unsafe paths, unsupported protocol combinations and missing trust/cert/WAF
   prerequisites. Render a deterministic candidate. Run exact-package config
   validation (including `haproxy -c -f` later in an approved environment) and any
   relevant base-tool syntax checks without treating them as readiness tests.
2. **Stage:** acquire a single-writer lease, check expected generation, write and
   fsync a protected immutable generation with checksums, cert references,
   ownership/modes and a durable intent journal. Never overwrite the only good
   copy. Restrict symlinks/traversal and same-filesystem rename assumptions.
3. **Apply:** recheck generation and prerequisites, activate one component at a
   time, observe actual daemon/certificate/protocol state, then mark observed
   generation. Bounded drain/reload uses verified PID/socket ownership; preserve
   long streams under the specified budget and report forced terminations.
4. **Recover:** after failure/restart reconcile intent, durable files and actual
   process state. Prefer the last verified compatible generation; validate it
   before reapply. Failed recovery blocks further writes and exposes a precise
   degraded state plus operator steps. Keep a bounded history and failure record.

This is journaled reconciliation, **not cross-daemon atomicity**. A file rename
does not atomically change HAProxy, httpd, PF, WAF or DNS. Distinguish desired,
staged, applying, observed, degraded and recovering states. Test failures between
every durable write and service transition; do not return success on partial apply.

## Certificate lifecycle

Keep ACME account state, private keys, issued chain, expiry/identity metadata and
last verified usable generation persistently in a root-controlled store; exact
paths/modes/backup format are M2 design inputs, not installer promises. Keep raw
ACME output separate from a validated engine PEM/chain generation. Verify key
match, SANs, validity, chain/trust policy and permissions before activation.
Serialize renew/import/rotate/apply; journal each durable transition. Protect and
test restore of encrypted/offline backups and account state without logging keys.

Use base `acme-client` output and a scoped `httpd` challenge handler if exact-target
feasibility passes. HTTP-01 routing/port-80 ownership must be explicit: choose
either narrowly delegated challenge traffic or a dedicated address under the
perimeter contract. Never let httpd become a competing TLS frontend. Renewal
failure retains a still-valid last good certificate, reports expiry risk and
uses bounded retries; expired/invalid state must not be reported healthy.

HAProxy Runtime API may support selected certificate, map, server-state and
telemetry operations. It is not a general full-configuration API or durable
source of truth. Prefer a uniform persisted generation/reload path initially;
allow a selected runtime update only after exact-version tests show disk/runtime
reconciliation and rollback. An in-memory certificate transaction is not durable
issuance. Reject unpersisted changes or surface divergence explicitly.

## Isolation and product boundaries

Constrain helper authority and management credentials independently of traffic
auth. Inspect HAProxy privilege drop/chroot/rc behavior on the actual package;
do not infer sandboxing from OpenBSD hosting. Beta is not pledged. Post-beta
pledge work is a distinct reusable patchset with upstream-style minimal diffs,
license retention and reproducible port application, never an implicit beta gate.
