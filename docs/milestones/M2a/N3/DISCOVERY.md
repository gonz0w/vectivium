# Proposed finite setup discovery — not approved

The full fixture is not dispatch-ready. No new packet or approval is created by
this document. N2 v4's one-run approval was consumed. Native setup outputs below
cannot be inferred from the green offline replay.

## Smallest useful variant: stop in RAMDISK

Use one disposable OpenBSD 7.9 arm64 guest with the same exact installer/kernel,
base and man sets, plus a small public diagnostic payload and a disposable guest
installer/root password confined to the owned disk. Omit the Go build and
binary, seven packages, 34 patch archives, product listeners and TLS keys.

After installation, record the exact SMALL shell hash, bounded `ls -ln` device
metadata, mount command result, actual mount listing (maximum 4096 bytes), media
context and each strict mount decision. If included in the frozen request,
stage the exact service/installurl files, verify write/readback hashes and sync.
Stop without the first installed boot. No retries, repairs, alias fallback or
second launch are allowed.

This answers the observed mount/bootstrap gap with fewer effects. It cannot
establish persistence across reboot, installed keys, installed interfaces or
the patch consumer's access. No native product acceptance follows.

## Separate variant if installed-state discovery is selected

Choose this scope explicitly before freezing the packet; it is not an automatic
extension of the RAMDISK variant. Permit exactly one planned installed boot,
then capture the original #211 banner, root/media mount records, persistent
configuration readbacks, public key metadata/payloads, UID and no-NIC interface
output. Verify public payload modes and bounded read access as `_syspatch`, using
commands independently checked against the exact installed utilities and pinned
syspatch invocation. Stop before patching, packages or product cases.

The normal base first boot creates SSH/iked/isakmpd private host keys, even when
sshd is disabled. Disclose those keys and a disposable guest password; keep them
inside the owned guest disk and delete that disk. Export only public/bounded
diagnostics. This variant is needed to collect actual installed-key records and
post-reboot persistence; mock payload equality is insufficient.

## Proposed bounds and prerequisites

For either one chosen variant: one guest, 1 CPU, 1 GiB RAM, 8 GiB sparse disk,
1 GiB aggregate input/staging, 64 MiB evidence and 8 MiB serial. Proposed total
ceiling is 30 minutes including preparation and cleanup, with work stopped at
15 minutes. A 4 GiB RSS abort threshold remains a watchdog, not hard isolation.
Use installed host tools and exact official pinned installation objects. No
guest NIC, forwarding, shared folder, UDP, host changes or host software installation.

Before any approval request, implement a dedicated discovery entry that cannot
enter the full fixture's build/patch/package/product paths; audit its complete
command closure, failure diagnostics, replay and independent review. Freeze an
exact source/tool/input manifest and effect list. Observe fresh capacity and
unrelated fixture identities; preserve bounded early failure output and arrange
independent owned teardown. Any mismatch ends the single attempt without an
extension. Fresh human approval of that exact packet is then required.

Unknown full-fixture outputs still include `_syspatch` access after ISO creation,
fresh patch/package closure and reboot behavior, HAProxy/httpd process ownership,
native configuration syntax, log/query grammar, negative TLS metrics and all
delivery/reload/rotation/product oracles listed in [ASSUMPTIONS.md](ASSUMPTIONS.md).
