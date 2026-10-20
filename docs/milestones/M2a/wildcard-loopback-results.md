# Wildcard-to-loopback source correction

The [WL-01–WL-06 requirements and Test Design](wildcard-loopback-self-routing.md)
refine issue [#13](https://github.com/gonz0w/vectivium/issues/13): a wildcard
frontend and same-family loopback backend on the same port now reject before
any candidate output. Numeric IPv4 127/8, IPv6 `::1`, expanded IPv6 spellings
and later server/pool entries are covered. Real `check` and `render` return
status 1, empty stdout and bounded diagnostics. Different-port, remote
same-port, concrete-distinct and cross-family model controls retain deterministic
output. Cross-family controls are source-policy admission only.

Base is `94ee46b3f63df88bf781425a1e2bfb0cd15213f3`. The product change retains
validated `netip.AddrPort` values through comparison, preserves exact equality
refusal and canonical rendering, and adds only the four-predicate wildcard
loopback check. No parser grammar, schema, dependency or runtime effect changes.
The two new test files were authored independently before candidate execution;
[red dispatch review](wildcard-loopback-evidence/vectivium-wildcard-independent-red-review.json)
and [implementation/green review](wildcard-loopback-evidence/vectivium-wildcard-independent-green-dispatch-review.json)
retain their exact identities and expectations.

The [expected red](wildcard-loopback-evidence/red/receipt.json) failed on the
unchanged product: five compiler cases plus four `check` and four `render`
cases falsely succeeded. After the minimal fix, the
[first green](wildcard-loopback-evidence/green-limit-refusal/receipt.json) passed
all three package suites and vet but failed before fuzz mutation: its 64 MiB
per-file limit blocked Go's shared-memory scratch file. Formatting was not
reached. This failed attempt is retained, not counted as a passing gate.

Pinned Go 1.27.0 `internal/fuzz/worker.go` reserves `100 << 20` bytes; its
`sharedMemHeader` in `mem.go` is 40 bytes with the ARM64 gc layout. Independent
[retry review](wildcard-loopback-evidence/vectivium-wildcard-independent-r2-dispatch-review.json)
confirmed the new helper differs only by a fresh owned job name and the precise
104,857,640-byte child per-file limit. All other limits, source oracles, worker,
profile and refusal canaries remained unchanged.

The [complete green](wildcard-loopback-evidence/green/receipt.json), independently
[verified against frozen files and every log](wildcard-loopback-evidence/vectivium-wildcard-independent-r2-results-review.json), passed the
three Go package suites, vet, gofmt and the existing three-second single-worker
`FuzzCompile` baseline: 95,842 executions, no failing input. It took 56.37 seconds;
source/frozen hashes and the outside canary remained unchanged. The recorded
peak child RSS was 291,061,760 bytes, an observation rather than a hard memory
limit. Installed Go 1.27.0, CGO0, local modules, GOMAXPROCS1 and package parallelism1
were fixed. Deny-default child sandbox canaries refused outside reads/writes,
source writes and network before candidate execution. No credentials were inherited.

Work/total bounds were 270/300 seconds, CPU90 per process, fd128, CORE0,
8 MiB log and sampled 512 MiB combined HOME/tmp, with the precise per-file
correction above. Original born leaders remained unreaped until their final
owned-group stop attempts. Darwin refused the signal with EPERM while only the
zombie leader was observed; each receipt records that refusal, then the actual
consuming wait and empty terminal group. No lost waits, post-consumption signals
or cleanup errors occurred. All local jobs/cache/temp and historical evidence
remain retained. This is a finite portable check, not suite-worker qualification.

[Document checks](wildcard-loopback-evidence/document-check/receipt.json) passed
foundation consistency and all 13 immutable standards blobs using the exact
substantive `tools/verify.py` commands. The initial `make verify` itself passed,
but its wrapper rejected nonempty Apple developer-tool-discovery warnings on
stderr; that observation is retained. Direct bounded Python invocation bypassed
the make shim and passed with empty stderr. No product/native command was run.

Receipts bind the precise pre-evidence source snapshots they checked. Newly
retained evidence and this results text were added afterward; product/test bytes
remain unchanged. Final exact-head source binding and independent review belong
to the PR merge record. No earlier receipt claims to hash its own later copy.

Issue #13 remains open: installed OpenBSD boot, exact HAProxy admission and
H1/H2/TLS positive/negative delivery still need fresh approved native evidence.
Required-WAF routes still reject, M2-H1/1 stays selected, proposed pairing bytes
are not runtime adoption, and Aegvium's validation pause is unchanged. Other
wildcard/interface/NAT aliases, dual-stack behavior and indirect loops remain
separate admission/native questions. G01–G12 remain not-run; O01 is optional and
disabled; beta is not pledged. This source result supplies no guest, listener,
credential, deployment, inspector integration or renewed native approval.
