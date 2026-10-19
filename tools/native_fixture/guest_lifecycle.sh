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

# Conservative observations in the sole disposable guest. Name matches never
# authorize signals: they can only refuse success/traffic or report uncertainty.
vx_daemon_snapshot() {
    VX_DAEMONS=$(ps -axo comm=) || return 1
    test -n "$VX_DAEMONS" && test ${#VX_DAEMONS} -le 65536 || return 1
}
vx_daemons_absent() {
    vx_daemon_snapshot || return 1
    printf '%s\n' "$VX_DAEMONS" | {
    while read -r VX_COMM VX_EXTRA; do
        case $VX_COMM in httpd|haproxy|*/httpd|*/haproxy) return 1;; esac
    done
    }
}
vx_guest_budget() {
    VX_USAGE=$(du -sk "$1") || return 1
    set -- $VX_USAGE
    case ${1-} in ''|*[!0-9]*) return 1;; esac
    test "$1" -le 131072 || return 1
    vx_daemon_snapshot || return 1
    printf '%s\n' "$VX_DAEMONS" | {
    VX_COUNT=0
    while read -r VX_COMM VX_EXTRA; do
        case $VX_COMM in httpd|haproxy|curl|openssl|vectivium|*/httpd|*/haproxy|*/curl|*/openssl|*/vectivium) VX_COUNT=$((VX_COUNT+1));; esac
    done
    test "$VX_COUNT" -le 16
    }
}
vx_proxy_ready() {
    VX_ATTEMPT=0
    while test "$VX_ATTEMPT" -lt 20; do
        kill -0 "$1" 2>/dev/null || return 1
        VX_SOCKETS=$(netstat -an -p tcp) || return 1
        test ${#VX_SOCKETS} -le 65536 || return 1
        if printf '%s\n' "$VX_SOCKETS" | grep -Eq '^tcp[46]?[[:space:]].*127[.]0[.]0[.]1[.]8443[[:space:]].*LISTEN[[:space:]]*$'; then return 0; fi
        sleep .1; VX_ATTEMPT=$((VX_ATTEMPT+1))
    done
    return 1
}

vx_native_readback() {
    uname -a > uname.log 2>&1 || return 1 # uname-readback
    syspatch -l > patches.log 2>&1 || return 1 # patch-readback
    pkg_info -q > packages.log 2>&1 || return 1 # package-readback
    haproxy -vv > haproxy-build.log 2>&1 || return 1 # haproxy-build-readback
    curl -V > curl-build.log 2>&1 || return 1 # curl-build-readback
    ldd /usr/local/sbin/haproxy > linkage.log 2>&1 || return 1 # linkage-readback
    ifconfig -a > interfaces.log 2>&1 || return 1 # interface-readback
    cat uname.log patches.log packages.log haproxy-build.log curl-build.log linkage.log interfaces.log > readback.txt || return 1 # readback-compose
    grep -Eq '(^|[[:space:]])[+]OPENSSL([[:space:]]|$)' haproxy-build.log || return 1 # haproxy-openssl-feature
    grep -Eq '(^|[[:space:]])[+]PCRE2([[:space:]]|$)' haproxy-build.log || return 1 # haproxy-pcre-feature
    grep -Eq 'libssl[.]so[.]' linkage.log && grep -Eq 'libcrypto[.]so[.]' linkage.log || return 1 # native-tls-linkage
    vx_daemons_absent || return 1 # preexisting-daemon
}

vx_proxy_absent() {
    vx_daemon_snapshot || return 1
    printf '%s\n' "$VX_DAEMONS" | {
    while read -r VX_COMM VX_EXTRA; do
        case $VX_COMM in haproxy|*/haproxy) return 1;; esac
    done
    }
}
vx_listeners_absent() {
    VX_SOCKETS=$(netstat -an -p tcp) || return 1
    test ${#VX_SOCKETS} -le 65536 || return 1
    printf '%s\n' "$VX_SOCKETS" > "$P/final-sockets.log" || return 1
    VX_STATUS=0
    printf '%s\n' "$VX_SOCKETS" | grep -E '[.](8443|8444)[[:space:]].*LISTEN' >/dev/null || VX_STATUS=$?
    test "$VX_STATUS" = 1
}
