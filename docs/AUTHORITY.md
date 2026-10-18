# Authorization and exact future requests

## Current authorized scope

The 2026-10-18 delegation approves creation of the eighth suite project's local
foundation at `~/DEV/ReverseProxy`. Owner direction: “ok, continue with your plan.
HA proxy seems right. if intenral openbsd tools do work, follow that track.”
This owns only ReverseProxy; another suite task owns other repositories and
Codevium lifecycle work. Local read-only research, small reversible documentation
changes and a signed/DCO commit using the existing authorized identity are covered.

There is no approval for new credentials/keys, software installation, listeners,
VM starts, firewall/service changes, deployments, public release, visibility
changes or relicensing. No contact with external people/groups and no issues,
PRs or patches in others' repositories. Published OpenBSD porting/testing guidance
may be followed independently; do not contact a maintainer as part of doing so.

## Prepared requests — not granted or executed

| Request | Exact proposed scope and decision needed |
| --- | --- |
| Remote | Approve new `gonz0w/reverseproxy`, private initially, empty remote creation followed by only the reviewed local foundation commit/tree reported in the completion receipt; no issues, Actions, Pages, releases, secrets, protections or deployments. Payload consists of the tracked foundation README/conventions, PRD/architecture/ADR/roadmap/gates, source/license/standards records, tokens and offline documentation checker. If the destination exists at action time, re-audit rather than overwrite. |
| M1 environment | Choose one exact supported OpenBSD release and architecture from the homelab, package channel/mirror and isolated disposable target. Review a concrete M1 EDD/TDD with fixture ID, resources, ports, network/CA reachability, commands and cleanup before approving any install, VM or listener. No fixture name, target or package closure is yet known, so this row grants no execution authority. |
| Native effects | Approve the enumerated matching official package installation and owned service/listener/certificate-test operations on that target only, after exact-package metadata and resource bounds are reviewed. Separate any PF/perimeter/DNS/WAF coordination from proxy configuration. No host-wide effects inferred. |
| Pledge patchset | After beta, review an exact reusable patchset repository name/payload under gonz0w. No name is selected or repository created now. Keep upstream file licenses/style and reproducible port patches; no upstream contact/submission. |
| Open-source release | After homelab validation, approve the original-material license, exact immutable payload, public name/visibility and release action. Preserve all upstream notices/obligations; no existing material is relicensed implicitly. |

Remote availability was checked read-only: `gonz0w/reverseproxy` returned HTTP 404
to the existing authenticated account at pickup. This is an observation, not a
name reservation or permission to create. No remote is configured locally.
