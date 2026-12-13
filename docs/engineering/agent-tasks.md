# Agent task context for vectivium

Read [PROJECT](../../PROJECT.md), the selected issue/comments and the
[delivery index](backlog.md) first. The issue owns the packet, status and continuation;
this file is a durable path/command index, not a task ledger.

Use the [shared compact task packet](https://github.com/gonz0w/suite-standards/blob/e9653b677a3b295d5a7c2d507f86cdc3805bd94e/docs/task-packets.md)
from immutable Suite-Standards revision `e9653b677a3b295d5a7c2d507f86cdc3805bd94e`.
This advisory pointer leaves existing standards manifests/pins and stronger local
instructions, reviews and acceptance gates unchanged.

## Local path and command index

- Scope the packet to `docs/AUTHORITY.md`, `docs/ROADMAP.md`, `TESTING.md` and relevant `internal/` or milestone source. Read the applicable
  instructions and relevant design sections; do not load all sibling documentation.
- Run commands from this repository root using the pinned development tools.
  The authoritative foundation command is `make verify`; see `Makefile`,
  `README.md` and `CONTRIBUTING.md` for setup and required final checks.
- `make standards-check` reads the existing pinned standards adoption; obey `TESTING.md` for any separately scoped Go/offline replay.
- No new VM, image, listener or credential authority follows from a document check; retain all exhausted-attempt and native holds.

Naming a command does not authorize native effects, downloads, credentials or
retries. Record exact commands actually run, tested base/head/tree, outcomes and
remaining blocked/not-run gates. Keep dirty work, active owners and failed evidence
intact; a focused source check does not replace a required final gate.
