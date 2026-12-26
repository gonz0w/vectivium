# OpenBSD 8.0 amd64 package inspection, 2026-12-13

The [one-time approval](https://github.com/gonz0w/vectivium/issues/22#issuecomment-7680040241)
covered the three archives and limits in the [original plan](https://github.com/gonz0w/vectivium/blob/e6566b9a89355e518b6067f541ab7e41a0591c01/docs/design/standalone-openbsd-validation.md).
That permission is spent. No installation, target process, live service or VM ran.

## Results

Each SHA256 matched the [recorded release index](../design/standalone-openbsd-validation.md).
Each embedded Ed25519 signature verified against the package key on the
[8.0 release page](https://www.openbsd.org/80.html). A separately trusted key
and native package verification remain required. The decoded 42-byte
`openbsd-80-pkg.pub` record had SHA256
`ef163c82d1a64bb16b27a6f48674527876745d3e3ee8afd696c303cb41b079e7`.

| Archive | Bytes | Signed SHA512/256 blocks | Regular files including +DESC | Symlinks |
| --- | ---: | ---: | ---: | ---: |
| haproxy-3.2.25.tgz | 2,650,346 | 41 | 33 | 0 |
| pcre2-10.48.tgz | 1,527,523 | 24 | 130 | 0 |
| bzip2-1.0.8p0.tgz | 212,933 | 4 | 14 | 13 |

On Darwin arm64, Python 3.14.7 checked gzip signature framing, key IDs and
the signed block list. OpenSSL 4.1.0 `pkeyutl -verify -rawin` checked each
signed message. Changing one signature byte and one first-block byte failed
their respective checks in each archive. All compressed blocks (65,536 bytes
except the last) matched. The final packing-list comparison matched every
regular payload by name, size and SHA256, including +DESC. Each link matched
its listed sibling target. No link was followed or payload unpacked to disk.

All three +CONTENTS records specify amd64. HAProxy depends on devel/pcre2
and PCRE2 depends on archivers/bzip2. The recorded non-base defaults match
the exact archives above. bzip2 has no further package dependency. The
HAProxy list declares group and user `_haproxy` (604), home `/var/haproxy`,
shell `/sbin/nologin`, stock rc script and sample directories and configuration.
No @exec or @unexec entry appeared in these lists.

Static ELF64 little-endian x86-64 dynamic entries in `sbin/haproxy` require
`libssl.so.60.2`, `libcrypto.so.57.2`, `libz.so.7.2`, `libpcre2-8.so.0.9`,
`libpcre2-posix.so.1.0`, `libpthread.so.28.1` and `libc.so.104.0`.
The PCRE2 archive provides both named PCRE2 libraries. Its pcre2grep imports
`libbz2.so.10.4` supplied by bzip2. Its pcre2test also needs base curses and
readline. Actual loader behavior, base library availability and feature flags
remain unobserved.

HAProxy executable SHA256 was
`7f2547867a82cb3294cb489214a1d7ac77687b6b473797ec56c6c30d786ff60c`.
The archive records root:bin 0755. The [update asset check](../../internal/standalone/maintenance_source.go)
expects 0555 and its protected-file opener requires root:wheel. Check actual
installed ownership and mode before qualifying updates. Do not weaken the
check, infer installed metadata from the tar header or repair the package.

## Scope and interruptions

One HTTPS GET per archive with system curl 8.14.1, no redirects or download
retries. The first reader stopped at a second gzip member. A separate path
guard stopped at the declared absolute `/etc/rc.d/haproxy` member. The
corrected local analysis handled concatenated members and treated this sole
absolute name as metadata. A preliminary count excluded +DESC. The full
name-based comparison included it. A totals printer used digest values as
paths after all file comparisons passed. Totals were recomputed from the
retained metadata. No additional network acquisition or renewed budget.

The inspection used 4,390,802 downloaded bytes, 12,526,080 uncompressed
bytes for one full set and 32,476,672 cumulative uncompressed bytes across
all parsing passes. It finished within one minute of acquisition. Limits
were 16 MiB downloaded, 128 MiB expanded and ten minutes. Initial preflight
reported 707,263,082,496 bytes free. After inspection the output guard measured
4,501,504 allocated bytes and 704,512,000,000 free. Vectivium retains the
archives and inspection records under the exclusive 0700 directory
`.tools/pr27-openbsd80-amd64` with 0600 files outside Git. No disposal or
automatic reuse follows. License, advisory and private product trust review
remain open.
