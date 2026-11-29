# Vectivium engineering policy

This file records enduring choices for work in Vectivium. Start with the
[README](README.md) for product maturity and setup. Select accepted work from
[GitHub Issues](https://github.com/gonz0w/vectivium/issues); read the issue and its
comments before implementation. The owner authorized this adoption in
[#31](https://github.com/gonz0w/vectivium/issues/31). Recorded decisions persist
across sessions; agents resolve routine implementation details within accepted scope.

## Stage-specific guidance

Keep [policy.toml](policy.toml) as the sole declaration of selected
modules and dependencies. Directory presence does not select a module. Read the owning work record
and the [method entry](.agent-temper/METHOD.md#start-here). Follow the
[reading paths](.agent-temper/docs/reference/workflow.md#find-the-guidance-for-your-next-step)
and applicable local requirements before each action. Read any governing
prerequisites and current exceptions before relying on their scope.
Use the sections of the local rules that govern the action.

| Before this action | Local policy |
| --- | --- |
| Select or resume work | [work and issue selection](docs/policy/work.md) |
| Plan or run verification | [verification](docs/policy/verification.md) |
| Resolve a permission or review boundary | [action authority](docs/policy/authority.md) |
| Choose or apply an optional role | [optional role selection](docs/policy/routing.md) |

## Method and project extensions

[Agent Temper](.agent-temper/METHOD.md) owns the general engineering method at
revision `1c9e9fb7e5e1152691dbc669d5f7222a7c0c377d`. The offline copy has an exact
[source record](.agent-temper/SOURCE.md), [manifest](.agent-temper/SHA256SUMS) and
[BSD-3-Clause license](.agent-temper/LICENSE). The [Codex routing profile](.agent-temper/profiles/codex.md) is selected.
The bundled GitHub and strict-test-first profiles are inactive: Vectivium keeps
its existing issue status fields, coherent batches and milestone-entry design rules.

The following remain scoped extensions, with their original applicability:

| Source | Purpose and applicability |
| --- | --- |
| [Suite advisory standards](docs/STANDARDS.md), `331e2c22027b3da414b7abfa9d2f4ef08925b883` | Existing console, dependency, trust, provenance and evidence conventions. The advisory manifest and its 13 hashes stay unchanged; importing Agent Temper does not activate unrelated Suite automation. |
| [Suite task packet](docs/engineering/agent-tasks.md), `e9653b677a3b295d5a7c2d507f86cdc3805bd94e` | Advisory compact issue context, not another tracker or execution permission. |
| [Suite delivery and rollout](docs/engineering/backlog.md), `4aeb70ae4d7423c4ae7d52c025f94af4fb53ff22` | Already adopted delivery agreement: Ready/Done, coherent batches, proportional checks and bounded WIP. Keep its immutable central pointer. |
| [Authority](docs/AUTHORITY.md), [contributing](CONTRIBUTING.md), [testing](TESTING.md), [product contracts](docs/PRD.md) | Existing local authority, technical and evidence rules, identified by the consumer revision containing them. Relevant milestone designs and frozen evidence retain their own exact identities. |

Apply compatible stronger requirements together. File order and newer upstream
text cannot override settled policy. Missing or conflicting required choices stop
only dependent work for owner Q&A. Record the answer and any explicit supersession
in the owning issue and durable policy before relying on it. Adoption grants no
operational authority. No core deviation is introduced.

## Settled product and technology choices

Read the canonical [product and compatibility contracts](docs/policy/product.md#settled-product-and-technology-choices).

## Work selection and completion

Read the canonical [work and delivery contracts](docs/policy/work.md#work-selection-and-completion).

## Verification and documentation

Read the canonical [verification and execution contracts](docs/policy/verification.md#verification-and-documentation).

## Review and integration authority

Read the canonical [review and action authority](docs/policy/authority.md#review-and-integration-authority).

## Method maintenance

Read the canonical [documentation and method maintenance](docs/policy/documentation.md#method-maintenance).

## Current execution boundary

Read the canonical [verification and execution contracts](docs/policy/verification.md#current-execution-boundary).

## Codex routing selection

Read the canonical [codex routing and resources](docs/policy/routing.md#codex-routing-selection).

## Terra product routing update — 2026-10-27

Read the canonical [codex routing and resources](docs/policy/routing.md#terra-product-routing-update--2026-10-27).

## One-time Terra routing integration decision

Read the canonical [historical finite decisions](docs/policy/history.md#one-time-terra-routing-integration-decision).

## One-time Temper guidance integration — 2026-10-27

Read the canonical [historical finite decisions](docs/policy/history.md#one-time-temper-guidance-integration--2026-10-27).

## Explicit policy selection

The owner-selected modular adoption in [issue #39](https://github.com/gonz0w/vectivium/issues/39)
uses root [policy.toml](policy.toml) as the sole selected-module record. Use the [stage-specific guidance](#stage-specific-guidance) before work.
Linked local contracts retain their existing applicability. PROJECT remains the entry point and retains
its prior heading anchors as pointers to the canonical extracted clauses.

Compatible stronger rules apply together. The owner controls required-policy,
selection, exception and authority changes through the existing work/review process.
The manifest describes composition; it does not authorize actions or supersede prose.
Historical finite approvals remain expired for this work; selection does not renew
WIP lanes, host permissions, check/hook waivers or operational authority.

The [manually invoked selection checker](tools/temper/SOURCE.md) reads inert declared data.
It is outside the retained method bundle and is not wired into CI, hooks or gates.
Mechanical success leaves policy meaning, source trust, approval, check applicability
and execution/integration authority unverified. Use only an already authorized executor;
missing required checks remain unavailable and block their dependent acceptance.

## One-time modular-policy integration — 2026-10-27

On 2026-10-27 the owner approved a one-time integration decision for this owning
modular-policy/checker adoption issue. For this exact separately reviewed patch,
the unchanged upstream checker, its inert synthetic contract cases, the upstream
read-only adoption auditor and trusted passive source/inventory/hash/link/role
checks may run on inert coordinator copies. No consumer module, existing validator,
hook, example command or product/native workload may execute there. No native
preimplementation red was run; exact reviewed upstream source plus meaningful
post-install positive/rejection evidence and separate source review substitute
for that missing adoption history. The checker behavior is not modified.

For this patch only, those source/configuration observations and separate review
replace unavailable mandatory BSD repository gates and commit hooks, which are
waived/not run, never passed. Existing SSH signatures, genuine author DCO, PRs,
separate review, manual title/DCO/signature checks and canonical verification remain.
Horvium's old pin-specific validator is not repaired or qualified by this decision.
Any base/head/source drift stops affected integration for renewed source review.
For this owning issue only, one temporary additional source-adoption WIP lane may
coexist with held/Review work; existing caps and native/product lanes otherwise
remain. This lane ends at this PR's merge or abandonment.
The decision ends at that same event; retain it as expired history thereafter. It is a finite integration allowance outside the standing selected
policy, and grants no future bypass, other WIP, retries, guest/runner startup,
tool installation, CI workflow/infrastructure change, model change, release,
deployment, key/trust change or control of unrelated work.

## Artifact retention

Follow the adopted [artifact lifecycle](.agent-temper/docs/reference/artifact-lifecycle.md) and the project's
existing output, evidence, recovery and approval rules. Record a bounded
retention decision in the owning issue before substantial generated output.
