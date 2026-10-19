# D1 correction behavioral tests

Use the existing deny-network offline mock envelope, unchanged 300-second wall,
240-second work, 90 CPU seconds/process, fd64, 8 MiB/file, 64 MiB aggregate bound.
No native or product execution. Keep failure receipts and exact tested hashes.

| ID | Oracle |
| --- | --- |
| DC-01 | Exact captured mount with norrip verifies; reordered and documented filesystem flag variants preserve readonly invariants. |
| DC-02 | Well-formed unknown flags remain inconclusive while independent optional records continue; unknown text never replaces read-only. |
| DC-03 | Wrong device/path/type, missing read-only/local, conflicting modes, malformed/duplicate flags or mounts reject dependent reads. |
| DC-04 | Missing kernel/optional files and unsafe optional parent paths do not suppress unrelated observations or follow aliases. |
| DC-05 | Exact failed transcript remains failed, retains valid bounded preflight/mount records, and never becomes collection/product acceptance. |
| DC-06 | Partial, malformed or duplicate blocks cannot erase other independently valid records or yield complete transport. |
| DC-07 | Existing source/closure, serial stop/drain, ownership, cleanup and bounds regressions still pass. |

Literal captured v1 output and constructed variants are labeled separately. Mac
shell mocks test source logic, not the OpenBSD SMALL shell or bootability.
