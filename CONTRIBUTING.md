# Contributing

Current execution boundary: follow [PROJECT.md](PROJECT.md#current-execution-boundary).
Run all checks, hooks, tests, builds, scanners and document validators only on an
admitted appropriate BSD executor. Mac/Linux are for trusted source coordination
and read-only source review; prior adoption-only exceptions are exhausted.

Read [PROJECT](PROJECT.md) and the pinned [method](.agent-temper/METHOD.md).
Select a ready owning issue and read its comments under the [existing delivery
agreement](docs/engineering/backlog.md). No issue means no implementation. Related
stories may share one coherent PR; map acceptance to evidence and keep unmet native/product criteria open.

Cam (@gonz0w) owns product direction and acceptance. Current work is a private
offline compiler preview, with no public release. The owner delegated coherent
own-suite PRs, review and eligible merges without per-PR confirmation. See [authority](docs/AUTHORITY.md) before any external action.

Start with a bounded requirement or gate ID and a collision audit. After remote
authorization, reuse an owning issue rather than duplicate trackers. Git stores
durable requirements, ADRs and evidence; issues track live coordination. Preserve
upstream style and file licenses; keep any later port/sandbox changes reproducible
and separate. A management process must not embed or link HAProxy internals merely
to avoid its operational boundary.

At milestone entry, write its EDD, abuse/failure analysis and independent behavioral
test design, then implement the smallest reviewable change. Retain requirement →
design → test → result links. Dependencies need a demonstrated requirement, exact
version/source/license, official OpenBSD port provenance for runtime, advisory
review and removal path. Browser assets must be local and pinned; HTMX, if chosen,
requires a separate dependency decision consistent with that ports constraint.

Prefer meaningful test-first behavior changes and reproduce defects before fixing
them, or record a justified alternative. Prose-only changes use source/link/policy
and independent reader review. Keep instructions clear and STE-informed without
claiming ASD-STE100 compliance. Update affected docs and examples with behavior.

Run applicable [checks](TESTING.md), inspect the complete diff, and use a signed
Conventional Commit with a genuine author DCO trailer (`git commit -S -s`). Reuse
only the already authorized signing identity. A failure to sign is a blocker to
the signed commit, not permission to reconfigure security. PR merges must
recheck current source/base/tree, review and all applicable gates, preserve exact
canonical author/signoff and signature, and inspect the canonical readback. No
automatic merge is enabled. No publication is part of contribution permission.
