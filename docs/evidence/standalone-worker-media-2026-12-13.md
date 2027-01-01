# Worker installation and boot media, 2026-12-13

These observations support the [host handoff](../design/standalone-worker-qualification.md#before-provisioning).
Only public metadata was read. Neither image was acquired, authenticated
or booted. The byte counts below are HTTP Content-Length values. The
checksums are publisher claims. Neither proves which bytes will arrive.

## Host installation if needed

The candidate is [Debian 13.8](https://www.debian.org/releases/trixie/)
`debian-13.8.0-amd64-DVD-1.iso`, 3,964,551,168 bytes. The official
image URL redirected to [the Swedish mirror](https://saimei.ftp.acc.umu.se/debian-cd/13.8.0/amd64/iso-dvd/).
Its response to a separate HEAD request supplied the size.
The [versioned SHA512SUMS](https://cdimage.debian.org/debian-cd/13.8.0/amd64/iso-dvd/SHA512SUMS)
listed SHA512
`1f0d11daf546bf7e081fb2064aba1d8e3a6208a4ee71dcc4818c298beca23b63f852c4e48fb558702c6471521c3d72e0a84b83b6cf44eeda4e27498192cd9e43`.

Use the [first DVD](https://www.debian.org/releases/trixie/amd64/ch04s01.en.html)
as a candidate for disconnected setup. Before use, verify
`SHA512SUMS.sign` against an independently trusted [Debian CD signing
key](https://www.debian.org/CD/verify), then check the exact filename,
size and SHA512 on the acquired file and its transferred copy. Reject
unapproved redirects, changed versions, invalid signatures and mismatches.

The DVD alone cannot establish an up-to-date host. Resolve the specific
hardware's firmware, microcode, kernel, QEMU, guest firmware and all
dependencies and security updates outside the worker. Verify [Debian archive
authentication](https://manpages.debian.org/trixie/apt/apt-secure.8.en.html)
from current signed release metadata through the package indices to each
package digest. Record the exact set and review advisories. No trust bypass
or network fallback. Until this set and all copies are sized, the DVD byte
count alone cannot support an acquisition or provisioning request.

## First guest boot only

The candidate is OpenBSD 8.0 amd64 `cd80.iso`, 12,034,048 bytes.
Both [SHA256](https://cdn.openbsd.org/pub/OpenBSD/8.0/amd64/SHA256)
and the text of [SHA256.sig](https://cdn.openbsd.org/pub/OpenBSD/8.0/amd64/SHA256.sig)
listed SHA256
`f52aac4a19d1bb4a12712b4f169d0cfc41408a03f3a444d2e0e89886d2a2af51`.

The [earlier manifest check](../design/standalone-openbsd-validation.md#package-evidence-observed-on-2026-12-13)
did not authenticate an image. Before use, verify the signature with an
independently trusted `openbsd-80-base.pub` and compare the exact image
and transferred bytes against the signed manifest. Account for every copy
within the packet limits. This [boot image](https://www.openbsd.org/faq/faq4.html)
omits installation sets. Keep it distinct from `install80.iso` for later
installation work. The first trial stops at the installer prompt.
