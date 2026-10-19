# B1 source correction and offline evidence

Status: source-only continuation complete, pending final canonical/packet review.
No native execution, acquisition, cross-build, listener, real credential or native
artifact disposal occurred. G01–G12 remain pending; HTTP/3 is disabled/nonblocking.

## Corrected behavior

The finite executor uses a fresh B1 job and a trusted receipt with explicit
approved-at/not-after timestamps, maximum seven-day launch window, one attempt,
exact job/source commit/tree and complete immutable file bindings. Future/expired/
expanded windows, reused job roots, changed source or unsafe packet paths reject.
Recovery can verify the exact receipt after dispatch expiry without renewing work.
These checks do not authenticate or create human authority. The adopted policy
331e2c2 has no native approval TTL; its five-minute merge-message freshness rule
has a different scope. Seven days remains proposed until the human approves the
final packet; a shorter explicit interval also passes the fixed maximum.

The captured cd9660 norrip flag is accepted only for that filesystem, with local/
readonly/nonconflict and exact source/path/type still required. Before persistent
bootstrap writes, fixed installed ancestry/submounts and all three exact regular,
non-symlink public key records must pass. Failed key/hash producers cannot pass.
Native `_syspatch` file:// consumer access is required before patch application.

Every platform readback producer now has independent status/output; exact required
OpenSSL/PCRE2 features and native libssl/libcrypto linkage are checked. Readiness
requires actual loopback listener observation and a live recorded parent, within
twenty polls and the enclosing serial/work deadlines. Sampled guest checks cover
only the disclosed probe tree and selected daemon/client comm entries, not hard
whole-guest isolation. Padded names cannot hide a daemon. Surviving proxy entries
block phase replacement; any daemon/listener observation failure prevents passed
teardown. Name matches never authorize signals. Exact parent cleanup remains
birth/command-bound; unknown descendants cause failure and controlled guest halt,
not a claim that parent exit proved descendant absence.

Each negative TLS case now retains a fresh request nonce and bounded origin-log
window closed by a positive sentinel in the same config context. Forwarded nonce,
missing sentinel, truncated/missing evidence, failed netstat or grep error is
failure/inconclusive. A specific TLS alert alone is insufficient. Custody requires
all new readback, sentinel and origin-window artifacts. Observations describe the
bounded window, not every possible future asynchronous event.

## Verification

The [final2 receipt](evidence/offline-final2/receipt.json),
[log](evidence/offline-final2/tests.log) and
[profile](evidence/offline-final2/profile.sb) retain the exact deny-network Mac
snapshot. **60 tests passed**, 33.323s test/33.715s total, exit0, owned group absent,
no cleanup errors. The run tree was deliberately retained; portable group cleanup
is not native artifact disposal. No host security setting changed. Refusal canaries
covered source/outside writes, outside credential/user-file reads and network.
Bounds were300s total/240s work, CPU90s/process, fd64, file8MiB and sampled64MiB
aggregate. This is no hard host-memory/filesystem isolation guarantee.

Tests exercise real corrected shell/Python source with native/process interfaces
mocked. They replay the complete literal28069-byte D1v2 console, including its
27 records, and altered context/missing/duplicate/truncated framing controls.
They also cover native key/producer/ancestry refusals before writes, finite serial
boot/reboot receipts, strict readbacks, origin/sentinel/grep-error controls, resource
refusal and all existing custody/reaping/finalizer failures. Mocks establish no
OpenBSD output, bootability, package or TLS result.

The first b1-red label was an initial green source run with63 reported tests,
including six inadvertently imported duplicates. That naming is not red TDD
failure evidence; duplicates were removed. b1-final and b1-review each passed60
but predate the final key gate. Only final2 qualifies current runtime/test bytes.
Those earlier run records remain retained in the owning workspace. Final2 receipt
SHA256 is e73b6731ebd41b5abc87418483355c062d27da8d510e42c22d19ab6aacfd356f;
log SHA256 is e22fb307a11cd93793a26143e40e128e4a3ca3f6430f1d03b881735814388214.
The [current bindings](reviewed-sources.json) bind all24 fixture/source entries;
the README-only post-run clarification is separately checked, while all executable,
fixture and test bytes match final2. Historical N1/N2/N3/D1 evidence is unchanged.

A separate existing Go1.27.0 deny-network envelope passed all three Go package
suites (CLI, compiler and real shell-oracle regressions), vet and gofmt, with source/
outside/network refusal canaries, private caches and no remaining owned groups.
The unchanged parser was not fuzzed again. This does not qualify the future native
build/preparation or a secure shipping toolchain. Foundation consistency, all13
pinned standards blobs and authored whitespace checks also pass.

Independent agent review identified and verified fixes to observation status,
origin witnesses, resource/cleaner disclosures, mock quoting and fresh key gates.
It accepted source-only integration at final2's hashes; it is not human/native or
final packet approval. Canonical signed/DCO readback and a separately reviewed
whole immutable packet remain final coordinator gates. See [effects](EFFECTS.md)
for the active trusted-cleaner exception before deletion and independent post-return
absence requirements; no exact disposal is authorized now.
