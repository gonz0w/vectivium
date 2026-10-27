# Verification and execution contracts

These local clauses were extracted from [PROJECT.md](../../PROJECT.md) without changing their
requirements. Source identity is the consumer revision containing this extraction.
Command paths and literal configuration paths remain relative to the repository root.
Selected applicability is recorded only in root `policy.toml`; linked contracts retain
their existing scope. The owner changes required policy through the existing process.

## Verification and documentation

[TESTING](../../TESTING.md) owns commands, execution boundaries and milestone gates.
On an admitted appropriate BSD executor, document changes require the existing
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
