# Security status

This is an unpublished planning foundation, with no security or runtime assurance.
The planned beta is not pledged. There is no approved public disclosure address
or external reporting workflow. Record findings locally for the owner; do not
send messages or create third-party issues.

Design boundaries include unprivileged Go management, a narrow typed local helper
protocol, protected persistent certificate state, strict upstream identity/trust,
bounded inputs and runtime operations, and fail-closed WAF attachment. Every
privileged operation needs authorization, ownership, timeout, audit and recovery
semantics before implementation. A local socket is not by itself authorization.

Never commit keys, ACME account credentials, private certificates, cookies,
provider tokens or sensitive captures. Future evidence uses synthetic names and
disposable credentials only in an approved isolated environment; redact secrets
without erasing failure context. Supply-chain and security review is required
for the exact selected OpenBSD package closure, Go toolchain/modules and local
browser assets before beta. No security scanner is installed by this foundation.
