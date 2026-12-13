# Product and compatibility contracts

These local clauses were extracted from [PROJECT.md](../../PROJECT.md) without changing their
requirements. Source identity is the consumer revision containing this extraction.
Command paths and literal configuration paths remain relative to the repository root.
Selected applicability is recorded only in root `policy.toml`; linked contracts retain
their existing scope. The owner changes required policy through the existing process.

## Settled product and technology choices

| Area | Decision |
| --- | --- |
| Product and support | Independent OpenBSD reverse proxy/TLS appliance; current main is an offline compiler preview. Preserve standalone/non-suite installation and operation. Native protocol, service and beta acceptance remain separate gates. |
| Stack | Go management, a narrow privileged helper, suitable OpenBSD base tools and official ports for extra runtime dependencies. HAProxy is the single provisional beta engine; no silent engine switch. Keep the BSD Classic/no-JS console direction and local, pinned browser assets. |
| Protocols | HTTP/1.1 and HTTP/2 are required. HTTP/3 is optional and disabled until separately qualified; it is never a beta blocker. Pledge work follows beta under its separately authorized scope. |
| Simplicity | Prefer the established stack and stock capabilities. A new language, service, dependency or abstraction needs a current requirement, simpler-alternative comparison and maintenance/removal rationale. Changes to settled scope or guarantees require the owner; routine choices within it do not. |
| Dependencies | Preserve exact source/version/license, provenance and advisory review. Runtime additions must satisfy official OpenBSD port requirements. No download or tool installation follows from a missing check. |
| Licensing | Original Vectivium material stays private under [LICENSE](../../LICENSE); public licensing is deferred to the explicit release decision. Imported Agent Temper and Suite material retain their own notices. A method import does not relicense the product. |
| Evidence and custody | Preserve exact historical bytes, failures, frozen packets and source identities. Follow the latest retained-artifact direction in AUTHORITY: zero deletion of retained/native artifacts; unknown writers, lost custody or missing resource proof remain blockers. Historical canonical71e remains DCO-noncompliant. Generic cleanup instructions cannot revive the frozen deletion executor. |
