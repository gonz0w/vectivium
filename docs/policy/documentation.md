# Documentation and method maintenance

These local clauses were extracted from [PROJECT.md](../../PROJECT.md) without changing their
requirements. Source identity is the consumer revision containing this extraction.
Command paths and literal configuration paths remain relative to the repository root.
Selected applicability is recorded only in root `policy.toml`; linked contracts retain
their existing scope. The owner changes required policy through the existing process.

## Method maintenance

Keep local rules outside `.agent-temper`. Check its nine upstream files against
the recorded Git revision and SHA256 manifest; reject unexpected files and symlinks.
The only additional bundle files are SOURCE.md and SHA256SUMS. From that directory,
`shasum -a 256 -c SHA256SUMS` checks listed bytes but not inventory/provenance.
The existing document checker includes the bundle; check heading anchors separately.

Updates need a bounded issue, immutable source comparison, compatibility review,
required checks and separate review. Recheck a representative issue from selection
through completion. Classify adoption findings using the
[extension rules](../../.agent-temper/docs/reference/extensions.md): core defect, useful
optional practice, local requirement or obsolete guidance. Keep the method small.
Any authorized public upstream proposal uses a sanitized example; private source
or evidence stays private. An upstream merge does not change this consumer's pin.
