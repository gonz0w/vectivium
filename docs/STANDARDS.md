# Method and pinned Suite extensions

[PROJECT](../PROJECT.md) selects the pinned [Agent Temper core](../.agent-temper/METHOD.md)
as the general engineering method. Existing Suite adoptions below retain their
scope; none is repinned or promoted from advisory by that selection.

## Original advisory Suite adoption

Canonical repository: https://github.com/gonz0w/suite-standards.
Local source: `~/DEV/Suite-Standards`.
Current integration main was resolved by authenticated read-only GET on 2026-10-18
to **331e2c22027b3da414b7abfa9d2f4ef08925b883**. That object was already available locally; no fetch, checkout,
branch change or edit of the standards repository was needed. Its active research
branch was left untouched. Current here means at that observation, not a moving
promise. Adopted file paths and SHA256 are in [adoption.json](../standards/adoption.json).

Adoption is advisory `console-advisory` plus shared documentation/trust conventions:
separate repositories, signed Conventional Commits/DCO, requirement/design/test
traceability, exact evidence identities, least-privilege qualified worker boundary,
capacity coordination, no false beta claims and BSD Classic/no-JS direction.
Read the pin's README and implementation plan; they describe suite work owned by
another task, not permission for Vectivium to execute that work. Current source,
private publication, own-repository PR/eligible-merge and exhausted native-run
authority are recorded in [AUTHORITY](AUTHORITY.md). Standards adoption alone
grants no new payload, runtime, security, deployment or public-release effect.

Only the token JSON and its complete upstream license are copied. Other adopted
files are referenced and hashed, not copied or executed. `make standards-check`
reads those exact Git blobs offline. `make verify` validates the local token hash
and document structure. Neither fetches a branch or proves implementation/runtime
conformance. Hashes are advisory drift detection, not independent attestation.

The original manifest records deferrals for remote trackers, public release,
original-material licensing and worker/runtime adoption. Remote issue/PR delivery
was subsequently authorized and adopted in [#28](https://github.com/gonz0w/vectivium/issues/28);
the dated manifest remains historical and unchanged. Other gates retain their
current scope in AUTHORITY and PROJECT. Review by the manifest date
or earlier at M1 entry. Pin updates are small reviewed changes on natural work
boundaries, with fresh hashes and impacted evidence invalidated. Do not update the
pin automatically or alter a shared standards checkout as consumer housekeeping.
Future authorized squash merges follow the pin's canonical-message/source/DCO
and readback conventions, with actual current tests/reviews and no automatic
merge eligibility inferred from tooling.

## Later scoped pointers

The [task packet](engineering/agent-tasks.md) is advisory at
`e9653b677a3b295d5a7c2d507f86cdc3805bd94e`; the [delivery agreement and rollout](engineering/backlog.md)
apply at `4aeb70ae4d7423c4ae7d52c025f94af4fb53ff22`. They are separate immutable
pointers, not replacements for the original manifest. The existing standards
check verifies only the manifest's 13 blobs; it does not verify these later files.

| Exact file | SHA256 |
| --- | --- |
| `e9653b67…:docs/task-packets.md` | `4e4d28690db66a925f0ac21b5f9aa1d95e209d76bff8eca935bb7f3aacde72c4` |
| `4aeb70ae…:docs/backlog-delivery.md` | `169518c0fd3ae3d65ec2c400b7431bcd1a7d047c9b74a2a4fce6acfa77c5604f` |
| `4aeb70ae…:docs/backlog-delivery-rollout.md` | `7bab27640b486fc4f69f3dd6661e052ba17683b58baa915598c1b2507eb48aa0` |

Canonical content is retained in the upstream Git history at those exact revisions.
Unlike the local Agent Temper bundle, these Suite pointers do not promise offline
availability: use network retrieval when the exact object is absent locally.
The task-packet and delivery revisions retain the same BSD-3-Clause terms as the
[complete Suite notice](../LICENSES/Suite-Standards-BSD-3-Clause.txt). Preserve that
notice and the central pointer instead of copying a competing delivery policy.

Verify those exact Git blobs or authenticated immutable-source responses when
updating or reviewing the pointers. Do not substitute a moving branch or silently
fetch/change a sibling checkout. If a required source is unavailable, pause work
that depends on interpreting it; do not infer its contents from a summary.
