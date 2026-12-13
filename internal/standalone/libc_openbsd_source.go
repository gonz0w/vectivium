//go:build openbsd && (amd64 || arm64) && vectivium_standalone_source

package standalone

import (
	"runtime"
	"syscall"
	"unsafe"
)

// Adapted from golang.org/x/sys v0.49.0 unix/syscall_openbsd_libc.go and
// generated OpenBSD trampolines. Copyright 2022 The Go Authors; BSD license in
// LICENSE.x-sys. Use libc, not unsupported indirect OpenBSD syscall numbers.
//
//go:linkname callLibc syscall.syscall
func callLibc(fn, a1, a2, a3 uintptr) (r1, r2 uintptr, err syscall.Errno)

//go:linkname callLibc6 syscall.syscall6
func callLibc6(fn, a1, a2, a3, a4, a5, a6 uintptr) (r1, r2 uintptr, err syscall.Errno)

var peerTrampoline, acceptTrampoline uintptr
var auditTrampoline uintptr

//go:cgo_import_dynamic standalone_getpeereid getpeereid "libc.so"
//go:cgo_import_dynamic standalone_accept4 accept4 "libc.so"
//go:cgo_import_dynamic standalone_sendsyslog sendsyslog "libc.so"

func sendAudit(raw []byte) error {
	if len(raw) < 1 || len(raw) > 64 {
		return ErrUnavailable
	}
	_, _, e := callLibc(auditTrampoline, uintptr(unsafe.Pointer(&raw[0])), uintptr(len(raw)), 0)
	runtime.KeepAlive(raw)
	if e != 0 {
		return e
	}
	return nil
}

func peerIdentity(fd int) (uid, gid uint32, err error) {
	uid, gid = ^uint32(0), ^uint32(0)
	_, _, e := callLibc(peerTrampoline, uintptr(fd), uintptr(unsafe.Pointer(&uid)), uintptr(unsafe.Pointer(&gid)))
	runtime.KeepAlive(&uid)
	runtime.KeepAlive(&gid)
	if e != 0 {
		return uid, gid, e
	}
	return uid, gid, nil
}

func acceptControl(fd, flags int) (int, error) {
	n, _, e := callLibc6(acceptTrampoline, uintptr(fd), 0, 0, uintptr(flags), 0, 0)
	if e != 0 {
		return -1, e
	}
	return int(n), nil
}

// CGO-disabled os/user reads text files alone. Compare the actual libc name
// lookups too. OpenBSD 8.0 pwd.h 1.26 and grp.h 1.13 on amd64 and arm64.
// Ignore all C string pointers. Only the numeric fields are consumed.
type enginePasswd struct {
	name, password            uintptr
	uid, gid                  uint32
	change                    int64
	class, gecos, home, shell uintptr
	expire                    int64
}

type engineGroup struct {
	name, password uintptr
	gid            uint32
	members        uintptr
}

var passwdTrampoline, groupTrampoline uintptr

//go:cgo_import_dynamic standalone_getpwnam_r getpwnam_r "libc.so"
//go:cgo_import_dynamic standalone_getgrnam_r getgrnam_r "libc.so"

func lookupEngine() engineIdentity {
	name := []byte(engineUser + "\x00")
	var user enginePasswd
	var group engineGroup
	var buf [16384]byte
	for _, lookup := range []struct {
		fn  uintptr
		row unsafe.Pointer
	}{{passwdTrampoline, unsafe.Pointer(&user)}, {groupTrampoline, unsafe.Pointer(&group)}} {
		var result uintptr
		rc, _, _ := callLibc6(lookup.fn, uintptr(unsafe.Pointer(&name[0])), uintptr(lookup.row),
			uintptr(unsafe.Pointer(&buf[0])), uintptr(len(buf)), uintptr(unsafe.Pointer(&result)), 0)
		runtime.KeepAlive(name)
		runtime.KeepAlive(&buf)
		if rc != 0 || result != uintptr(lookup.row) {
			return engineIdentity{}
		}
	}
	return engineIdentity{user.uid, user.gid, group.gid}
}
