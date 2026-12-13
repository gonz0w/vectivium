# Review and action authority

These local clauses were extracted from [PROJECT.md](../../PROJECT.md) without changing their
requirements. Source identity is the consumer revision containing this extraction.
Command paths and literal configuration paths remain relative to the repository root.
Selected applicability is recorded only in root `policy.toml`; linked contracts retain
their existing scope. The owner changes required policy through the existing process.

## Review and integration authority

Use short-lived `codex/` branches and PRs targeting `main` in the existing private
`gonz0w/vectivium` repository. Preserve signed Conventional Commits, genuine author
DCO and the existing authorized signing identity. Do not create keys or change
security configuration to force signing. The owner already permits agents to
create/review PRs and merge eligible accepted work without per-PR confirmation.

Agents may delegate bounded read-only reviews of accepted work. Record reviewer
identity, scope, source revision, findings and limits in the issue/PR. Self-review
is not independent review. The later [Codex routing decision](routing.md#codex-routing-selection) governs bounded implementation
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
