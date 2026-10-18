# Pinned suite adoption

Canonical repository: https://github.com/gonz0w/suite-standards.
Local source: `~/DEV/Suite-Standards`.
Current integration main was resolved by authenticated read-only GET on 2026-10-18
to **331e2c22027b3da414b7abfa9d2f4ef08925b883**. That object was already available locally; no fetch, checkout,
branch change or edit of the standards repository was needed. Its active research
branch was left untouched. Current here means at that observation, not a moving
promise. Adopted file paths and SHA256 are in [adoption.json](../standards/adoption.json).

Adoption is advisory `console-advisory` plus shared documentation/trust conventions:
separate repositories, signed Conventional Commits/DCO, requirement/design/test
traceability, exact evidence identities, least-privilege qualified worker boundary,
capacity coordination, no false beta claims and BSD Classic/no-JS direction.
Read the pin's README and implementation plan; they describe suite work owned by
another task, not permission for Vectivium to execute that work. Current source,
private publication, own-repository PR/eligible-merge and exhausted native-run
authority are recorded in [AUTHORITY](AUTHORITY.md). Standards adoption alone
grants no new payload, runtime, security, deployment or public-release effect.

Only the token JSON and its complete upstream license are copied. Other adopted
files are referenced and hashed, not copied or executed. `make standards-check`
reads those exact Git blobs offline. `make verify` validates the local token hash
and document structure. Neither fetches a branch or proves implementation/runtime
conformance. Hashes are advisory drift detection, not independent attestation.

Recorded exceptions defer remote trackers, public release, original-material license choice and
all worker/runtime adoption to their authorized gates. Review by the manifest date
or earlier at M1 entry. Pin updates are small reviewed changes on natural work
boundaries, with fresh hashes and impacted evidence invalidated. Do not update the
pin automatically or alter a shared standards checkout as consumer housekeeping.
Future authorized squash merges follow the pin's canonical-message/source/DCO
and readback conventions, with actual current tests/reviews and no automatic
merge eligibility inferred from tooling.
