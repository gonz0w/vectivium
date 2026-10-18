# Provenance and license records

No HAProxy binary/source, OpenBSD component, upstream patch, external Go module,
HTMX asset or private key is distributed by this foundation. Original docs and
the offline checker were authored for this task and remain a private foundation. There is no public license
grant for original material yet; see [LICENSE](../LICENSE). Intended open-source
release needs an owner license/publication decision after homelab validation.

| Material | Source / pin | License handling | State |
| --- | --- | --- | --- |
| BSD Classic JSON tokens | Suite Standards commit in [adoption](../standards/adoption.json), design/bsd-classic-v1.json | Copied unchanged; full BSD-3-Clause copyright/notice/disclaimer in [retained license](../LICENSES/Suite-Standards-BSD-3-Clause.txt) | Only third-party product file copied |
| HAProxy research | Exact upstream/ports pins in [source records](source-pins.json) | GPLv2 core per port; upstream LICENSE describes LGPL headers, per-file exceptions and OpenSSL exemption; preserve exact notices/source obligations for any future redistribution | Reference only; exact package audit pending |
| OpenBSD base tools/LibreSSL | Matching release source and per-file licenses to be pinned at M1 | Preserve original notices; do not label all base files under one blanket license | Not bundled; release undecided |
| PCRE2 and any socat/transitive ports closure | Exact chosen package metadata and source checksums required at M1 | Capture each package/file license and source obligations independently; no inherited license assumption from HAProxy | Not selected or installed |
| Go management toolchain/modules | Official ports toolchain choice and immutable module closure at design entry | Prefer standard library; record source/license/advisory/removal path for each additional dependency | No runtime code/module declaration yet |
| Future pledge patches | Separate authorized reusable repo and exact upstream/ports bases | Preserve affected upstream licenses/style; reproducible patches/build/test receipts, no upstream submission | Post-beta only, not created |

At M1 extend this record into an exact dependency/SBOM ledger with version,
architecture, channel, origin URL, checksums, build/patch flags, license files,
security advisory date/result and distribution obligations. At release review the
actual payload, not just package labels. A separate Go management process does
not erase HAProxy's own distribution obligations. Do not relicense copied code.


M2a adds original stdlib-only Go model/CLI code and shell fixture oracles with
portable fake-client regressions. No third-party module, runtime package, binary
or source archive is added. Short curl diagnostic classes are referenced to the
official 8.19.0 backend in tests/native/README.md; no upstream implementation is
copied. Existing original-material license status and upstream notices remain.
