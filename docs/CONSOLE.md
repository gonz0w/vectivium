# BSD Classic console direction

Adopt the pinned [suite tokens](../design/bsd-classic-v1.json) as advisory visual
inputs. Original suite values are retained with [their license](../LICENSES/Suite-Standards-BSD-3-Clause.txt);
no FreeBSD website art/logo is copied. This is direction, not a built or accepted UI.

Use warm red accents, neutral surfaces, fine rules, restrained 3px corners, readable
system sans-serif and monospace technical values. Support light/dark, visible
focus, reduced motion, color plus text labels and accessible error associations.
Use server-rendered Go HTML with no-JS core actions; local pinned HTMX may enhance
later only if its dependency decision satisfies the official-ports runtime rule.
Do not add an SPA, UI kit, animation engine or runtime CDN.

Navigation: Overview, Routes, TLS and Certificates, Backend Pools, Attachments,
Operations/Recovery and Evidence. Route forms show names/path/pool/WAF requirement
and validation errors. TLS views show identity, issuer, expiry, renewal and backup
state without private key material. Operations show desired/staged/observed
generation, per-component apply status, drain progress, recovery and exact failure.

Metrics expose selected engine counters with scope, units, freshness, coverage,
gaps and exact-value tables. An unavailable counter is unknown rather than zero.
Protocol labels distinguish required h1.1/h2 frontend and h2/h1 backend. Show
optional HTTP/3 as disabled/unqualified by default; do not mark baseline health
degraded merely because it is unavailable. Only show observed h3/UDP after an
explicit qualified opt-in. Do not
use an enabled toggle or green badge as proof of protocol negotiation or WAF
inspection. Keyboard, assistive technology and no-JS task evidence are G08 gates.
