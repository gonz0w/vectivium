# Shared future native-fixture oracles. No native execution is authorized by this file.
# Every function explicitly returns failure; correctness never relies on set -e.
vx_name() { case ${1-} in ''|*[!a-zA-Z0-9_]*) return 1;; *) return 0;; esac; }
vx_artifacts() (
    for vx_file in exit.code stderr metrics body headers context target arguments class; do
        test -f "$1/$vx_file" && test ! -L "$1/$vx_file" || return 1
    done
)

vx_capture() (
    vx_name "${1-}" || return 1
    vx_case=$1; shift
    test -n "${VX_CONTEXT-}" && test -n "${VX_TARGET-}" && test -d "${VX_EVIDENCE-}" || return 1
    vx_dir=$VX_EVIDENCE/$vx_case
    mkdir "$vx_dir" || return 1
    printf '%s\n' "$VX_CONTEXT" > "$vx_dir/context" || return 1
    printf '%s\n' "$VX_TARGET" > "$vx_dir/target" || return 1
    printf '%s\n' "$@" > "$vx_dir/arguments" || return 1
    printf '%s\n' unclassified > "$vx_dir/class" || return 1
    : > "$vx_dir/headers" && : > "$vx_dir/body" || return 1
    if curl --silent --show-error --noproxy '*' --connect-timeout 2 --max-time 5 \
        -D "$vx_dir/headers" -o "$vx_dir/body" -w '%{http_version} %{http_code}\n' "$@" \
        > "$vx_dir/metrics" 2> "$vx_dir/stderr"; then vx_rc=0; else vx_rc=$?; fi
    printf '%s\n' "$vx_rc" > "$vx_dir/exit.code" || return 1
)

vx_check_positive() (
    vx_dir=$1; vx_version=$2
    case $vx_version in 2) vx_alpn=h2;; 1.1) vx_alpn='http/1[.]1';; *) return 1;; esac
    vx_artifacts "$vx_dir" || return 1
    printf '0\n' > "$vx_dir/expected.exit" || return 1
    cmp -s "$vx_dir/expected.exit" "$vx_dir/exit.code" && test ! -s "$vx_dir/stderr" || return 1
    printf '%s 200\n' "$vx_version" > "$vx_dir/expected.metrics" || return 1
    cmp -s "$vx_dir/expected.metrics" "$vx_dir/metrics" || return 1
    printf 'VECTIVIUM_ORIGIN_OK\n' > "$vx_dir/expected.body" || return 1
    cmp -s "$vx_dir/expected.body" "$vx_dir/body" || return 1
    # Header value is exact (apart from field-name case/OWS), not a loose substring.
    tr -d '\r' < "$vx_dir/headers" | grep -Ei '^x-vectivium-alpn:' > "$vx_dir/alpn.headers" || return 1
    test "$(wc -l < "$vx_dir/alpn.headers" | tr -d ' ')" = 1 || return 1
    grep -Eiq "^x-vectivium-alpn:[[:blank:]]*$vx_alpn[[:blank:]]*$" "$vx_dir/alpn.headers" || return 1
)

vx_positive() (
    vx_case=$1; vx_version=$2; shift 2
    vx_capture "$vx_case" "$@" || return 1
    vx_dir=$VX_EVIDENCE/$vx_case
    if vx_check_positive "$vx_dir" "$vx_version"; then
        printf '%s\n' "positive:$vx_version" > "$vx_dir/class" || return 1
        printf 'PROBE_PASS %s\n' "$vx_case"
    else
        printf '%s\n' positive-mismatch > "$vx_dir/class"
        printf 'PROBE_FAIL %s positive-mismatch\n' "$vx_case"
        return 1
    fi
)

vx_negative() (
    vx_case=$1; vx_expected=$2; vx_control=$3; shift 3
    vx_capture "$vx_case" "$@" || return 1
    vx_dir=$VX_EVIDENCE/$vx_case
    if ! vx_artifacts "$vx_dir"; then
        printf 'PROBE_INCONCLUSIVE %s missing-or-unsafe-artifact\n' "$vx_case"
        return 1
    fi
    vx_class=unclassified
    vx_rc=$(cat "$vx_dir/exit.code") || return 1
    if test "$vx_rc" = 60; then
        if grep -Eq '^curl: \(60\) SSL certificate problem: (unable to get local issuer certificate|self[- ]signed certificate( in certificate chain)?|unable to verify the first certificate)$' "$vx_dir/stderr"; then vx_class=peer-trust
        elif grep -Eq '^curl: \(60\) SSL: no alternative certificate subject name matches target hostname ' "$vx_dir/stderr"; then vx_class=peer-name
        elif grep -Eq '^curl: \(60\) SSL certificate problem: certificate has expired$' "$vx_dir/stderr"; then vx_class=peer-expired
        fi
    elif test "$vx_rc" = 35 || test "$vx_rc" = 56; then
        if grep -Eiq "^curl: \($vx_rc\).*alert certificate required" "$vx_dir/stderr"; then vx_class=client-required
        elif grep -Eiq "^curl: \($vx_rc\).*alert (unknown ca|bad certificate|certificate unknown)" "$vx_dir/stderr"; then vx_class=client-untrusted
        fi
    fi
    printf '%s\n' "$vx_class" > "$vx_dir/class" || return 1
    # Recheck the successful witness in the same fixture/config epoch and target.
    vx_name "$vx_control" || return 1
    vx_cd=$VX_EVIDENCE/$vx_control
    vx_ok=yes
    test "$(cat "$vx_cd/context" 2>/dev/null)" = "$VX_CONTEXT" || vx_ok=no
    test "$(cat "$vx_cd/target" 2>/dev/null)" = "$VX_TARGET" || vx_ok=no
    vx_cv=$(cat "$vx_cd/class" 2>/dev/null)
    case $vx_cv in positive:2) vx_check_positive "$vx_cd" 2 || vx_ok=no;; positive:1.1) vx_check_positive "$vx_cd" 1.1 || vx_ok=no;; *) vx_ok=no;; esac
    test "$vx_expected" = "$vx_class" && test "$vx_class" != unclassified || vx_ok=no
    test ! -s "$vx_dir/body" && test ! -s "$vx_dir/headers" || vx_ok=no
    printf '0 000\n' > "$vx_dir/expected.metrics" || return 1
    if ! cmp -s "$vx_dir/expected.metrics" "$vx_dir/metrics"; then
        # A post-handshake client-certificate alert may have negotiated h2 already.
        printf '2 000\n' > "$vx_dir/expected.metrics" || return 1
        case $vx_class in client-required|client-untrusted) cmp -s "$vx_dir/expected.metrics" "$vx_dir/metrics" || vx_ok=no;; *) vx_ok=no;; esac
    fi
    if test "$vx_ok" = yes; then
        printf 'PROBE_PASS %s %s curl=%s\n' "$vx_case" "$vx_class" "$vx_rc"
    else
        printf 'PROBE_INCONCLUSIVE %s expected=%s observed=%s curl=%s\n' "$vx_case" "$vx_expected" "$vx_class" "$vx_rc"
        return 1
    fi
)
