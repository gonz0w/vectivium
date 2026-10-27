# Work and delivery contracts

These local clauses were extracted from [PROJECT.md](../../PROJECT.md) without changing their
requirements. Source identity is the consumer revision containing this extraction.
Command paths and literal configuration paths remain relative to the repository root.
Selected applicability is recorded only in root `policy.toml`; linked contracts retain
their existing scope. The owner changes required policy through the existing process.

## Work selection and completion

GitHub Issues alone own live scope, priority, acceptance, dependencies, status,
approach, results and continuation. Use an existing owning issue where suitable;
otherwise create a finite issue before implementation. Read its comments and audit
the actual path, worktrees, current changes, active owners and open PRs before
claiming work. Preserve concurrent work and held fixtures.

The [delivery index](../engineering/backlog.md) routes to the existing central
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
