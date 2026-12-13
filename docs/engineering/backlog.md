# Delivery and work selection

[PROJECT](../../PROJECT.md) selects Agent Temper as the general method. Vectivium
keeps the already adopted [Suite delivery agreement](https://github.com/gonz0w/suite-standards/blob/4aeb70ae4d7423c4ae7d52c025f94af4fb53ff22/docs/backlog-delivery.md)
and [rollout](https://github.com/gonz0w/suite-standards/blob/4aeb70ae4d7423c4ae7d52c025f94af4fb53ff22/docs/backlog-delivery-rollout.md)
at `4aeb70ae4d7423c4ae7d52c025f94af4fb53ff22` as its delivery extension. Cam
(@gonz0w) owns policy. The central source owns Ready/Done, Kanban/INVEST refinement,
coherent batches and proportional checks; do not fork it into another local policy.

## Select and finish work

1. Read the selected [GitHub issue](https://github.com/gonz0w/vectivium/issues) and
   its comments. Issues own live acceptance, priority, dependencies and status.
2. Check Ready criteria, actual open work, current WIP, authority and collisions.
   The normal limit is two active batches per repository and one per implementer;
   In Progress, Blocked and Review all count. Record any explicit temporary
   exception in the issue before pulling, with owner, reason and review/end condition.
3. Use [TESTING](../../TESTING.md), [authority](../AUTHORITY.md) and the
   [task context](agent-tasks.md) to select proportional authorized checks.
4. Map PR acceptance to actual evidence, preserve unmet native/product criteria,
   obtain required independent review and complete the current integration gates.
5. Verify canonical integration, reconcile the owning issue/parents and expire
   the batch's exception. No source merge alone closes native/product acceptance.

For document-only work, existing checks are `make verify`, `make standards-check`
and `git diff --check`, plus the focused provenance/link/policy review in PROJECT.
Do not run a native fixture or complete product matrix for a policy edit. Inspect
actual workflow triggers before publishing; historical absence of workflows is
not a permanent fact or permission to change CI/security settings.

## Earlier adoption and history

[#28](https://github.com/gonz0w/vectivium/issues/28) completed through
[PR30](https://github.com/gonz0w/vectivium/pull/30). Its Vectivium adoption exception
ended with that integration. The [original 2026-10-23 queue and WIP snapshot](https://github.com/gonz0w/vectivium/blob/3201bd64d0d177a6fccd866ca07d72f12be4e27b/docs/engineering/backlog.md)
remains in immutable history; its statuses, source hashes and recommendations are
dated observations, not current assignments or permission. No capacity decision
for Bootweave or another implementer follows from this clarification.

The separate Agent Temper adoption [#31](https://github.com/gonz0w/vectivium/issues/31)
owns its finite documentation scope and temporary exception. Consult GitHub for
current work rather than maintaining another status table here. Product milestones
remain in [ROADMAP](../ROADMAP.md); frozen/native evidence and latest retained-artifact
direction remain in AUTHORITY. Preserve held drafts and actual failures.
