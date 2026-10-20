# Reject a definite direct proxy self-route

Status: source/portable continuation delegated 2026-10-20. RP-02/G02 groundwork
within the existing M2a version1 offline preview; no full M2 entry or native claim.

## Product outcome and engineering boundary

Neither `check` nor `render` may accept a backend whose canonical numeric address
and port equal the same candidate's concrete frontend listener. Such a candidate
can route traffic back into its own frontend. This is a source-level finding,
not an observed live recursion incident. Reject before returning any candidate
bytes. Both endpoints already use the same strict netip-based parser; compare
the canonical forms. No schema, dependency, certificate read, resolver, interface
query, listener, helper, service or privilege operation is introduced.

The rule covers definite equality only. Different ports or addresses remain
accepted when they satisfy all existing model requirements. Wildcard binds,
dual-stack behavior, network/NAT/interface aliases and indirect multi-hop cycles
cannot be established from this offline input. They remain native/admission
questions; do not claim this one check proves absence of every routing loop.
Required inspection still rejects; no WAF contract or framing policy changes.

## Independent behavioral tests

| Case | Required observation |
| --- | --- |
| SR-01 | Concrete IPv4 frontend/backend equality rejects, with zero candidate bytes. |
| SR-02 | Equivalent IPv6 textual forms for the same address/port reject after canonicalization. |
| SR-03 | Same address/different port and different address/same port remain valid and deterministic for IPv4/IPv6. |
| SR-04 | Self-route in a later pool/server still rejects the whole model before output. |
| SR-05 | The real CLI check/render dispatch reports invalid input with nonzero status, no candidate stdout and a bounded diagnostic. No socket/file effect occurs. |
| SR-06 | Existing parser, renderer, stdin/output-failure and oracle regressions remain unchanged. |

Run the focused rejection regressions against unchanged compiler source first,
retain their expected red result, then apply the smallest validation change.
Use the installed pinned Go toolchain with local-only modules, CGO disabled,
GOMAXPROCS=1, `-p=1`, bounded CPU/fd/file/time/output and a deny-network private
HOME/cache/temp boundary. One worker at a time. No new fuzz campaign is needed:
no parser or grammar changes. Full Go suites, vet, gofmt, foundation/standards
consistency and independent review precede signed/DCO source PR and canonical
binding. No native fixture or existing historical coordinator is dispatched.

The broader product-validation gap remains open: actual exact-package installed
boot, HAProxy admission and H1/H2/TLS positive/negative observations, independent
origin evidence, secure-shipping target and later stream/reload/recovery gates.
The current native preparation stopped without VM launch. This continuation
supplies no native run or renewed authority; preserve all historical evidence,
denials and consumed approvals. [Issue #13](https://github.com/gonz0w/vectivium/issues/13)
tracks this correction and the remaining native product-validation gap.
