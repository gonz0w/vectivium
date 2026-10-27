# Vectivium engineering policy

This file records enduring choices for work in Vectivium. Start with the
[README](README.md) for product maturity and setup. Select accepted work from
[GitHub Issues](https://github.com/gonz0w/vectivium/issues); read the issue and its
comments before implementation. The owner authorized this adoption in
[#31](https://github.com/gonz0w/vectivium/issues/31). Recorded decisions persist
across sessions; agents resolve routine implementation details within accepted scope.

## Method and project extensions

[Agent Temper](.agent-temper/METHOD.md) owns the general engineering method at
revision `4e6804a2c10be6e9ffc9fd057a7d109dcc167504`. The offline copy has an exact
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

| Area | Decision |
| --- | --- |
| Product and support | Independent OpenBSD reverse proxy/TLS appliance; current main is an offline compiler preview. Preserve standalone/non-suite installation and operation. Native protocol, service and beta acceptance remain separate gates. |
| Stack | Go management, a narrow privileged helper, suitable OpenBSD base tools and official ports for extra runtime dependencies. HAProxy is the single provisional beta engine; no silent engine switch. Keep the BSD Classic/no-JS console direction and local, pinned browser assets. |
| Protocols | HTTP/1.1 and HTTP/2 are required. HTTP/3 is optional and disabled until separately qualified; it is never a beta blocker. Pledge work follows beta under its separately authorized scope. |
| Simplicity | Prefer the established stack and stock capabilities. A new language, service, dependency or abstraction needs a current requirement, simpler-alternative comparison and maintenance/removal rationale. Changes to settled scope or guarantees require the owner; routine choices within it do not. |
| Dependencies | Preserve exact source/version/license, provenance and advisory review. Runtime additions must satisfy official OpenBSD port requirements. No download or tool installation follows from a missing check. |
| Licensing | Original Vectivium material stays private under [LICENSE](LICENSE); public licensing is deferred to the explicit release decision. Imported Agent Temper and Suite material retain their own notices. A method import does not relicense the product. |
| Evidence and custody | Preserve exact historical bytes, failures, frozen packets and source identities. Follow the latest retained-artifact direction in AUTHORITY: zero deletion of retained/native artifacts; unknown writers, lost custody or missing resource proof remain blockers. Historical canonical71e remains DCO-noncompliant. Generic cleanup instructions cannot revive the frozen deletion executor. |

## Work selection and completion

GitHub Issues alone own live scope, priority, acceptance, dependencies, status,
approach, results and continuation. Use an existing owning issue where suitable;
otherwise create a finite issue before implementation. Read its comments and audit
the actual path, worktrees, current changes, active owners and open PRs before
claiming work. Preserve concurrent work and held fixtures.

The [delivery index](docs/engineering/backlog.md) routes to the existing central
Ready/Done and WIP agreement. A ready issue names its owner, outcome, non-goals,
acceptance, dependencies, test selection, authority/holds and rollout or recovery.
A broad milestone is context, not an executable assignment. Keep small designs in
the issue; use EDDs/ADRs when a lasting contract or milestone design warrants them.
Record new findings before unrelated fixes. The owner resolves material priority,
product, architecture and authority changes.

The normal cap is two active batches per repository and one per implementer,
including Blocked and Review. Temporary exceptions belong in the owning issue
with owner, reason, review date and end condition. Closing or relabeling unmet
work does not free capacity. One coherent PR may satisfy related issues; map each
acceptance criterion to actual evidence. Use a closing line only for a fully
satisfied issue. Source-only work leaves unmet native/product acceptance open.

At handoff record the current source, completed acceptance, actual checks/review,
remaining blockers, decision owner and next bounded action in the issue. After
integration verify the canonical result, reconcile the issue and affected parent
links, and expire its WIP exception. Do not maintain a second roadmap, agent log
or status list. Existing ROADMAP and milestone documents describe durable product
scope and dated evidence; historical next-action prose does not assign new work.

## Verification and documentation

[TESTING](TESTING.md) owns commands, execution boundaries and milestone gates.
On an admitted appropriate BSD executor, document changes require the existing
`make verify`, `make standards-check` and
`git diff --check` from the repository root. Check imported source, complete
inventory and links as described below. These checks are not native acceptance.

For behavior changes specify expected outcomes and failures before implementation;
prefer meaningful test-first work. Reproduce defects first, or record why a
deterministic reproduction is unavailable and what alternative evidence will
establish the result. At milestone entry retain the existing EDD and independent
behavioral TDD requirement. Never fabricate a past red run, weaken assertions or
refresh old results to changed source. Run focused checks during iteration and
the required affected integration gates before merge; broaden only for changed
contracts, failures or unresolved concerns. Report unavailable checks as gaps.
Documentation uses source, link, policy and reader review, not artificial runtime
tests. Product, portable, native, hardware and release claims remain distinct.

Use reader-oriented Markdown and STE-informed plain English, without claiming
ASD-STE100 compliance. README owns purpose, maturity, setup and navigation; AGENTS
points to method and local policy; product docs own behavior; ADRs own durable
choices; issues own live work; dated evidence owns observations. Separate tutorials,
how-tos, reference and explanation when useful, without empty template folders.
Procedures state prerequisites, working directory, actions, expected results and
recovery. Update affected instructions and examples with behavior. Review links,
commands, presentation and comprehensibility using the
[documentation reference](.agent-temper/docs/reference/documentation.md).

## Review and integration authority

Use short-lived `codex/` branches and PRs targeting `main` in the existing private
`gonz0w/vectivium` repository. Preserve signed Conventional Commits, genuine author
DCO and the existing authorized signing identity. Do not create keys or change
security configuration to force signing. The owner already permits agents to
create/review PRs and merge eligible accepted work without per-PR confirmation.

Agents may delegate bounded read-only reviews of accepted work. Record reviewer
identity, scope, source revision, findings and limits in the issue/PR. Self-review
is not independent review. The later Codex routing decision below governs bounded implementation
delegation; runtime authority remains unchanged. Peer-agent review does not replace required affected-owner/human review,
native acceptance or explicit operational approval.

Before merge, inspect actual CI triggers/effects, current protection/check/review
requirements and exact reviewed source/base/tree. Resolve findings and revalidate
affected evidence if inputs change. Review the exact proposed squash author,
message and DCO. After merge, verify canonical parent/tree/author/message/signature
and reconcile acceptance. Source signatures and authenticated provider verification
are distinct evidence; describe the method actually used. No automatic merge
eligibility follows from a tool or passing document check.

Public releases, visibility, original licensing, new remotes, credentials, native
runs, images, listeners, service/security changes, deployment, artifact disposal,
other-repository edits and contact with external people retain their existing
explicit gates. All consumed native permissions remain exhausted. Current B1
retained-artifact restrictions remain controlling; this adoption renews none.

## Method maintenance

Keep local rules outside `.agent-temper`. Check its nine upstream files against
the recorded Git revision and SHA256 manifest; reject unexpected files and symlinks.
The only additional bundle files are SOURCE.md and SHA256SUMS. From that directory,
`shasum -a 256 -c SHA256SUMS` checks listed bytes but not inventory/provenance.
The existing document checker includes the bundle; check heading anchors separately.

Updates need a bounded issue, immutable source comparison, compatibility review,
required checks and separate review. Recheck a representative issue from selection
through completion. Classify adoption findings using the
[extension rules](.agent-temper/docs/reference/extensions.md): core defect, useful
optional practice, local requirement or obsolete guidance. Keep the method small.
Any authorized public upstream proposal uses a sanitized example; private source
or evidence stays private. An upstream merge does not change this consumer's pin.


## Current execution boundary

The owner's current [BSD-only LAB direction](https://github.com/gonz0w/suite-standards/issues/33)
controls this project. All repository checks, commit hooks, tests, builds,
scanners, formatters and content/document validators must run on an admitted
appropriate BSD executor. Mac/Linux may perform trusted source coordination and
read-only source review; they must not execute these repository checks or
candidate workloads. A tool command listed below is a required gate, not host
execution permission. No new executor or runner startup is authorized here.

Prior adoption-only host/runner/fixture exceptions are exhausted and do not
cover this routing update or another candidate. Preserve their results as
historical observations. Missing BSD validation remains blocked/not run; do not
reuse an expired exception, bypass a hook, weaken a selector or relabel host
observations as accepted BSD evidence. This boundary applies to the lead and
every configured role. New execution admission needs the owner's explicit scope.

## Codex routing selection

On 2026-10-24 the owner explicitly requested the existing Temper adoption update
and Codex routing selection. This replaces the previous no-optional-profile
decision for Codex only. The selected profile supplements the method; local
contracts and execution, access, native, release, deployment and merge gates
continue to apply. Cam owns changes to this routing selection and its authority.
The primary chat keeps its current configured model.

| Role | Model / effort | Local applicability |
| --- | --- | --- |
| `temper_workflow` | `gpt-6-luna` / `medium` | Bounded routine read-only inspection, summaries and evidence collection. |
| `temper_product` | `gpt-6.1-terra` / `medium` | Bounded documentation, visual checks, authorized browser tasks and small specified UI fixes |
| `temper_implementer` | `gpt-6.1-sol` / `high` | Owner-accepted bounded implementation with explicit nonoverlapping file ownership and authorized checks only. |
| `temper_analyst` | `gpt-6-astra` / `high` | Difficult bounded read-only analysis or separate complex review. |
| `temper_reviewer` | `gpt-6.1-sol` / `high` | Separate bounded read-only final source/policy/evidence review. |

Role files live in `.codex/agents/`, outside the immutable bundle. The owner
explicitly selected model-routed implementation subagents and authorized this
fleet update on 2026-10-24 so existing adopters are ready. This replaces the earlier
read-only-only delegation allowance with bounded implementation delegation within
owner-accepted work and explicit nonoverlapping file ownership. The reason is to
apply the accepted role routing while the lead retains integration and authority
decisions. Existing read-only inspection and separate review remain permitted.
No generalized operational, native, execution or merge authority follows. No role may execute a held candidate, native workload or check.
A reviewer must not author the change it supplies required separate review for;
agent review does not supply independent human or GitHub approving review.

The lead owns work selection, tracker writes, integration and returned-evidence
validation. Supply the issue with discussion, applicable policy, relevant source,
acceptance, inputs, edit boundaries, checks and stop conditions in each assignment.
Use at most three concurrent spawned agents, excluding the primary, and honor
stricter existing resource, WIP and ownership limits. Recursive delegation needs
a lead assignment; role configuration grants no additional spending or access.

If a selected role/model is unavailable, record the failure and observed settings
without silent substitution. The lead may perform the bounded work on its current
model only when existing permission, resource and quality requirements permit;
otherwise obtain the missing owner decision. Preserve failed evidence and return
ambiguous scope or repeated failures to the lead.

TOML/source validation establishes configuration only. Actual discovery and
model/effort routing remain **unverified** until a fresh supporting Codex client
exercises each applicable role and exposes observed runtime metadata. Record
client/version, source, requested and observed settings, results and limits in
the owning update item. Existing chats and agents do not switch models when these
files change. Do not change project trust, permissions or integrations to make
a routing check pass; unavailable metadata stays an explicit limitation.

## Terra product routing update — 2026-10-27

The owner authorized this workflow/model-routing update and integration after
review in [the owning issue](https://github.com/gonz0w/vectivium/issues/35). Select `temper_product` with
`gpt-6.1-terra` / `medium` from the recorded upstream pin. This adds product-facing
work to the selected routes; the existing workflow, implementer, analyst and
reviewer settings remain unchanged. The local role is
[temper_product](.codex/agents/temper_product.toml).

Use the product role only for accepted documentation, visual inspection, explicitly
authorized bounded browser tasks and small UI fixes with specified behavior and
observable acceptance. Substantial implementation stays with the implementer;
ambiguous design goes to the analyst. Existing risk, platform, execution and
separate-review requirements override a routine product assignment. The author
cannot supply its own required separate review.

For this role only, the lead may explicitly select `temper_implementer` with
`gpt-6.1-sol` / `high` as the one approved fallback when Terra is unavailable or
cannot perform the task with available tools. Record that selection and confirm
capability, tool availability, existing permissions and task/resource limits
before dispatch. Missing tools are not installed by choosing another model.
Retain stricter dispatch/risk rules and stop if the fallback is unsuitable. Other
routes keep their existing fallback policy; no automatic substitution, recursive
delegation, extra retry or higher limit follows.

Terra requires a supporting client/account; Codex CLI requires 0.159.0 or newer.
Start a fresh consumer session and inspect actual role/model/effort metadata
before claiming observed routing. Configuration and source review do not prove
runtime discovery, model execution or measured quality/cost benefit. These remain
unverified until observed. This selection changes no primary-chat model, CI,
hooks, trust, permissions, product/platform or consequential-action authority.

## One-time Terra routing integration decision

On 2026-10-27, Cam approved the reviewed one-time Terra routing integration
proposal for [this owning issue](https://github.com/gonz0w/vectivium/issues/35). Separate exact-source review supplies
acceptance for the declarative workflow/model/provenance patch. Required native
BSD checks and commit hooks are waived/not run for this patch only; SSH signatures,
genuine author DCO, PRs and separate review remain. One additional bounded routing
batch is permitted for this repository, ending at merge or abandonment. This
decision expires at that PR's merge or abandonment and authorizes no CI
infrastructure, product, release, deployment, other permission/protection change,
future bypass or runtime-routing claim.

No VM, runner, publisher, tool installation, extra retry or infrastructure startup
is included. Existing failed evidence remains failed; earlier exceptions stay
expired outside this exact Terra patch and policy recording.

## One-time Temper guidance integration — 2026-10-27

On 2026-10-27 the owner approved a one-time integration decision for this owning
Temper guidance-refresh issue. For this exact reviewed pin/provenance patch only,
the upstream read-only auditor and trusted passive source/inventory/hash/link/
role-preservation checks may run on inert coordinator copies. Separate source
review and those checks replace unavailable required BSD gates and commit hooks,
which are waived/not run, never passed. Existing SSH signatures, actual-author
DCO, PRs, separate review and canonical verification remain. No consumer check,
module, hook or product/native workload may execute on that host. The decision
ends at this PR's merge or abandonment and grants no future bypass, CI workflow/
infrastructure change, executor startup, model change, release or deployment.

Owning work: [issue #37](https://github.com/gonz0w/vectivium/issues/37).
