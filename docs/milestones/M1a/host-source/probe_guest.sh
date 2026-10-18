#!/bin/ksh
# Trusted synthetic functional fixture only; all paths/ports belong to this guest.
set -eu
umask 077
export PATH=/usr/local/bin:/usr/local/sbin:/usr/bin:/bin:/usr/sbin:/sbin
P=/root/vectivium-probe
mkdir -p "$P"
cd "$P"
case ${1:-} in
patch)
    mkdir -p /mnt/probe
    mount | grep -q ' on /mnt/probe ' || mount_cd9660 /dev/cd1c /mnt/probe
    print 'file:///mnt/probe' > /etc/installurl
    for pkg in /mnt/probe/packages/*.tgz; do
        signify -Vz -p /etc/signify/openbsd-79-pkg.pub -x "$pkg" -m /dev/null
    done
    syspatch
    syspatch -l
    print 'PROBE_PATCHES_INSTALLED_REBOOT_REQUIRED'
    exit 0
    ;;
test) ;;
*) print 'usage: probe_guest.sh patch|test'; exit 2 ;;
esac
mount | grep -q ' on /mnt/probe ' || mount_cd9660 /dev/cd1c /mnt/probe
export PKG_PATH=/mnt/probe/packages
pkg_add -I /mnt/probe/packages/haproxy-3.2.15.tgz /mnt/probe/packages/curl-8.19.0.tgz
print 'PROBE_PACKAGE_READBACK_BEGIN'
uname -a
syspatch -l
pkg_info -q
haproxy -vv
curl -V
ldd /usr/local/sbin/haproxy
print 'PROBE_PACKAGE_READBACK_END'
openssl req -x509 -newkey rsa:2048 -nodes -days 2 -subj /CN=VectiviumFixtureCA -keyout ca.key -out ca.pem >/dev/null 2>&1
openssl req -newkey rsa:2048 -nodes -subj /CN=proxy.test -keyout server.key -out server.csr >/dev/null 2>&1
print 'subjectAltName=DNS:proxy.test,DNS:origin.test' > server.ext
print 'extendedKeyUsage=serverAuth' >> server.ext
openssl x509 -req -days 1 -in server.csr -CA ca.pem -CAkey ca.key -CAcreateserial -extfile server.ext -out server.pem >/dev/null 2>&1
openssl x509 -req -days 1 -in server.csr -CA ca.pem -CAkey ca.key -CAserial ca.srl -extfile server.ext -out rotated.pem >/dev/null 2>&1
openssl req -x509 -newkey rsa:2048 -nodes -days 2 -subj /CN=UntrustedFixtureCA -keyout badca.key -out badca.pem >/dev/null 2>&1
openssl req -newkey rsa:2048 -nodes -subj /CN=fixture-client -keyout client.key -out client.csr >/dev/null 2>&1
print 'extendedKeyUsage=clientAuth' > client.ext
openssl x509 -req -days 1 -in client.csr -CA ca.pem -CAkey ca.key -CAserial ca.srl -extfile client.ext -out client.pem >/dev/null 2>&1
openssl x509 -req -days 1 -in client.csr -CA badca.pem -CAkey badca.key -CAcreateserial -extfile client.ext -out wrong-client.pem >/dev/null 2>&1
cat server.key server.pem > active.pem
mkdir -p /var/www/htdocs/probe /etc/ssl/private
print 'VECTIVIUM_ORIGIN_OK' > /var/www/htdocs/probe/index.txt
print 'OK' > /var/www/htdocs/probe/health
dd if=/dev/zero of=/var/www/htdocs/probe/stream.bin bs=1024 count=64 >/dev/null 2>&1
cp server.pem /etc/ssl/vectivium-fixture.crt
cp server.key /etc/ssl/private/vectivium-fixture.key
cat > httpd.conf <<'EOF'
server "origin.test" {
    listen on 127.0.0.1 port 8080
    listen on 127.0.0.1 tls port 8444
    tls {
        certificate "/etc/ssl/vectivium-fixture.crt"
        key "/etc/ssl/private/vectivium-fixture.key"
    }
    root "/htdocs/probe"
}
EOF
cat > good.cfg <<EOF
global
    pidfile $P/haproxy.pid
defaults
    mode http
    timeout connect 2s
    timeout client 15s
    timeout server 15s
frontend public
    bind 127.0.0.1:8443 ssl crt $P/active.pem alpn h2,http/1.1
    http-request deny deny_status 404 unless { hdr(host) -i proxy.test proxy.test:8443 }
    http-response set-header X-Vectivium-ALPN %[ssl_fc_alpn]
    default_backend origin
backend origin
    option httpchk GET /health
    server one 127.0.0.1:8080 check inter 500ms fall 1 rise 1
EOF
httpd -n -f "$P/httpd.conf"
httpd -d -f "$P/httpd.conf" > httpd.log 2>&1 &
HTTPD_PID=$!
print "$HTTPD_PID" > owned-httpd.pid
haproxy -c -f "$P/good.cfg"
haproxy -db -f "$P/good.cfg" > haproxy.log 2>&1 &
HAPROXY_PID=$!
print "$HAPROXY_PID" >> owned-haproxy.pids
sleep 2
request() {
    curl --silent --show-error --noproxy '*' --connect-timeout 2 --max-time 5 --cacert "$P/ca.pem" --resolve proxy.test:8443:127.0.0.1 "$@"
}
pass() { print "PROBE_PASS $1"; }
reload_config() {
    typeset cfg=$1 old=$HAPROXY_PID
    haproxy -c -f "$cfg"
    haproxy -db -f "$cfg" -sf "$old" > "${cfg}.run.log" 2>&1 & HAPROXY_PID=$!
    print "$HAPROXY_PID" >> owned-haproxy.pids
    sleep 2
}
peer_serial() {
    perl -e 'alarm 5; exec @ARGV' openssl s_client -connect 127.0.0.1:8443 -servername proxy.test </dev/null 2>/dev/null | openssl x509 -noout -serial
}
code=$(request --http1.1 -o body -w '%{http_version}' https://proxy.test:8443/index.txt)
[[ $code == 1.1 ]] && grep -q VECTIVIUM_ORIGIN_OK body
pass http11_route
code=$(request --http2 -D headers -o body -w '%{http_version}' https://proxy.test:8443/index.txt)
[[ $code == 2 ]] && grep -q VECTIVIUM_ORIGIN_OK body && grep -qi 'x-vectivium-alpn: h2' headers
pass http2_route_alpn_origin
if request --http2 --cacert "$P/badca.pem" -o /dev/null https://proxy.test:8443/index.txt 2>negative.err; then print 'PROBE_FAIL untrusted_ca_accepted'; exit 1; fi
pass wrong_trust_rejected
if curl --silent --show-error --noproxy '*' --max-time 5 --cacert ca.pem --resolve wrong.test:8443:127.0.0.1 https://wrong.test:8443/index.txt >/dev/null 2>negative.err; then print 'PROBE_FAIL wrong_identity_accepted'; exit 1; fi
pass wrong_identity_rejected
code=$(request --http2 -H 'Host: unconfigured.test' -o /dev/null -w '%{http_code}' https://proxy.test:8443/index.txt)
[[ $code == 404 ]] && pass unknown_route_denied
kill "$HTTPD_PID"
wait "$HTTPD_PID" || true
sleep 2
code=$(request --http2 -o /dev/null -w '%{http_code}' https://proxy.test:8443/index.txt)
[[ $code == 503 ]] && pass unhealthy_origin_fails_closed
httpd -d -f "$P/httpd.conf" > httpd-restart.log 2>&1 & HTTPD_PID=$!
print "$HTTPD_PID" > owned-httpd.pid
sleep 2
request --http2 https://proxy.test:8443/index.txt | grep -q VECTIVIUM_ORIGIN_OK
pass health_recovery
sed "s@server one 127.0.0.1:8080 check@server one 127.0.0.1:8444 ssl verify required ca-file $P/ca.pem sni str(origin.test) verifyhost origin.test check@" good.cfg > backend-tls.cfg
reload_config backend-tls.cfg
request --http2 https://proxy.test:8443/index.txt | grep -q VECTIVIUM_ORIGIN_OK
pass verified_upstream_tls_identity
sed 's@verifyhost origin.test@verifyhost wrong.test@' backend-tls.cfg > backend-wrong-identity.cfg
reload_config backend-wrong-identity.cfg
code=$(request --http2 -o /dev/null -w '%{http_code}' https://proxy.test:8443/index.txt)
[[ $code == 503 ]] && pass wrong_upstream_identity_rejected
sed "s@ca-file $P/ca.pem@ca-file $P/badca.pem@" backend-tls.cfg > backend-wrong-trust.cfg
reload_config backend-wrong-trust.cfg
code=$(request --http2 -o /dev/null -w '%{http_code}' https://proxy.test:8443/index.txt)
[[ $code == 503 ]] && pass wrong_upstream_trust_rejected
reload_config good.cfg
cp active.pem saved.pem
cat server.key rotated.pem > next.pem
mv next.pem active.pem
haproxy -c -f good.cfg
request --http2 --max-time 12 --limit-rate 8k -o stream.bin https://proxy.test:8443/stream.bin & STREAM_PID=$!
sleep 1
OLD=$HAPROXY_PID
haproxy -db -f good.cfg -sf "$OLD" > reload.log 2>&1 & HAPROXY_PID=$!
print "$HAPROXY_PID" >> owned-haproxy.pids
wait "$STREAM_PID"
[[ $(wc -c < stream.bin) -eq 65536 ]] && pass stream_survives_reload
request --http2 https://proxy.test:8443/index.txt | grep -q VECTIVIUM_ORIGIN_OK
[[ $(peer_serial) == $(openssl x509 -in rotated.pem -noout -serial) ]]
pass rotated_persistent_cert_reload
cp good.cfg invalid.cfg
print 'invalid-directive-for-fixture' >> invalid.cfg
if haproxy -c -f invalid.cfg > invalid.log 2>&1; then print 'PROBE_FAIL invalid_config_accepted'; exit 1; fi
request --http2 https://proxy.test:8443/index.txt | grep -q VECTIVIUM_ORIGIN_OK
pass invalid_candidate_preserves_service
cp saved.pem active.pem
OLD=$HAPROXY_PID
haproxy -db -f good.cfg -sf "$OLD" > rollback.log 2>&1 & HAPROXY_PID=$!
print "$HAPROXY_PID" >> owned-haproxy.pids
sleep 1
request --http2 https://proxy.test:8443/index.txt | grep -q VECTIVIUM_ORIGIN_OK
[[ $(peer_serial) == $(openssl x509 -in server.pem -noout -serial) ]]
pass known_good_rollback
sed "s@alpn h2,http/1.1@alpn h2,http/1.1 ca-file $P/ca.pem verify required@" good.cfg > mtls.cfg
haproxy -c -f mtls.cfg
OLD=$HAPROXY_PID
haproxy -db -f mtls.cfg -sf "$OLD" > mtls.log 2>&1 & HAPROXY_PID=$!
print "$HAPROXY_PID" >> owned-haproxy.pids
sleep 1
if request --http2 -o /dev/null https://proxy.test:8443/index.txt 2>negative.err; then print 'PROBE_FAIL missing_client_accepted'; exit 1; fi
pass missing_client_cert_rejected
request --http2 --cert client.pem --key client.key https://proxy.test:8443/index.txt | grep -q VECTIVIUM_ORIGIN_OK
pass valid_client_mtls
if request --http2 --cert wrong-client.pem --key client.key -o /dev/null https://proxy.test:8443/index.txt 2>negative.err; then print 'PROBE_FAIL wrong_client_accepted'; exit 1; fi
pass wrong_client_mtls_rejected
kill "$HAPROXY_PID" "$HTTPD_PID"
wait "$HAPROXY_PID" || true
wait "$HTTPD_PID" || true
while read pid; do if kill -0 "$pid" 2>/dev/null; then print "PROBE_REMAINING_OWNED_PID $pid"; fi; done < owned-haproxy.pids
netstat -an -f inet | grep -E '(8080|8443|8444|8445)' || true
print 'PROBE_FUNCTIONAL_CASES_COMPLETE'
