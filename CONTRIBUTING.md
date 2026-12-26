# Contributing

Current execution boundary: follow [PROJECT.md](PROJECT.md#current-execution-boundary).
Run classified portable checks under the [portable-check and target policy](docs/policy/verification.md#portable-checks-and-target-verification);
OpenBSD product/native checks retain their target and action requirements.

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

## Verification efficiency

Apply the [Suite verification profile](https://github.com/gonz0w/suite-standards/blob/90660522fc0bb07fb9ede04d999cae2527830541/docs/verification-efficiency.md)
to development here. Agent Temper owns workflow and evidence retention.
Time one already permitted `make verify` from the root when investigating cost.
Record revision, host, elapsed time, cache state and outcome in the PR.

Use the host Python interpreter selected by `PYTHON` for source checks.
`docs/source-pins.json` binds reviewed source references and `go.mod` sets
the Go language requirement. Neither authenticates the host toolchain.
Keep standalone operation independent. Before reusing connections compare
handshake counts and verify separation across TLS identity and destination
changes.

Use the stock host tools under local policy. This profile enables no new cross-checkout reuse.
Archive pins alone lack independent proof of the installed files. Reject
a changed executable or supporting file even with an unchanged marker.
Before reuse require a protected, independently verified tree or rebuild
privately from verified inputs. Keep writable state private. Defer shared
storage until ownership, byte limits, expiry and cleanup are defined.
For Go scans require the exact official snapshot retrieved or revalidated
within 24 hours and meeting stricter local event cutoffs. A local read
never extends freshness. Leave the gate unmet if freshness is unknown.

Use `make storage-git-check` for storage feedback and preserve `make verify`,
`make standards-check` and `git diff --check` for documentation.
Adopt no additional selector. Unknown scope, policy or dependency changes
require the full applicable gates. A hold leaves the gate outstanding.
Check available host capacity before heavy work and wait if uncertain.
Keep the current implementation unless a like-for-like comparison shows
a useful gain with unchanged behavior and a tested fallback.
