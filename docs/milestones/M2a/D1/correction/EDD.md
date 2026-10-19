# D1 discovery interpretation correction

Source base: ac9c0fddd396170b60efec90e95d1a51398a286e. Scope is discovery only.
The observed v1 attempt is exhausted. No acquisition, VM, frozen-packet change,
full-fixture rewrite, product change or new runtime effect is authorized.

The captured payload mount succeeded. Its `norrip` flag was rejected by a closed
list that conflated filesystem interpretation with required safety invariants.
The collector then lost valid earlier structured records when a later parser failed.

Require exact unique device, target and filesystem, local mount, and positive
read-only/no conflicting writable mode for payload. Read-only observation of the
installed target does not require it to be writable. Recognize norrip only for
cd9660. Well-formed unknown flags retain an explicit inconclusive interpretation;
they never substitute for any required invariant or imply full acceptance.
Wrong identities/types/mode, duplicates and malformed records stop dependent reads.

Continue independent fixed public records after inconclusive flag interpretation
or missing installed shape. Reject symlink/non-directory parents before content
reads and report blocked optional records without following aliases. Preserve raw
bounded diagnostics and individually valid records even if another block fails.
Collection completeness, interpretation completeness and product acceptance are
separate fields. A complete diagnostic transport is never a bootstrap pass.

Retain original logs and receipts without rewriting the v1 outcome. Investigate
the installer warning using literal output and pinned official source; no claim
that a completion marker proves a bootable installation. No new native attempt
is part of this source correction.
