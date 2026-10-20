# Direct self-route source correction

The [SR-01–SR-06 design](self-routing.md) adds a canonical numeric endpoint
comparison before any candidate output. Actual compiler and CLI regressions
reject definite IPv4/IPv6 equality, including equivalent IPv6 spellings and a
later server/pool; different-address/port controls still render deterministically.
The real check/render dispatcher returns status 1, empty stdout and a bounded
diagnostic. This is RP-02/G02 source groundwork, not native qualification.

Base: e864e0765424389a196e3877c746733b208092d6, tree
d6bcbfc95635c29f77ce4764a39998e980ab52d5. The
[expected red receipt](self-routing-evidence/red/receipt.json) and
[green receipt](self-routing-evidence/green/receipt.json) bind source hashes,
commands, bounded logs and observations. Red failed the new compiler/CLI
requirements against unchanged compiler source. After the three-line fix,
all three Go package suites, vet and gofmt passed. No grammar change or new
fuzz campaign was needed. Offline foundation consistency and all 13 pinned
standards blob hashes also passed.

One foreground worker at a time used installed Go 1.27.0 darwin/arm64,
GOMAXPROCS=1, package parallelism 1, CGO disabled and local-only modules. A deny-default
temporary child sandbox allowed frozen read-only source and private HOME/tmp;
outside reads/writes, source writes and network canaries were refused.
No credentials were inherited. Limits were 270 seconds work / 300 total,
CPU 90/process, fd 128, CORE 0, 64 MiB/file, 8 MiB log and a sampled 512 MiB combined
HOME/tmp watchdog; RSS was observed, not hard memory isolation.

Both original born leaders stayed unreaped through the final group stop
attempt. Darwin refused that signal with EPERM when the observed original group
contained only its zombie leader; the receipt reports refusal, then the sole
actual consuming wait and empty terminal group. No signal followed consumption,
no lost wait occurred, and no cleanup error was reported. Source/frozen hashes
and the synthetic outside canary remained unchanged. All run/cache/temp evidence
is retained locally; no historical/native state was removed.

[Issue #13](https://github.com/gonz0w/vectivium/issues/13) remains open for the
product-validation gap. Installed OpenBSD boot, exact HAProxy admission and
H1/H2/TLS positive/negative delivery remain unrun. Required WAF still rejects;
no inspector contract changed. Wildcard/interface/NAT aliases, indirect cycles,
backend h2/gRPC and later lifecycle gates remain separate. G01–G12 remain not-run,
O01 stays optional/disabled and beta is not pledged. No native run, listener,
credential, deployment or renewed approval is supplied by this source result.
