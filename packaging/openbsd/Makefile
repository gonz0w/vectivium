# Native OpenBSD source-package recipe. Never invoked by portable checks.
# This development artifact contains the unconditional operational refusal.
PACKAGE= vectivium-0.0.0
ROOT= ${.CURDIR}/../..
WORK= ${.CURDIR}/.source-package
STAGE= ${WORK}/root

all:
	@echo 'No qualified release package: native closure and activation gates remain.' >&2
	@exit 77

# No fetch, install, key generation, service action, overwrite or cleanup target.
source-package:
	@test "$$(uname -s)" = OpenBSD && test "$$(uname -r)" = 8.0
	@test "$$(id -u)" != 0
	@test ! -e '${WORK}'
	@umask 077; mkdir '${WORK}'
	install -d -m 0755 '${STAGE}/usr/local/sbin' '${STAGE}/usr/local/libexec' '${STAGE}/etc/rc.d' '${STAGE}/usr/local/share/vectivium'
	cd '${ROOT}' && env GOTOOLCHAIN=local GOPROXY=off GOSUMDB=off GOENV=off GOWORK=off GOVCS=off CGO_ENABLED=0 go build -mod=readonly -buildvcs=false -o '${STAGE}/usr/local/sbin/vectivium' ./cmd/vectivium
	cd '${ROOT}' && env GOTOOLCHAIN=local GOPROXY=off GOSUMDB=off GOENV=off GOWORK=off GOVCS=off CGO_ENABLED=0 go build -mod=readonly -buildvcs=false -tags vectivium_standalone_source -o '${STAGE}/usr/local/libexec/vectivium-supervisor' ./cmd/vectivium-supervisor
	chmod 0555 '${STAGE}/usr/local/sbin/vectivium'
	chmod 0500 '${STAGE}/usr/local/libexec/vectivium-supervisor'
	install -m 0555 vectivium.rc '${STAGE}/etc/rc.d/vectivium'
	install -m 0444 appliance-profile.json '${STAGE}/usr/local/share/vectivium/appliance-profile.json'
	# Exact development candidate only; no claim of qualified dependency closure.
	pkg_create -B '${STAGE}' -p /usr/local -d DESCR -f PLIST -P 'net/haproxy:=:haproxy-3.2.25' -D COMMENT='Standalone proxy source candidate' -D FULLPKGPATH=local/vectivium -D PORTSDIR=/usr/ports '${WORK}/${PACKAGE}'
