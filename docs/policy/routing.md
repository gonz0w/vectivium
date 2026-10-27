# Codex routing and resources

These local clauses were extracted from [PROJECT.md](../../PROJECT.md) without changing their
requirements. Source identity is the consumer revision containing this extraction.
Command paths and literal configuration paths remain relative to the repository root.
Selected applicability is recorded only in root `policy.toml`; linked contracts retain
their existing scope. The owner changes required policy through the existing process.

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
[temper_product](../../.codex/agents/temper_product.toml).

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
