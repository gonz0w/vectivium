# Vectivium as a third-party Bootweave consumer

Owner: #22/#29 and Bootweave #100, existing PR27 batch. Bootweave is optional
installer tooling, not a Vectivium runtime or suite dependency. The same standalone
package is used; Aegvium remains an explicitly optional integration. Bootweave owns
its generic stock-site/package-entry-v1 validation; this directory owns the Vect
mapping. No Vect command, role, credential policy or path belongs in Bootweave.

`profile.py:site_configuration(architecture, package_name, supervisor_sha256)`
returns generic configuration for the exact supplied built package/helper digest.
Pass it to Bootweave's build-host `site_set(packages, expected, authority,
**configuration)` with exact authenticated local package bytes and separately
admitted OpenBSD/consumer trust. Importing this pure module does not import
Bootweave, run commands or read credentials. Native package construction and full
recursive closure/authentication are still unqualified; no ready ISO is supplied.

The consumer entry is the product's existing fixed supervisor `prepare-appliance`.
It initializes only fresh protected state, requires exact per-instance model,
frontend/backend trust and certificate material, validates/stages the immutable
selection, enables/readbacks future startup and returns stopped. Existing/partial
state or missing material refuses without ownership repair or automatic retry.
The product-owned source in `internal/standalone` owns all these effects; generic
installer configuration cannot recreate its process/target authority. The entry
still refuses operational execution, as does Bootweave's installed source entry.

Site preparation must separately deliver protected input configuration/network,
domain/backend settings, explicit CA/certificate/private-key material and any
selected maintenance policy. No credentials or network defaults are embedded in
the public configuration or logs. Setup is installation-privileged code requiring
review and exact execution authority; a digest is not permission or authenticity.
Explicit HTTP-01 policy may instead select deferred first-boot acquisition:
preparation records the exact model/trust/backend inputs and future enablement
without CA contact or keys. The product boot owner performs acquisition and actual
validation before serving; changed/partial preparation refuses. The private update
owner now implements one authenticated new-helper attempt with STOP admission
drained across the old endpoint. These are product source flows, not installed or
native proof, and the generic mapping itself grants no execution authority. Actual install/boot/start/use/
restart, TLS/routing/protection, resource/retirement and supported target acceptance
remain #22/#26/#29. No native action, service, credential, listener or install ran.
