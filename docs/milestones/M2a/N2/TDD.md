# Independent behavior specification

The old N1 source must fail the regressions for queued RAMDISK writes and the
exiting-child cleanup path. New tests drive real corrected code with independent
event traces, not a parallel copy of its implementation.

- Actual image inventory contains each RAMDISK executable; actual stripped-shell
  tables contain required builtins and exclude printf. Source-phase audit rejects
  installed-only utilities in RAMDISK regardless of the Mac shell's own builtins.
- RAMDISK write success requires both exact file hashes and a context-bound marker.
  Missing utility, redirection-created empty file, write/move/readback failure or
  preexisting one-shot staging stops without a success marker or reboot.
- Serial replay requires the precise prompt sequence and set selection, one action
  per fresh prompt, complete context-bound receipt and separately gated reboot.
  Unknown prompt, queued/multiple actions, echoed/premature/duplicate markers,
  wrong disk/sets/context, RAMDISK instead of GENERIC and timeout fail closed.
- Live child to zombie with command gone to parent-reaped absence completes;
  watcher-only zombie observation never signals that identity or claims group
  absence. Surviving group descendants drain even after leader exit.
- Birth/PGID/live-command mismatch and ps errors refuse signals. Empty-success
  output is not silently process absence. TERM/KILL progression and concurrent
  process disappearance preserve scoped ownership and fresh absence checks.
- Every cleanup step runs despite earlier failures; primary plus cleanup errors
  reach the retained result. No normal result is fabricated on incomplete cleanup.
- Guardian replay enforces cancel -> exact coordinator quiescence -> handle/group
  observation -> owned deletion. Lost supervisor invokes recovery; unknown identity,
  open handles or failed observation prevents deletion; expired time alone never
  frees resources. Atomic-write and cleanup-lock errors do not skip finalization.

Record exact tested source hashes, command/profile/environment, red failures,
green results, review fixes and verified cleanup. No native/product pass follows
from replay, inventory inspection, source review or successful parser checks.
