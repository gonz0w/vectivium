# M1a independent behavioral expectations

These expectations precede VM execution. Actual results must be recorded separately.
No product gate can pass from this design or a syntax/build/config check.

| Case | Observable oracle |
| --- | --- |
| Host owner mismatch | Wrong birth/marker refuses signaling; unrelated positive-control PID remains live |
| Host deadline/RSS | Guardian terminates exactly its owned tiny dummy; host observation verifies absence; no heavy memory stress |
| Input/provenance | Full exact image/patch hashes, package signatures and native package/loaded-library readback agree; discrepancy blocks traffic |
| HTTP/1.1 | curl explicitly reports 1.1 and independent HTTPD payload is correct |
| HTTP/2 | curl reports 2, HAProxy reports negotiated h2 and independent HTTPD payload is correct |
| Identity/trust | Wrong client-facing SAN or CA fails TLS; correct origin SAN/CA succeeds; wrong upstream identity/CA yields fail-closed delivery |
| Route/health | Unknown host is denied; stopped origin yields 503, restored origin yields witnessed payload |
| Rotation/reload | In-flight 64 KiB bounded h2 transfer completes; observed peer certificate serial becomes the staged serial |
| Invalid/recovery | Invalid candidate fails validation while admitted service remains usable; restored known-good config/cert has expected peer serial |
| mTLS | No or wrong client certificate fails; correct synthetic client certificate succeeds |
| Cleanup | Recorded worker/listener/capture ownership reconciles, host separately observes owned VM/process/handle absence and original unrelated VMs remain |

Do not convert unknown/skipped/interrupted cases into pass. Independent upstream
h2/gRPC interoperability, WebSocket, expired-certificate specifics, upstream mTLS,
full control-plane persistence/crash journal, real ACME, WAF/PF/DNS/UI, performance,
AMD64 and current-version security acceptance remain outside this first slice.
No HTTP/3 test or extra runtime dependency is implied. Keep all failures and at
most diagnose reversible setup issues within the single approved fixture/budget;
no new guest, retry loop, accelerator fallback or extension is authorized.
