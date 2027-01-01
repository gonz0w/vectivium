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
TEXT passwd_trampoline<>(SB),NOSPLIT,$0-0
	JMP standalone_getpwnam_r(SB)
GLOBL ·passwdTrampoline(SB), RODATA, $8
DATA ·passwdTrampoline(SB)/8, $passwd_trampoline<>(SB)
TEXT group_trampoline<>(SB),NOSPLIT,$0-0
	JMP standalone_getgrnam_r(SB)
GLOBL ·groupTrampoline(SB), RODATA, $8
DATA ·groupTrampoline(SB)/8, $group_trampoline<>(SB)
