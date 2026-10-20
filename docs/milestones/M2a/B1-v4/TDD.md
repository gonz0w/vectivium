# B1-v4 portable behavioral tests

Source-only tests replace every native/process effect with supplied synthetic
records and fakes. No test invokes a fixture entry, query adapter, native binary,
image or real credential. The [EDD](EDD.md) bounds replay and future packet gates.

| ID | Independent behavior/oracle |
| --- | --- |
| C1-01 | A leader exits while a fake descendant keeps a pipe open: time advances to the finite drain bound, closes both streams and consumes once without any group signal. |
| C1-02 | Gate/observer failure before G never releases the executor; EOF and all finalizers are attempted even when one close fails. |
| C1-03 | Each iteration checks original wall/work bounds after leader exit; no callback, return or finish renews time. |
| C1-04 | Wrong/consumed/lost born identity refuses every later PID signal. PID0/negative/bool/mismatch is rejected before any OS operation. |
| C1-05 | Actual wait consumption latches before decode failure; the original status cannot be reaped or signalled again. |
| C1-06 | Interrupted nonreaping wait is retried; ECHILD/wrong wait identity becomes irrecoverable uncertainty. |
| C1-07 | TERM then at most one KILL targets only the born direct PID; inherited descendants receive no inferred group signal. |
| C1-08 | Output cap, stream/read/selector failure and deadline cause bounded independent stop/close/reap attempts with the primary error retained. |
| C1-09 | Refused signal is accepted only with still-owned nonreaping zombie evidence, never a live/unknown process. |
| C1-10 | Fully observed read-only query nonzero status remains available for caller classification; timeout/custody/partial stream cannot become success. |
| O1-01 | A late alias of an exited, previously positively observed exact triple inherits only that incarnation's history. |
| O1-02 | PID reuse, changed PGID, multiple births/PGIDs, rebound aliases and malformed/duplicate snapshots cannot inherit positive history. |
| O1-03 | Atomic guardian `.ready` records supply both births/actual group/session/TERM-ignore; missing or conflicting producer evidence withholds admission. |
| O1-04 | Typed lsof raw fields/status/stderr/process-before/after are retained; empty names or missing identity never prove full handle absence. |
| O1-05 | Native success markers alone cannot prove coordinator/group/handle/path cleanup. Unrelated VM incarnation changes and unavailable observations are reported. |
| O1-06 | Prelaunch requires exact input/staging/ELF/build metadata and strict complete ISO-PAX content/type/mode inventory; links, aliases, overrides, truncation and extras fail. |
| O1-07 | Consumed authority/changed source/tool/recipe, stale gate/observer, output/retention cap or expired original deadline withholds new work. |
| O1-08 | Baseline retains and refuses terminal visibility uncertainty from a fully typed PIPE or scanner/new PID absent in before/after snapshots, before any native preparation. No opaque type is inferred harmless. |
| P1-01 | Final packet covers every current executable/helper/import/recipe and exact seven public package files, with fresh paths and no placeholder source/artifact/approval hash. |

Retain initial failures and corrected replay receipts. AST/hash/document checks
are static evidence; mocked replay is portable behavior evidence; neither proves
OpenBSD boot, package, H1/H2/TLS, native teardown or human approval. Final packet
acceptance and new exact native assent remain separate gates.
