#!/bin/ksh
# Future approved OpenBSD fixture cases only. Does not install/start/reload anything.
set -eu
umask 077
export LC_ALL=C
export PATH=/usr/local/bin:/usr/local/sbin:/usr/bin:/bin:/usr/sbin:/sbin
test "$(uname -s)" = OpenBSD || exit 2
case ${1-} in baseline|mtls) ;; *) print 'usage: protocol_tls_cases.sh baseline|mtls'; exit 2;; esac
P=/root/vectivium-probe
# Trusted fixture coordinator supplies a fresh config/fixture epoch and empty owned evidence directory.
test -n "${VX_CONTEXT-}" && test -d "${VX_EVIDENCE-}" || exit 2
VX_TARGET=127.0.0.1:8443
VX_ORIGIN_LOG=/var/www/logs/vectivium-n1-access.log
VX_MTLS=no
test "$1" != mtls || VX_MTLS=yes
export VX_CONTEXT VX_EVIDENCE VX_TARGET VX_ORIGIN_LOG VX_MTLS
. /mnt/probe/probe_oracles.sh
. /mnt/probe/guest_lifecycle.sh
vx_guest_budget "$P" || exit 1
if test "$1" = baseline; then
    vx_positive http11_route 1.1 --http1.1 --cacert "$P/ca.pem" \
        --resolve proxy.test:8443:127.0.0.1 https://proxy.test:8443/index.txt || exit 1
    vx_guest_budget "$P" || exit 1
    vx_positive http2_route 2 --http2 --cacert "$P/ca.pem" \
        --resolve proxy.test:8443:127.0.0.1 https://proxy.test:8443/index.txt || exit 1
    vx_guest_budget "$P" || exit 1
    vx_negative_origin wrong_trust peer-trust http2_route --http2 --cacert "$P/badca.pem" \
        --resolve proxy.test:8443:127.0.0.1 "https://proxy.test:8443/index.txt?n1=$VX_CONTEXT-wrong_trust" || exit 1
    vx_guest_budget "$P" || exit 1
    vx_negative_origin wrong_identity peer-name http2_route --http2 --cacert "$P/ca.pem" \
        --resolve wrong.test:8443:127.0.0.1 "https://wrong.test:8443/index.txt?n1=$VX_CONTEXT-wrong_identity" || exit 1
    vx_guest_budget "$P" || exit 1
else
    vx_positive valid_client 2 --http2 --cacert "$P/ca.pem" --cert "$P/client.pem" --key "$P/client.key" \
        --resolve proxy.test:8443:127.0.0.1 https://proxy.test:8443/index.txt || exit 1
    vx_guest_budget "$P" || exit 1
    vx_negative_origin missing_client client-required valid_client --http2 --cacert "$P/ca.pem" \
        --resolve proxy.test:8443:127.0.0.1 "https://proxy.test:8443/index.txt?n1=$VX_CONTEXT-missing_client" || exit 1
    vx_guest_budget "$P" || exit 1
    vx_negative_origin wrong_client client-untrusted valid_client --http2 --cacert "$P/ca.pem" \
        --cert "$P/wrong-client.pem" --key "$P/client.key" \
        --resolve proxy.test:8443:127.0.0.1 "https://proxy.test:8443/index.txt?n1=$VX_CONTEXT-wrong_client" || exit 1
    vx_guest_budget "$P" || exit 1
fi
