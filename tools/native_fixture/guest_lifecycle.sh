# Installed OpenBSD ksh only. No RAMDISK use; no command-name-only signaling.
process_field() {
    typeset value
    value=$(ps -p "$1" -o "$2=") || return 1
    test -n "$value" && test ${#value} -le 256 || return 1
    printf '%s\n' "$value" | sed 's/^[[:space:]]*//;s/[[:space:]]*$//'
}
birth() { process_field "$1" lstart; }
comm() { process_field "$1" comm; }
state() { process_field "$1" stat; }
capture_owner() {
    typeset pid=$1 expected=$2 n=0 first now actual status
    first=$(birth "$pid") || return 1
    test -n "$first" || return 1
    while test "$n" -lt 20; do
        now=$(birth "$pid") || return 1
        actual=$(comm "$pid") || return 1
        status=$(state "$pid") || return 1
        test "$now" = "$first" && test -n "$status" || return 1
        case $status in Z*) wait "$pid" 2>/dev/null || true; return 1;; esac
        if test "$actual" = "$expected"; then
            OWNER_BIRTH=$first;OWNER_COMM=$actual;return 0
        fi
        sleep .1;n=$((n+1))
    done
    return 1
}
owned_stop() {
    typeset pid=$1 expected_birth=$2 expected_comm=$3 n=0 status now actual
    test -n "$pid" || return 0
    while test "$n" -le 40; do
        if ! kill -0 "$pid" 2>/dev/null; then wait "$pid" 2>/dev/null || true; return 0; fi
        test -n "$expected_birth" && test -n "$expected_comm" || return 1
        status=$(state "$pid") || return 1
        test -n "$status" || return 1
        case $status in
        Z*)
            # OpenBSD clears p_uvalid for zombies; ps lstart is then "-".
            # Only shell-owned recorded $! PIDs reach here. Never signal a Z;
            # wait cannot reap another parent's child. Reused PID still present
            # after wait is an unresolved failure, never successful cleanup.
            wait "$pid" 2>/dev/null || true
            ! kill -0 "$pid" 2>/dev/null; return $?;;
        esac
        now=$(birth "$pid") || return 1
        test "$now" = "$expected_birth" || return 1
        actual=$(comm "$pid") || return 1
        test "$actual" = "$expected_comm" || return 1
        if test "$n" = 0; then kill "$pid" || return 1; fi
        if test "$n" = 20; then kill -KILL "$pid" || return 1; fi
        sleep .1;n=$((n+1))
    done
    return 1
}
