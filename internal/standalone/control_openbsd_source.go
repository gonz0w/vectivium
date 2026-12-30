//go:build openbsd && (amd64 || arm64) && vectivium_standalone_source

package standalone

import (
	"bytes"
	"context"
	"io"
	"os"
	"os/signal"
	"syscall"
	"time"

	"golang.org/x/sys/unix"
)

const controlPath = "/var/run/vectivium/standalone/control.sock"

// Native dispatcher is intentionally not linked to the public availability
// gate. A future qualified helper main must exit after this one dispatch.
func dispatchNativeServiceSource(ctx context.Context, verb string) (string, error) {
	if ctx == nil || ctx.Err() != nil {
		return "", ErrUnavailable
	}
	switch verb {
	case "serve", "apply", "recover", "commission", "boot":
		owned, stop := signal.NotifyContext(ctx, syscall.SIGTERM, syscall.SIGINT)
		defer stop()
		action := Start
		if verb == "apply" {
			action = Apply
		}
		if verb == "recover" {
			action = Recover
		}
		return "", runServiceSource(owned, action, verb, "")
	case "recovery-status", "recovery-history", "recovery-rearm":
		owned, stop := signal.NotifyContext(ctx, syscall.SIGTERM, syscall.SIGINT)
		defer stop()
		return stoppedRecovery(owned, verb)
	case "status":
		return queryControlSource(ctx, "status")
	case "health":
		return queryControlSource(ctx, "health")
	case "stop":
		return queryControlSource(ctx, "stop")
	case "install":
		return "", runNativeSource(ctx, Install)
	case "stage":
		return "", runNativeSource(ctx, Stage)
	case "inspect":
		return "", inspectNativeSource(ctx)
	case "rotate-certificate":
		owned, stop := signal.NotifyContext(ctx, syscall.SIGTERM, syscall.SIGINT)
		defer stop()
		return "", maintainStoppedNative(owned, false)
	case "update-stopped":
		owned, stop := signal.NotifyContext(ctx, syscall.SIGTERM, syscall.SIGINT)
		defer stop()
		return "", maintainStoppedNative(owned, true)
	case "update":
		owned, stop := signal.NotifyContext(ctx, syscall.SIGTERM, syscall.SIGINT)
		defer stop()
		return "", updateAndResumeNative(owned)
	case "prepare-appliance":
		owned, stop := signal.NotifyContext(ctx, syscall.SIGTERM, syscall.SIGINT)
		defer stop()
		return "", prepareApplianceNative(owned)
	case "renew", "renewal":
		return queryControlSource(ctx, verb)
	}
	return "", ErrUnavailable
}

// Stock install.site must return without starting a serving process in the
// installation target. Existing stopped commissioning stages exact supplied
// material and enables future rc startup; it never takes the serving branch.
func prepareApplianceNative(ctx context.Context) (out error) {
	origin := time.Now()
	// Actual existing Install initialization, not a state file packaged as a
	// freshness claim. Existing/partial state collides and is never repaired.
	s, e := openNativeStore(ctx, true)
	if e != nil {
		return ErrUnavailable
	}
	defer func() {
		if s.close() != nil {
			out = ErrUnavailable
		}
	}()
	if s.initialCertificateWindow(origin) != nil {
		return ErrUnavailable
	}
	if s.initialACME {
		return prepareFirstBoot(ctx, s) // no CA contact, key or listener here
	}
	return commission(ctx, s)
}

func inspectNativeSource(ctx context.Context) (out error) {
	s, e := openNativeStore(ctx, false)
	if e != nil {
		return ErrUnavailable
	}
	defer func() {
		if s.close() != nil {
			out = ErrUnavailable
		}
	}()
	r, e := s.load()
	if e != nil || !validRecord(r) || !certain(r) {
		return ErrUnavailable
	}
	return nil
}

type controlStream struct {
	fd int
	controlWindow
}

func (r controlStream) Read(b []byte) (int, error) {
	for r.live() {
		n, e := unix.Read(r.fd, b)
		if e == unix.EINTR {
			continue
		}
		if e == unix.EAGAIN || e == unix.EWOULDBLOCK {
			time.Sleep(time.Millisecond)
			continue
		}
		if e != nil {
			return n, e
		}
		if n == 0 {
			return 0, io.EOF
		}
		return n, nil
	}
	return 0, ErrUnavailable
}

func (r controlStream) write(b []byte) error {
	for len(b) > 0 && r.live() {
		n, e := unix.Write(r.fd, b)
		if e == unix.EINTR {
			continue
		}
		if e == unix.EAGAIN || e == unix.EWOULDBLOCK {
			time.Sleep(time.Millisecond)
			continue
		}
		if e != nil || n <= 0 || n > len(b) {
			return ErrUnavailable
		}
		b = b[n:]
	}
	if len(b) != 0 {
		return ErrUnavailable
	}
	return nil
}

type nativeControl struct {
	fd                        int
	clientFD                  int
	parent, directory         *held
	directoryStat, socketStat unix.Stat_t
}

func (s *nativeStore) directory(parent *held, name string) (*held, error) {
	var st unix.Stat_t
	e := unix.Fstatat(parent.fd(), name, &st, unix.AT_SYMLINK_NOFOLLOW)
	if e == unix.ENOENT {
		return s.mkdir(parent, name)
	}
	if e != nil {
		return nil, ErrUnavailable
	}
	return s.open(parent, name, true, 0700)
}

func (s *nativeStore) controlEndpoint() (*nativeControl, error) {
	v, e := s.open(s.root, "var", true, 0755)
	if e != nil {
		return nil, e
	}
	r, e := s.open(v, "run", true, 0755)
	if e != nil {
		return nil, e
	}
	p, e := s.directory(r, "vectivium")
	if e != nil {
		return nil, e
	}
	d, e := s.directory(p, "standalone")
	if e != nil {
		return nil, e
	}
	ds, e := s.stat(d)
	if e != nil || !s.name(p, d, "standalone", ds) || !s.local(d, true) {
		return nil, ErrUnavailable
	}
	var before unix.Stat_t
	if unix.Fstatat(d.fd(), "control.sock", &before, unix.AT_SYMLINK_NOFOLLOW) != unix.ENOENT {
		return nil, ErrUnavailable
	}
	fd, e := unix.Socket(unix.AF_UNIX, unix.SOCK_STREAM|unix.SOCK_CLOEXEC|unix.SOCK_NONBLOCK, 0)
	if e != nil {
		return nil, e
	}
	c := &nativeControl{fd: fd, clientFD: -1, parent: p, directory: d, directoryStat: ds}
	s.endpoint = c
	// Any publication failure retains the endpoint if bind may have succeeded.
	// The caller never reconstructs authority to unlink a preexisting name.
	if unix.Bind(fd, &unix.SockaddrUnix{Name: controlPath}) != nil ||
		unix.Fchmodat(d.fd(), "control.sock", 0600, 0) != nil ||
		unix.Fstatat(d.fd(), "control.sock", &c.socketStat, unix.AT_SYMLINK_NOFOLLOW) != nil ||
		!socketProtection(c.socketStat) || unix.Fsync(d.fd()) != nil ||
		unix.Listen(fd, 1) != nil {
		if unix.Close(fd) != nil {
			s.quarantine()
		} else {
			c.fd = -1
		}
		return nil, ErrUnavailable
	}
	return c, nil
}

func socketProtection(st unix.Stat_t) bool {
	return st.Ino != 0 && st.Mode == unix.S_IFSOCK|0600 && st.Uid == 0 && st.Gid == 0 && st.Nlink == 1
}

func (c *nativeControl) serve(ctx context.Context, state *controlState) bool {
	known := true
	for ctx.Err() == nil {
		fd, e := acceptControl(c.fd, unix.SOCK_CLOEXEC|unix.SOCK_NONBLOCK)
		if e == unix.EINTR {
			continue
		}
		if e == unix.EAGAIN || e == unix.EWOULDBLOCK {
			time.Sleep(time.Millisecond)
			continue
		}
		if e != nil {
			known = false
			break
		}
		c.clientFD = fd
		stream := controlStream{fd: fd, controlWindow: controlWindow{end: time.Now().Add(time.Second), ctx: ctx, retirement: state.deadline}}
		uid, gid, peerErr := peerIdentity(fd)
		if peerErr == nil && uid == 0 && gid == 0 {
			request, readErr := readControl(stream)
			if readErr == nil && stream.live() {
				reply, replyErr := state.reply(request, uid, gid)
				if replyErr == nil {
					stream.controlWindow = stream.admittedReply()
					_ = stream.write([]byte(reply))
				}
			}
		}
		if unix.Close(fd) != nil {
			known = false
			break
		}
		c.clientFD = -1
	}
	if unix.Close(c.fd) != nil {
		known = false
	} else {
		c.fd = -1
	}
	return known
}

func (s *nativeStore) retireEndpoint(c *nativeControl) error {
	var named unix.Stat_t
	ds, e := s.stat(c.directory)
	if e != nil || !protection(ds, true, 0700) || ds.Dev != c.directoryStat.Dev || ds.Ino != c.directoryStat.Ino ||
		!s.live() || c.fd != -1 || !s.name(c.parent, c.directory, "standalone", ds) ||
		unix.Fstatat(c.directory.fd(), "control.sock", &named, unix.AT_SYMLINK_NOFOLLOW) != nil ||
		!sameStat(c.socketStat, named) || !socketProtection(named) {
		return ErrUnavailable
	}
	if unix.Unlinkat(c.directory.fd(), "control.sock", 0) != nil || unix.Fsync(c.directory.fd()) != nil {
		return ErrUnavailable
	}
	return nil
}

// Dedicated helper-process body, currently unreachable from RunSource. It must
// exit after return: final anchors and writer lock stay retained for kernel exit.
// No reusable API promises to close the last lock after withdrawing its endpoint.
func dispatchNativeUpdatedSource(parent context.Context, expected string) error {
	if !identifier(expected) || parent == nil || parent.Err() != nil {
		return ErrUnavailable
	}
	owned, stop := signal.NotifyContext(parent, syscall.SIGTERM, syscall.SIGINT)
	defer stop()
	return runServiceSource(owned, Start, "resume-update", expected)
}

func runServiceSource(parent context.Context, action Action, verb, expected string) error {
	setup, boot, updated := verb == "commission", verb == "boot", verb == "resume-update"
	if parent == nil || parent.Err() != nil || action != Start && action != Apply && action != Recover || setup && action != Start {
		return ErrUnavailable
	}
	ctx, cancel := context.WithCancel(parent)
	defer cancel()
	origin := time.Now()
	s, e := openNativeStore(ctx, false)
	if e != nil {
		return ErrUnavailable
	}
	if updated && s.authenticateUpdatedOwner(ctx, expected) != nil {
		return ErrUnavailable
	}
	selection, e := s.firstBootSelection()
	if e != nil {
		return ErrUnavailable
	}
	var bootRecord record
	if boot {
		bootRecord, e = loadBoot(s, selection)
		if e != nil {
			return ErrUnavailable
		}
		setup = bootRecord.phase == idle
	}
	if setup && s.initialCertificateWindow(origin) != nil {
		return ErrUnavailable
	}
	if setup && selection != nil {
		binding, e := s.firstBootInputs()
		if e != nil || !bytes.Equal(selection, binding) {
			return ErrUnavailable
		}
	}
	audit := s.openAudit()
	_ = audit.emit(auditStarting)
	state := &controlState{phase: "starting", cancel: cancel, audit: audit}
	s.control = state
	c, e := s.controlEndpoint()
	if e != nil {
		return ErrUnavailable
	}
	controlCtx, finishControl := context.WithCancel(context.Background())
	joined := make(chan bool, 1)
	go func() {
		known := c.serve(controlCtx, state)
		if !known {
			cancel()
		}
		joined <- known
	}()
	s.updateControlFinish, s.updateControlJoined = finishControl, joined
	if setup {
		_ = audit.emit(auditCommissioning)
	}
	switch {
	case boot && setup:
		e = commissionThenStartLoaded(ctx, s, bootRecord)
	case boot:
		e = operateLoaded(ctx, Start, s, bootRecord)
	case setup:
		e = commissionThenStart(ctx, s)
	default:
		e = operate(ctx, action, s)
	}
	if e == errScheduledUpdate {
		_ = audit.emit(auditStopped) // the original child is durably terminal
		if s.beginScheduledContinuation(ctx) {
			return updateResumeLoaded(ctx, s, s.latest)
		}
		e = ErrUnavailable // normal bounded teardown still owns every old endpoint
	}
	if e == nil {
		_ = audit.emit(auditStopped)
	} else {
		_ = audit.emit(auditFailed)
	}
	finishControl()
	remaining := time.Until(s.end)
	if remaining <= 0 {
		s.quarantine()
		return ErrUnavailable
	}
	timer := time.NewTimer(remaining)
	defer timer.Stop()
	controlKnown := false
	select {
	case controlKnown = <-joined:
	case <-timer.C:
		s.quarantine()
		return ErrUnavailable
	}
	if !controlKnown || s.uncertain || !validRecord(s.latest) || !certain(s.latest) ||
		s.process != nil && (!s.process.reaped || !s.process.sealed) {
		state.set("uncertain")
		s.quarantine()
		return ErrUnavailable
	}
	state.set("stopped")
	s.terminal = true
	if audit.close() != nil {
		s.quarantine()
		return ErrUnavailable
	}
	if s.retireEndpoint(c) != nil {
		s.quarantine()
		return ErrUnavailable
	}
	// nativeConstruction.owner holds every remaining anchor and the writer lock.
	// Do not release those before the dedicated helper process exits.
	return e
}

// Uncalled root client. STOP success requires the pending acknowledgement AND
// terminal protected inventory AND endpoint absence AND the original writer
// lock. The one eight-second client window includes framing and helper exit.
func queryControlSource(ctx context.Context, verb string) (out string, err error) {
	if verb != "status" && verb != "stop" && verb != "health" && verb != "renew" && verb != "renewal" {
		return "", ErrUnavailable
	}
	stop := verb == "stop"
	if ctx == nil || ctx.Err() != nil || unix.Getuid() != 0 || unix.Geteuid() != 0 || unix.Getgid() != 0 || unix.Getegid() != 0 {
		return "", ErrUnavailable
	}
	window := time.Second
	if stop {
		window = 8 * time.Second
	}
	end := time.Now().Add(window)
	if deadline, ok := ctx.Deadline(); ok && deadline.Before(end) {
		end = deadline
	}
	namespace, e := controlNamespace(ctx, end)
	if e != nil {
		return "", ErrUnavailable
	}
	defer func() {
		if namespace.store.close() != nil {
			out, err = "", ErrUnavailable
		}
	}()
	if !namespace.valid(true) {
		return "", ErrUnavailable
	}
	fd, e := unix.Socket(unix.AF_UNIX, unix.SOCK_STREAM|unix.SOCK_CLOEXEC|unix.SOCK_NONBLOCK, 0)
	if e != nil {
		return "", ErrUnavailable
	}
	closed := false
	defer func() {
		if !closed && unix.Close(fd) != nil {
			out, err = "", ErrUnavailable
		}
	}()
	if !namespace.valid(true) {
		return "", ErrUnavailable
	}
	e = unix.Connect(fd, &unix.SockaddrUnix{Name: controlPath})
	if e == unix.EINPROGRESS || e == unix.EAGAIN {
		poll := []unix.PollFd{{Fd: int32(fd), Events: unix.POLLOUT}}
		for ctx.Err() == nil && time.Now().Before(end) {
			n, pe := unix.Poll(poll, 10)
			if pe == unix.EINTR {
				continue
			}
			if pe != nil {
				return "", ErrUnavailable
			}
			if n == 0 {
				continue
			}
			so, se := unix.GetsockoptInt(fd, unix.SOL_SOCKET, unix.SO_ERROR)
			if se != nil || so != 0 {
				return "", ErrUnavailable
			}
			e = nil
			break
		}
	}
	if e != nil || !namespace.valid(true) {
		return "", ErrUnavailable
	}
	uid, gid, e := peerIdentity(fd)
	if e != nil || uid != 0 || gid != 0 {
		return "", ErrUnavailable
	}
	request := "VWCTL1 STATUS\n"
	if verb == "renew" {
		request = "VWCTL1 RENEW\n"
	}
	if verb == "renewal" {
		request = "VWCTL1 RENEWAL\n"
	}
	if verb == "health" {
		request = "VWCTL1 HEALTH\n"
	}
	if stop {
		request = "VWCTL1 STOP\n"
	}
	framingEnd := time.Now().Add(time.Second)
	if end.Before(framingEnd) {
		framingEnd = end
	}
	stream := controlStream{fd: fd, controlWindow: controlWindow{end: framingEnd, ctx: ctx}}
	if stream.write([]byte(request)) != nil || unix.Shutdown(fd, unix.SHUT_WR) != nil {
		return "", ErrUnavailable
	}
	var raw [65]byte
	n, re := io.ReadFull(stream, raw[:])
	if re != io.EOF && re != io.ErrUnexpectedEOF {
		return "", ErrUnavailable
	}
	reply := string(raw[:n])
	closed = true // no retry after uncertain Close
	if unix.Close(fd) != nil {
		return "", ErrUnavailable
	}
	if ctx.Err() != nil || !time.Now().Before(end) {
		return "", ErrUnavailable
	}
	if !stop {
		if verb == "renew" {
			if reply == "VWCTL1 renewal-pending\n" {
				return reply, nil
			}
			return "", ErrUnavailable
		}
		if verb == "renewal" {
			for _, status := range []string{"idle", "queued", "preparing", "prepared", "applying", "applied", "refused", "failed"} {
				if reply == "VWCTL1 renewal-"+status+"\n" {
					return reply, nil
				}
			}
			return "", ErrUnavailable
		}
		if verb == "health" {
			if validHealthReply(reply) {
				return reply, nil
			}
			return "", ErrUnavailable
		}
		switch reply {
		case "VWCTL1 starting\n", "VWCTL1 owned-running\n", "VWCTL1 retiring\n", "VWCTL1 stopped\n", "VWCTL1 failed\n", "VWCTL1 uncertain\n":
			return reply, nil
		}
		return "", ErrUnavailable
	}
	if reply != "VWCTL1 retirement-pending\n" {
		return "", ErrUnavailable
	}
	s, e := openNativeStoreUntil(ctx, false, end, true)
	if e != nil {
		return "", ErrUnavailable
	}
	defer func() {
		if s.close() != nil {
			out, err = "", ErrUnavailable
		}
	}()
	r, e := s.load()
	if e != nil || !certain(r) {
		return "", ErrUnavailable
	}
	if !s.live() || !namespace.valid(false) {
		return "", ErrUnavailable
	}
	return "VWCTL1 stopped\n", nil
}

type controlBinding struct {
	perm         uint32
	parent, file *held
	name         string
	dev          uint64
	ino          uint64
}
type clientNamespace struct {
	store     *nativeStore
	chain     []controlBinding
	directory *held
	socket    unix.Stat_t
}

// Retained actual handles, including any unknown Close; no GC-based release.
var nativeQueryNamespace *clientNamespace

func controlNamespace(ctx context.Context, end time.Time) (*clientNamespace, error) {
	if nativeQueryNamespace != nil {
		return nil, ErrUnavailable
	}
	s := &nativeStore{ctx: ctx, end: end}
	n := &clientNamespace{store: s}
	nativeQueryNamespace = n
	fd, e := unix.Open("/", unix.O_RDONLY|unix.O_DIRECTORY|unix.O_NOFOLLOW|unix.O_CLOEXEC, 0)
	if e != nil {
		return nil, ErrUnavailable
	}
	s.root = &held{file: os.NewFile(uintptr(fd), "/")}
	s.files = append(s.files, s.root)
	st, e := s.stat(s.root)
	if e != nil || !protection(st, true, 0755) || !s.local(s.root, false) {
		return nil, ErrUnavailable
	}
	p := s.root
	for _, part := range []struct {
		name string
		perm uint32
	}{{"var", 0755}, {"run", 0755}, {"vectivium", 0700}, {"standalone", 0700}} {
		f, e := s.open(p, part.name, true, part.perm)
		if e != nil {
			return nil, ErrUnavailable
		}
		st, e := s.stat(f)
		if e != nil {
			return nil, ErrUnavailable
		}
		n.chain = append(n.chain, controlBinding{parent: p, file: f, name: part.name, dev: uint64(st.Dev), ino: uint64(st.Ino), perm: part.perm})
		p = f
	}
	n.directory = p
	if unix.Fstatat(p.fd(), "control.sock", &n.socket, unix.AT_SYMLINK_NOFOLLOW) != nil || !socketProtection(n.socket) {
		return nil, ErrUnavailable
	}
	return n, nil
}

func (n *clientNamespace) valid(present bool) bool {
	s := n.store
	if !s.live() {
		return false
	}
	for _, b := range n.chain {
		st, e := s.stat(b.file)
		if e != nil || !protection(st, true, b.perm) || uint64(st.Dev) != b.dev || uint64(st.Ino) != b.ino || !s.name(b.parent, b.file, b.name, st) {
			return false
		}
	}
	var named unix.Stat_t
	e := unix.Fstatat(n.directory.fd(), "control.sock", &named, unix.AT_SYMLINK_NOFOLLOW)
	if !present {
		return e == unix.ENOENT
	}
	return e == nil && socketProtection(named) && sameStat(named, n.socket)
}
