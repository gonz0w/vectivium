//go:build openbsd && vectivium_standalone_source

// Go Authors BSD trampoline pattern; see LICENSE.x-sys.
#include "textflag.h"
TEXT peer_trampoline<>(SB),NOSPLIT,$0-0
	JMP standalone_getpeereid(SB)
GLOBL ·peerTrampoline(SB), RODATA, $8
DATA ·peerTrampoline(SB)/8, $peer_trampoline<>(SB)
TEXT accept_trampoline<>(SB),NOSPLIT,$0-0
	JMP standalone_accept4(SB)
GLOBL ·acceptTrampoline(SB), RODATA, $8
DATA ·acceptTrampoline(SB)/8, $accept_trampoline<>(SB)
TEXT audit_trampoline<>(SB),NOSPLIT,$0-0
	JMP standalone_sendsyslog(SB)
GLOBL ·auditTrampoline(SB), RODATA, $8
DATA ·auditTrampoline(SB)/8, $audit_trampoline<>(SB)
