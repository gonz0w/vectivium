#!/bin/ksh
# Exact future guest bootstrap/cases; never run on the Mac or before approval.
set -eu
umask 077
export PATH=/usr/local/bin:/usr/local/sbin:/usr/bin:/bin:/usr/sbin:/sbin
export LC_ALL=C
P=/root/vectivium-probe
M=/mnt/probe
HAP= HB= HC= WEB= WB= WC=
fail() { print -r -- "N1_FAIL $*"; exit 1; }
test "$(uname -s)" = OpenBSD && test "$(uname -m)" = arm64 && test "$(uname -r)" = 7.9 || fail platform
test "$(id -u)" = 0 || fail uid
mkdir -p "$M"
mount | grep -q " on $M " || mount_cd9660 /dev/cd1c "$M"
for kind in base pkg syspatch; do
    test "$(sed -n '2p' "/etc/signify/openbsd-79-$kind.pub")" = "$(sed -n '2p' "$M/openbsd-79-$kind-reference.pub")" || fail "native-key-$kind"
done
case ${1-} in
patch)
    print -r -- "file://$M" > /etc/installurl
    for archive in "$M"/packages/*.tgz; do
        signify -Vz -p /etc/signify/openbsd-79-pkg.pub -x "$archive" -m /dev/null || fail package-signature
    done
    syspatch || fail syspatch
    syspatch -l | sort > /root/n1-patches.txt
    cmp -s /root/n1-patches.txt "$M/expected-patches.txt" || fail patch-set
    print N1_PATCHES_READY_REBOOT_SAME_GUEST
    exit 0
    ;;
all) ;;
*) fail 'usage: guest.sh patch|all';;
esac
uname -a | grep -q '7.9 GENERIC#16 arm64' || fail patched-kernel
syspatch -l | sort > /root/n1-patches-after-reboot.txt
cmp -s /root/n1-patches-after-reboot.txt "$M/expected-patches.txt" || fail patch-readback
export PKG_PATH="$M/packages"
pkg_add -I "$M/packages/haproxy-3.2.15.tgz" "$M/packages/curl-8.19.0.tgz" || fail package-install
pkg_info -q | sort > /root/n1-packages.txt
cmp -s /root/n1-packages.txt "$M/expected-packages.txt" || fail package-closure
test ! -e "$P" || fail existing-fixture
mkdir "$P"; cd "$P"
mkdir -p cases/pristine cases/baseline cases/mtls
. "$M/probe_oracles.sh"
VX_TARGET=127.0.0.1:8443
CTX=$(cat "$M/context.txt")
case $CTX in ''|*[!a-f0-9]*) fail context;; esac
test ${#CTX} = 64 || fail context-size
export VX_TARGET VX_CONTEXT VX_EVIDENCE
birth() { ps -p "$1" -o lstart= | sed 's/^[[:space:]]*//;s/[[:space:]]*$//'; }
comm() { ps -p "$1" -o comm= | sed 's/^[[:space:]]*//;s/[[:space:]]*$//'; }
owned_stop() {
    typeset pid=$1 expected_birth=$2 expected_comm=$3 n=0
    test -n "$pid" || return 0
    if ! kill -0 "$pid" 2>/dev/null; then wait "$pid" 2>/dev/null || true; return 0; fi
    test -n "$expected_birth" && test -n "$expected_comm" || return 1
    test "$(birth "$pid")" = "$expected_birth" && test "$(comm "$pid")" = "$expected_comm" || return 1
    kill "$pid" || return 1
    while kill -0 "$pid" 2>/dev/null && test "$n" -lt 20; do sleep .1; n=$((n+1)); done
    if kill -0 "$pid" 2>/dev/null; then
        test "$(birth "$pid")" = "$expected_birth" && test "$(comm "$pid")" = "$expected_comm" || return 1
        kill -KILL "$pid" || return 1
    fi
    wait "$pid" 2>/dev/null || true
    if kill -0 "$pid" 2>/dev/null && test "$(birth "$pid")" = "$expected_birth"; then return 1; fi
}
export_results() {
    typeset file bytes digest
    for file in generated.cfg instrumented.cfg mtls.cfg model.json readback.txt status.txt httpd.log generated.log instrumented.log mtls.log check.stdout check.stderr render.stderr validate-generated.cfg.log validate-instrumented.cfg.log validate-mtls.cfg.log httpd-check.log; do
        if test -f "$file" && test ! -L "$file"; then
            bytes=$(wc -c < "$file" | tr -d ' ');test "$bytes" -le 65536 || continue
            digest=$(sha256 -q "$file")
            printf '\nN1_FILE_BEGIN %s %s %s\n' "$file" "$bytes" "$digest"
            openssl base64 -in "$file"
            printf 'N1_FILE_END\n'
        fi
    done
    for file in cases/pristine/*/* cases/baseline/*/* cases/mtls/*/*; do
        test -f "$file" && test ! -L "$file" || continue
        case ${file##*/} in exit.code|stderr|metrics|headers|body|class|context|target|arguments|expected.metrics|expected.body|expected.exit|alpn.headers|origin.before|origin.after|origin.delta|nonce.txt) ;; *) continue;; esac
        bytes=$(wc -c < "$file" | tr -d ' ');test "$bytes" -le 65536 || continue
        digest=$(sha256 -q "$file")
        printf '\nN1_FILE_BEGIN %s %s %s\n' "$file" "$bytes" "$digest"
        openssl base64 -in "$file"
        printf 'N1_FILE_END\n'
    done
}
on_exit() {
    typeset rc=$1
    trap - EXIT HUP INT TERM
    set +e
    owned_stop "$HAP" "$HB" "$HC" || rc=1
    owned_stop "$WEB" "$WB" "$WC" || rc=1
    print -r -- "script_exit=$rc" >> status.txt
    export_results || rc=1
    if test "$rc" = 0; then print N1_NATIVE_CASES_COMPLETE; else print N1_NATIVE_CASES_FAILED_OR_INCONCLUSIVE; fi
    print -r -- "N1_SCRIPT_EXIT=$rc"
    sync
    halt -p
}
trap 'on_exit $?' EXIT
trap 'exit 1' HUP INT TERM
{
    uname -a; syspatch -l; pkg_info -q; haproxy -vv; curl -V; ldd /usr/local/sbin/haproxy
    ifconfig -a
} > readback.txt 2>&1
grep -q 'HAProxy version 3.2.15-' readback.txt || fail haproxy-version
grep -q 'curl 8.19.0' readback.txt || fail curl-version
ifconfig -a | awk '/^[a-zA-Z0-9]+:/{print $1}' | sort > interfaces.txt
printf 'enc0:\nlo0:\npflog0:\n' > expected-interfaces.txt
cmp -s interfaces.txt expected-interfaces.txt || fail external-interface
test "$(sha256 -q "$M/vectivium")" = "$(cat "$M/binary.sha256")" || fail binary-hash
cp "$M/vectivium" vectivium; chmod 0700 vectivium
cp "$M/model.json" model.json
./vectivium check < model.json > check.stdout 2> check.stderr || fail model-check
test ! -s check.stderr || fail check-diagnostic
printf 'model valid; native validation pending\n' > expected-check.txt
cmp -s expected-check.txt check.stdout || fail check-output
./vectivium render < model.json > generated.cfg 2> render.stderr || fail model-render
test ! -s render.stderr || fail render-diagnostic
cmp -s generated.cfg "$M/expected-generated.cfg" || fail generated-bytes
openssl req -x509 -newkey rsa:2048 -nodes -days 2 -subj /CN=VectiviumN1CA -keyout ca.key -out ca.pem >/dev/null 2>&1 || fail ca-create
openssl req -newkey rsa:2048 -nodes -subj /CN=proxy.test -keyout server.key -out server.csr >/dev/null 2>&1 || fail server-key
printf 'subjectAltName=DNS:proxy.test,DNS:origin.test\nextendedKeyUsage=serverAuth\n' > server.ext
openssl x509 -req -days 1 -in server.csr -CA ca.pem -CAkey ca.key -CAcreateserial -extfile server.ext -out server.pem >/dev/null 2>&1 || fail server-cert
cat server.key server.pem > active.pem
openssl req -x509 -newkey rsa:2048 -nodes -days 2 -subj /CN=UntrustedN1CA -keyout badca.key -out badca.pem >/dev/null 2>&1 || fail badca-create
openssl req -newkey rsa:2048 -nodes -subj /CN=n1-client -keyout client.key -out client.csr >/dev/null 2>&1 || fail client-key
printf 'extendedKeyUsage=clientAuth\n' > client.ext
openssl x509 -req -days 1 -in client.csr -CA ca.pem -CAkey ca.key -CAserial ca.srl -extfile client.ext -out client.pem >/dev/null 2>&1 || fail client-cert
openssl x509 -req -days 1 -in client.csr -CA badca.pem -CAkey badca.key -CAcreateserial -extfile client.ext -out wrong-client.pem >/dev/null 2>&1 || fail wrong-client
mkdir -p /var/www/htdocs/n1 /etc/ssl/private
printf 'VECTIVIUM_ORIGIN_OK\n' > /var/www/htdocs/n1/index.txt
chmod 0755 /var/www/htdocs/n1;chmod 0644 /var/www/htdocs/n1/index.txt
cp server.pem /etc/ssl/vectivium-n1.crt;cp server.key /etc/ssl/private/vectivium-n1.key
chmod 0600 /etc/ssl/private/vectivium-n1.key
cat > httpd.conf <<'EOF'
prefork 1
server "origin.test" {
    listen on 127.0.0.1 tls port 8444
    tls {
        certificate "/etc/ssl/vectivium-n1.crt"
        key "/etc/ssl/private/vectivium-n1.key"
    }
    root "/htdocs/n1"
    log {
        access "vectivium-n1-access.log"
        error "vectivium-n1-error.log"
        style common
    }
}
EOF
httpd -n -f "$P/httpd.conf" > httpd-check.log 2>&1 || fail httpd-configuration
httpd -d -f "$P/httpd.conf" > httpd.log 2>&1 &
WEB=$!;WB=$(birth "$WEB");WC=$(comm "$WEB")
test -n "$WB" && test -n "$WC" || fail httpd-owner
start_proxy() {
    typeset cfg=$1 log=$2
    haproxy -c -f "$P/$cfg" > "validate-$cfg.log" 2>&1 || return 1
    haproxy -db -f "$P/$cfg" > "$log" 2>&1 &
    HAP=$!;HB=$(birth "$HAP");HC=$(comm "$HAP")
    test -n "$HB" && test -n "$HC" || return 1
    sleep 2
    kill -0 "$HAP" 2>/dev/null || return 1
}
start_proxy generated.cfg generated.log || fail generated-start
VX_CONTEXT=$CTX-pristine;VX_EVIDENCE=$P/cases/pristine
pristine_positive() {
    typeset name=$1 version=$2 flag=$3 nonce=$4 dir
    vx_capture "$name" "$flag" --cacert "$P/ca.pem" --resolve proxy.test:8443:127.0.0.1 "https://proxy.test:8443/index.txt?n1=$nonce" || return 1
    dir=$VX_EVIDENCE/$name
    vx_artifacts "$dir" || return 1
    printf '0\n' > "$dir/expected.exit";printf '%s 200\n' "$version" > "$dir/expected.metrics"
    printf 'VECTIVIUM_ORIGIN_OK\n' > "$dir/expected.body";printf '%s\n' "$nonce" > "$dir/nonce.txt"
    if cmp -s "$dir/exit.code" "$dir/expected.exit" && cmp -s "$dir/metrics" "$dir/expected.metrics" && cmp -s "$dir/body" "$dir/expected.body" && test ! -s "$dir/stderr"; then
        print -r -- "N1_PASS $name";return 0
    fi
    print -r -- "N1_INCONCLUSIVE $name";return 1
}
pristine_positive pristine_h11 1.1 --http1.1 "h11_${CTX}" || fail pristine-h11
pristine_positive pristine_h2 2 --http2 "h2_${CTX}" || fail pristine-h2
ACCESS=/var/www/logs/vectivium-n1-access.log
n=0
while test "$n" -lt 20; do
    if grep -Fq "n1=h11_${CTX}" "$ACCESS" 2>/dev/null && grep -Fq "n1=h2_${CTX}" "$ACCESS" 2>/dev/null;then break;fi
    sleep .1;n=$((n+1))
done
grep -Fq "n1=h11_${CTX}" "$ACCESS" && grep -Fq "n1=h2_${CTX}" "$ACCESS" || fail origin-log-positive-controls
test "$(wc -c < "$ACCESS" | tr -d ' ')" -le 65536 || fail positive-log-bound
cp "$ACCESS" "$VX_EVIDENCE/pristine_h11/origin.delta"
cp "$ACCESS" "$VX_EVIDENCE/pristine_h2/origin.delta"
before=$(wc -c < "$ACCESS" | tr -d ' ')
vx_capture default_deny --http2 --cacert "$P/ca.pem" --resolve proxy.test:8443:127.0.0.1 -H 'Host: unconfigured.test' "https://proxy.test:8443/index.txt?n1=deny_${CTX}" || fail deny-capture
D=$VX_EVIDENCE/default_deny
vx_artifacts "$D" || fail deny-artifacts
printf '0\n' > "$D/expected.exit";printf '2 404\n' > "$D/expected.metrics"
cmp -s "$D/exit.code" "$D/expected.exit" && cmp -s "$D/metrics" "$D/expected.metrics" && test ! -s "$D/stderr" || fail deny-status
if grep -Fq VECTIVIUM_ORIGIN_OK "$D/body";then fail deny-origin-body;fi
printf '%s\n' "deny_${CTX}" > "$D/nonce.txt"
pristine_positive deny_sentinel 2 --http2 "sentinel_${CTX}" || fail deny-sentinel
n=0
while ! grep -Fq "n1=sentinel_${CTX}" "$ACCESS" 2>/dev/null && test "$n" -lt 20;do sleep .1;n=$((n+1));done
grep -Fq "n1=sentinel_${CTX}" "$ACCESS" || fail origin-log-sentinel
after=$(wc -c < "$ACCESS" | tr -d ' ')
test "$after" -ge "$before" && test $((after-before)) -le 65536 || fail origin-log-bound
printf '%s\n' "$before" > "$D/origin.before";printf '%s\n' "$after" > "$D/origin.after"
dd if="$ACCESS" of="$D/origin.delta" bs=1 skip="$before" count=$((after-before)) 2>/dev/null || fail origin-delta
grep -Fq "n1=sentinel_${CTX}" "$D/origin.delta" || fail sentinel-outside-delta
if grep -Fq "n1=deny_${CTX}" "$D/origin.delta";then fail deny-forwarded;fi
print N1_PASS default_deny_with_sentinel_bounded_origin_observation
owned_stop "$HAP" "$HB" "$HC" || fail pristine-stop
HAP= HB= HC=
awk '{print; if ($1=="bind") print "    http-response set-header X-Vectivium-ALPN %[ssl_fc_alpn]"}' generated.cfg > instrumented.cfg
cmp -s instrumented.cfg "$M/expected-instrumented.cfg" || fail instrumentation-diff
start_proxy instrumented.cfg instrumented.log || fail instrumentation-start
VX_CONTEXT=$CTX-baseline;VX_EVIDENCE=$P/cases/baseline
export VX_CONTEXT VX_EVIDENCE
/bin/ksh "$M/protocol_tls_cases.sh" baseline || fail corrected-baseline
owned_stop "$HAP" "$HB" "$HC" || fail baseline-stop
HAP= HB= HC=
awk '{if ($1=="bind") print $0 " ca-file /root/vectivium-probe/ca.pem verify required";else print}' instrumented.cfg > mtls.cfg
cmp -s mtls.cfg "$M/expected-mtls.cfg" || fail mtls-diff
start_proxy mtls.cfg mtls.log || fail mtls-start
VX_CONTEXT=$CTX-mtls;VX_EVIDENCE=$P/cases/mtls
export VX_CONTEXT VX_EVIDENCE
/bin/ksh "$M/protocol_tls_cases.sh" mtls || fail corrected-mtls
owned_stop "$HAP" "$HB" "$HC" || fail mtls-stop
HAP= HB= HC=
owned_stop "$WEB" "$WB" "$WC" || fail origin-stop
WEB= WB= WC=
if netstat -an -p tcp | grep LISTEN | grep -Eq '\.(8443|8444)[[:space:]]';then fail remaining-listener;fi
print 'native_cases=passed; product_gates=not-run; beta_pledged=false' > status.txt
exit 0
