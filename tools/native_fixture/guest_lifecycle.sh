# Installed OpenBSD ksh only. No RAMDISK use; no command-name-only signaling.
birth() { ps -p "$1" -o lstart= | sed 's/^[[:space:]]*//;s/[[:space:]]*$//'; }
comm() { ps -p "$1" -o comm= | sed 's/^[[:space:]]*//;s/[[:space:]]*$//'; }
state() { ps -p "$1" -o stat= | sed 's/^[[:space:]]*//;s/[[:space:]]*$//'; }
capture_owner() {
    typeset pid=$1 expected=$2 n=0 first now actual status
    first=$(birth "$pid")
    test -n "$first" || return 1
    while test "$n" -lt 20; do
        now=$(birth "$pid");actual=$(comm "$pid");status=$(state "$pid")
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
        now=$(birth "$pid");status=$(state "$pid")
        test "$now" = "$expected_birth" && test -n "$status" || return 1
        case $status in
        Z*)
            wait "$pid" 2>/dev/null || true
            ! kill -0 "$pid" 2>/dev/null; return $?;;
        esac
        actual=$(comm "$pid")
        test "$actual" = "$expected_comm" || return 1
        if test "$n" = 0; then kill "$pid" || return 1; fi
        if test "$n" = 20; then kill -KILL "$pid" || return 1; fi
        sleep .1;n=$((n+1))
    done
    return 1
}
