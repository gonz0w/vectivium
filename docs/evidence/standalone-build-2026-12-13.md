# Standalone build and runner assessment, 2026-12-13

**Portable builds reproduced. Native worker admission failed.** This review
supports [#22 I22.1 and #29 SU1](https://github.com/gonz0w/vectivium/issues/22#issuecomment-7680274450).
It does not establish package authenticity, installation or native behavior.

## Portable build comparison

Source `65ff544948db5db5debca0c80e5c1d6bf5368fd7`, tree
`f9fe1f0ab9c811101e6113efa6459c8eba571445`, PR base
`bb34ed529a9c1190349c892cb21004f359d59a47`. All four frozen copies of
`cmd`, `internal`, `go.mod` and `go.sum` matched the working source.
No Go files changed. The comparison exercised compile flags directly. It
did not run the native Makefile, package tools or generated executables.

Darwin 27.3 arm64, installed Go 1.27.0, driver SHA256
`71c4991041d8e44975c882e4f72005719c958013d3340dc665a3808b72ddf702`.
Each worker started with an empty inherited environment and explicit paths
under a new private job. The [deny-default profile](../milestones/M2a/wildcard-loopback-evidence/vectivium-wildcard-self-route-profile.sb.in)
and [canary](../milestones/M2a/wildcard-loopback-evidence/vectivium-wildcard-self-route-canary.go.in)
were instantiated with fresh paths. The canary confirmed denials of a read
and write outside the job, modification of source go.mod and a loopback
connection. The shell limited each process to 90 CPU seconds and 128 open
files, disabled core dumps and set a file-size limit of 190000 shell units.
There was no aggregate guest or host resource qualification.

The initial pair used different source paths and the original build flags.
Both binaries differed and contained their local source paths. The corrected
pair used separate source, home, Go module and build cache directories on the
same machine. Each used fresh copies of the [four pinned files](../../packaging/openbsd/xsys.SHA256).
The copies shared a sandbox scratch parent and toolchain. They do not provide
independent signer or hardware attestations.

To reproduce in an admitted portable boundary, use the [offline settings](../../TESTING.md#approved-m2a-source-only-regressions)
and pinned local Go. From each frozen source root, set `GOOS=openbsd`,
`GOARCH=amd64`, `GOAMD64=v1`, `GOMAXPROCS=1`, `GOVCS=off` and private
absolute paths for the caches and fresh outputs. Run the following without
starting either binary. Omit only `-trimpath` to reproduce the original case.

```sh
go mod verify
go build -p=1 -trimpath -mod=readonly -buildvcs=false -o "$CLI" ./cmd/vectivium
go build -p=1 -trimpath -mod=readonly -buildvcs=false -tags vectivium_standalone_source -o "$SUPERVISOR" ./cmd/vectivium-supervisor
go mod verify
```

| Artifact | Corrected bytes | SHA256, identical in both corrected builds |
| --- | ---: | --- |
| CLI | 4,438,021 | `31ab5aaf3356d2a82bf87efa7d2a7cf6c6888c6f3552ee0c8f7ac10d49db1460` |
| Supervisor | 4,656,875 | `92d9ba932b298a90ee5218153cadb243a9ae774e76d0377f571bc611bbebc441` |

Both byte comparisons passed and neither contained the job path.
`go version -m` reported the requested OS, architecture, amd64 v1, trimpath,
CGO disabled and the supervisor tag and x/sys v0.49.0 dependency.
The local go.sum entries matched the two hashes displayed by the
[public checksum lookup](https://sum.golang.org/lookup/golang.org/x/sys@v0.49.0)
at record 67460075. This was a text comparison without log inclusion proof.
Each single-byte mutation changed its expected file digest. In a separate
temporary module cache, changing one character in the ziphash made
`go mod verify` reject the module. No shared cache was changed.

The comparison used a development compiler. Neither these binary digests nor
the local cache checks authenticate the [proposed native build](../design/standalone-build-signing.md).

## Why the available runner cannot be admitted

- The private repository reported zero registered Actions runners and zero
  workflows. This says nothing about machines outside that repository.
  No dedicated amd64 host identity or current qualification receipt was supplied.
- The shared Mac had concurrent QEMU activity. An inventory cannot establish
  custody or retire previously untracked processes. No denied observer was
  retried. The shared environment remains excluded.
- All 20 historical source bindings still matched the [retained plan](../milestones/M2a/B1-retained/plan.json).
  Its [receipt writer](../../tools/b1_packet/common.py) unlinks an alias.
  The [old executor](../../tools/native_fixture/host.py) removes directories
  and the [terminal verifier](../../tools/b1_packet/terminal.py) requires
  removal. These are the frozen ARM64 paths. No part was launched or modified.

| Gate | Assessment for the selected amd64 worker |
| --- | --- |
| R1 | No end-to-end retained controller, independent exact-source review and admitted replay. The portable build sandbox does not perform guest lifecycle management. |
| R2 | No host-specific proof of independent custody, separation from the held work, capacity or enforced limits. A fresh machine needs its own evidence. |
| R3 | No fixed host, verified media and loader, measured input and output budget, current verifier, sealed commands or independently reviewed final packet. |
| R4 | No one-use acquisition, qualification or native effects approval. |

Hold the native path at the [qualification cases](../design/standalone-build-signing.md#qualification-cases-and-independent-observations).
The next input is a non-secret worker inventory and its owner. No signing
secret, login token or VM image belongs in the issue.
