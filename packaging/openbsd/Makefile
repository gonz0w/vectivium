# OpenBSD lab recipe only. The default target and the supervisor refuse.
PACKAGE= vectivium-0.0.0
ROOT= ${.CURDIR}/../..
WORK= /build/.source-package
STAGE= ${WORK}/root
MODULE= ${WORK}/gopath/pkg/mod/cache/download/golang.org/x/sys/@v
CLEAN= /usr/bin/env -i PATH=/bin:/usr/bin:/usr/sbin:/sbin \
	HOME=${WORK}/home TMPDIR=${WORK}/tmp LC_ALL=C TZ=UTC
GO= ${CLEAN} GOCACHE=${WORK}/cache GOPATH=${WORK}/gopath GOTOOLCHAIN=local \
	GOPROXY=off GOSUMDB=off GOENV=off GOWORK=off GOVCS=off CGO_ENABLED=0 \
	GOOS=openbsd GOARCH=amd64 GOAMD64=v1 GOMAXPROCS=1 GOROOT=/inputs/go /inputs/go/bin/go
BUILD= ${GO} build -p=1 -trimpath -mod=readonly -buildvcs=false

all:
	@echo 'No qualified release package: native closure and activation gates remain.' >&2
	@exit 77

# Read-only inputs, a new private output tree and no signing material.
# The coordinator verifies the source, OS, compiler and mounts before make.
source-package:
	@test "$$(uname -s)" = OpenBSD && test "$$(uname -r)" = 8.0 && test "$$(uname -m)" = amd64
	@test "$$(id -u)" -gt 0
	@umask 077; mkdir '${WORK}'
	install -d -m 0700 '${WORK}/home' '${WORK}/tmp' '${WORK}/cache' '${MODULE}' '${WORK}/unsigned'
	@version="$$(${GO} version)" && test "$$version" = 'go version go1.27.5 openbsd/amd64'
	@for suffix in info mod zip ziphash; do \
		install -m 0400 "/inputs/xsys/v0.49.0.$$suffix" '${MODULE}/' || exit 1; \
	done
	cd '${MODULE}' && sha256 -C '${.CURDIR}/xsys.SHA256' \
		v0.49.0.info v0.49.0.mod v0.49.0.zip v0.49.0.ziphash
	cd '${ROOT}' && ${GO} mod verify
	install -d -m 0755 '${STAGE}/usr/local/sbin' '${STAGE}/usr/local/libexec' '${STAGE}/etc/rc.d' '${STAGE}/usr/local/share/vectivium'
	cd '${ROOT}' && ${BUILD} -o '${STAGE}/usr/local/sbin/vectivium' ./cmd/vectivium
	cd '${ROOT}' && ${BUILD} -tags vectivium_standalone_source -o '${STAGE}/usr/local/libexec/vectivium-supervisor' ./cmd/vectivium-supervisor
	cd '${ROOT}' && ${GO} mod verify
	chmod 0555 '${STAGE}/usr/local/sbin/vectivium'
	chmod 0500 '${STAGE}/usr/local/libexec/vectivium-supervisor'
	install -m 0555 vectivium.rc '${STAGE}/etc/rc.d/vectivium'
	install -m 0444 appliance-profile.json '${STAGE}/usr/local/share/vectivium/appliance-profile.json'
	${CLEAN} /usr/sbin/pkg_create -A amd64 -B '${STAGE}' -p /usr/local -d DESCR -f PLIST \
		-P 'net/haproxy:=:haproxy-3.2.25' -D COMMENT='Standalone proxy source candidate' \
		-D FULLPKGPATH=local/vectivium -D PORTSDIR=/usr/ports '${WORK}/unsigned/${PACKAGE}.tgz'
	@test -s '${WORK}/unsigned/${PACKAGE}.tgz'
