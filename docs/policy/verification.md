# Verification and execution contracts

These local clauses were extracted from [PROJECT.md](../../PROJECT.md) without changing their
requirements. Source identity is the consumer revision containing this extraction.
Command paths and literal configuration paths remain relative to the repository root.
Selected applicability is recorded only in root `policy.toml`; linked contracts retain
their existing scope. The owner changes required policy through the existing process.

## Verification and documentation

[TESTING](../../TESTING.md) owns commands, execution boundaries and milestone gates.
Under the [host and target policy](#portable-checks-and-target-verification), document changes require the existing
`make verify`, `make standards-check` and
`git diff --check` from the repository root. Check imported source, complete
inventory and links as described in [method maintenance](documentation.md#method-maintenance). These checks are not native acceptance.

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
[documentation reference](../../.agent-temper/docs/reference/documentation.md).

## Current execution boundary

Follow the [portable-check and target policy](#portable-checks-and-target-verification).

## Portable checks and target verification

On 2026-10-31, Cam approved the lasting host-policy replacement in
[issue 41](https://github.com/gonz0w/vectivium/issues/41), coordinated by
[Temper 38](https://github.com/gonz0w/agent-temper/issues/38). This replaces the
previous blanket BSD-only restriction for portable documentation, metadata and
source checks. It does not renew any expired adoption exception.

These portable checks may run on a permitted development host after inspection
of their exact commands, dependencies and effects. Existing trust, isolation,
resource and action limits still apply. OS-dependent behavior and integration
checks run on the affected component's declared target OS. Release qualification
follows the declared support matrix. Documentation-only changes do not by
themselves require native product qualification.

Mixed entry points retain every restriction of the checks they invoke. A command
name, file type or implementation language does not make a check portable.
Preserve required current CI, hooks and executable selectors; this decision does
not implement a narrower selector or turn an unavailable gate into a pass.
Record applicability, exact source, host/tool versions, results, skips and limits.
Portable evidence cannot substitute for target-native evidence. Product support,
worker admission, VM/service operations, credentials, signing, security settings,
release and deployment retain their existing boundaries.

For unchanged offline document consistency and immutable source comparison,
`make verify`, `make standards-check` and `git diff --check` are portable checks.
The standards command reads pinned Git blobs; it does not execute another
repository's scripts. OpenBSD product/native gates remain separate. Prior
fixture/runner authority remains exhausted.
