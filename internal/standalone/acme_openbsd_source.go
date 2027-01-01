//go:build openbsd && (amd64 || arm64) && vectivium_standalone_source

package standalone

import (
	"bytes"
	"context"
	"encoding/json"
	"fmt"
	"io"
	"os"
	"os/exec"
	"os/signal"
	"sort"
	"syscall"
	"time"

	"github.com/gonz0w/vectivium/internal/plan"

	"golang.org/x/sys/unix"
)

type nativeACME struct {
	files                    *acmeFiles
	slot, public, challenges *held
	server, client           *nativeChild
	reader, writer           *held
	outputEOF                bool
	clientExit               int
}

// Only initial commissioning with an actually absent public.pem and explicit
// ACME policy can use the existing maintenance acquisition window. There is no
// fake certificate or synthesized model. All other setup keeps its4s origin.
func (s *nativeStore) initialCertificateWindow(origin time.Time) error {
	if !s.live() || !time.Now().Before(origin.Add(4*time.Second)) {
		return ErrUnavailable
	}
	var st unix.Stat_t
	if e := unix.Fstatat(s.inputDir.fd(), "public.pem", &st, unix.AT_SYMLINK_NOFOLLOW); e == nil {
		return nil
	} else if e != unix.ENOENT {
		return ErrUnavailable
	}
	model, e := s.readFile(s.inputDir, "model.json", 65536)
	if e != nil {
		return e
	}
	m, e := plan.ParseStandaloneSource(model)
	if e != nil || s.openMaintenance() != nil {
		return ErrUnavailable
	}
	raw, e := s.readFile(s.maintenance.config, "certificate.json", 65536)
	if e != nil {
		return e
	}
	p, e := parseCertificatePolicy(raw, m.Names())
	if e != nil || p.Mode != "acme-http-01" {
		return ErrUnavailable
	}
	if _, e = p.acmeConfiguration(model, 1); e != nil {
		return e
	}
	roots, e := s.readFile(s.maintenance.config, "frontend-roots.pem", 32768)
	if e != nil || digest(roots) != p.RootsSHA256 {
		return ErrUnavailable
	}
	s.certificatePolicy, s.certificatePolicyBytes, s.certificateRoots = p, bytes.Clone(raw), bytes.Clone(roots)
	s.certificateChecked, s.initialACME = true, true
	s.acmeOrigin = origin // s.end stays the original4s until actual production
	return nil
}

func (a *nativeACME) terminal() bool {
	for _, o := range []*nativeChild{a.server, a.client} {
		if o != nil && (!o.reaped || !o.sealed || o.uncertain || o.queue.fd() >= 0) {
			return false
		}
	}
	return a.client == nil || a.outputEOF
}

// A pipe EOF establishes closure of the inherited writer copies, not a general
// process/resource census. Exact stock8.0 executable/dependency/stdio coverage
// remains a required qualification of this fixed nonverbose acme-client path.
func (a *nativeACME) outputClosed() (bool, error) {
	if a.outputEOF {
		return true, nil
	}
	if a.reader.fd() < 0 || a.writer.fd() >= 0 {
		return false, ErrUnavailable
	}
	var raw [1]byte
	n, e := unix.Read(a.reader.fd(), raw[:])
	if e == unix.EINTR || e == unix.EAGAIN || e == unix.EWOULDBLOCK {
		return false, nil
	}
	if e != nil || n != 0 { // unexpected stdout is never retained/logged
		return false, ErrUnavailable
	}
	if a.reader.close() != nil {
		return false, ErrUnavailable
	}
	a.outputEOF = true
	return true, nil
}

// A retained partial slot is an interruption barrier, not a completed attempt
// merely because no parent is visible. No slot/key/challenge is ever reclaimed.
func (s *nativeStore) acmeHistory(parent *held) (int, error) {
	names, e := s.names(parent, maxGenerations+2)
	if e != nil && e != io.EOF || len(names) > maxGenerations+1 {
		return 0, ErrUnavailable
	}
	sort.Strings(names)
	var policy []byte
	if len(names) != 0 {
		if names[len(names)-1] != "policy" {
			return 0, ErrUnavailable
		}
		policy, e = s.readFile(parent, "policy", 65)
		if e != nil || len(policy) != 65 || policy[64] != '\n' || !identifier(string(policy[:64])) {
			return 0, ErrUnavailable
		}
	}
	count := 0
	for _, name := range names {
		if name == "policy" {
			continue
		}
		count++
		if name != fmt.Sprintf("%02d", count) {
			return 0, ErrUnavailable
		}
		d, e := s.open(parent, name, true, 0700)
		if e != nil {
			return 0, e
		}
		intent, e := s.readFile(d, "intent", 65)
		if e != nil || !bytes.Equal(intent, policy) {
			return 0, ErrUnavailable
		}
		entries, e := s.names(d, 7)
		sort.Strings(entries)
		if e != nil && e != io.EOF {
			return 0, ErrUnavailable
		}
		if fmt.Sprint(entries) == "[chain.pem client.conf complete httpd.conf intent public]" {
			complete, e := s.readFile(d, "complete", 65)
			if e != nil || len(complete) != 65 || complete[64] != '\n' || !identifier(string(complete[:64])) {
				return 0, ErrUnavailable
			}
		} else if fmt.Sprint(entries) == "[client.conf httpd.conf intent public refused]" || fmt.Sprint(entries) == "[chain.pem client.conf httpd.conf intent public refused]" {
			refused, e := s.readFile(d, "refused", 16)
			if e != nil || string(refused) != "VWACME1-REFUSED\n" {
				return 0, ErrUnavailable
			}
		} else {
			return 0, ErrUnavailable
		}
		for _, config := range []string{"client.conf", "httpd.conf"} {
			if _, e = s.readFile(d, config, 32768); e != nil {
				return 0, e
			}
		}
		if entries[0] == "chain.pem" {
			if _, e = s.readMode(d, "chain.pem", 65536, 0444); e != nil {
				return 0, e
			}
		}
		public, e := s.open(d, "public", true, 0755)
		if e != nil {
			return 0, e
		}
		entries, e = s.namesMode(public, 2, 0755)
		if e != nil && e != io.EOF || fmt.Sprint(entries) != "[challenges]" {
			return 0, ErrUnavailable
		}
		challenges, e := s.open(public, "challenges", true, 0755)
		if e != nil {
			return 0, e
		}
		entries, e = s.namesMode(challenges, 1, 0755)
		if e != nil && e != io.EOF || len(entries) != 0 {
			return 0, ErrUnavailable
		}
		if challenges.close() != nil || public.close() != nil {
			s.quarantine()
			return 0, ErrUnavailable
		}
		if d.close() != nil {
			s.quarantine()
			return 0, ErrUnavailable
		}
	}
	return count, nil
}

func (s *nativeStore) claimACME(p *certificatePolicy, model []byte) (result *acmeFiles, out error) {
	if !s.live() || s.openMaintenance() != nil || s.acme != nil && !s.acme.terminal() {
		return nil, ErrUnavailable
	}
	if !time.Now().Before(s.end.Add(-4 * time.Second)) {
		return nil, ErrUnavailable
	}
	if s.generationRoom(nil, maintenanceReserve) != nil {
		return nil, ErrUnavailable
	}
	m := s.maintenance
	count, e := s.acmeHistory(m.attempts)
	if e != nil || count >= maxGenerations {
		return nil, ErrUnavailable
	}
	f, e := p.acmeConfiguration(model, count+1)
	if e != nil {
		return nil, e
	}
	// Account identity is scoped to the explicit issuer, not mutable known
	// revocations or route membership. Those remain freshly admitted root policy.
	policy, e := json.Marshal(struct {
		Version         int
		IssuerDirectory string
	}{1, p.IssuerDirectory})
	if e != nil {
		return nil, ErrUnavailable
	}
	want := []byte(digest(policy) + "\n")
	var st unix.Stat_t
	if e = unix.Fstatat(m.attempts.fd(), "policy", &st, unix.AT_SYMLINK_NOFOLLOW); e == unix.ENOENT && count == 0 {
		if _, e = s.writeNew(m.attempts, "policy", want); e != nil {
			return nil, e
		}
	} else if e != nil {
		return nil, ErrUnavailable
	}
	prior, e := s.readFile(m.attempts, "policy", 65)
	if e != nil || !bytes.Equal(prior, want) {
		return nil, ErrUnavailable // never use an account for a different issuer
	}
	slot, e := s.mkdir(m.attempts, fmt.Sprintf("%02d", count+1))
	if e != nil {
		return nil, e
	}
	a := &nativeACME{files: f, slot: slot}
	s.acme = a // retain partial actual anchors on every later failure
	defer func() {
		if out != nil {
			s.quarantine()
		}
	}()
	if _, e = s.writeNew(slot, "intent", want); e != nil {
		return nil, e
	}
	for name, raw := range map[string][]byte{"client.conf": f.client, "httpd.conf": f.server} {
		if _, e = s.writeNew(slot, name, raw); e != nil {
			return nil, e
		}
	}
	a.public, e = s.mkdir(slot, "public")
	if e != nil {
		return nil, e
	}
	a.challenges, e = s.mkdir(a.public, "challenges")
	if e != nil {
		return nil, e
	}
	for _, d := range []*held{a.public, a.challenges} {
		if unix.Fchmod(d.fd(), 0755) != nil || unix.Fsync(d.fd()) != nil {
			s.quarantine()
			return nil, ErrUnavailable
		}
	}
	if unix.Fsync(slot.fd()) != nil {
		s.quarantine()
		return nil, ErrUnavailable
	}
	return f, nil
}

// These two actual command objects are distinct from s.process (HAProxy).
// Their parent Wait/normal graceful shutdown is source evidence only: exact8.0
// privilege-separated descendant/resource closure still requires qualification.
func (s *nativeStore) startACME(ctx context.Context, f *acmeFiles, client bool) (*nativeChild, error) {
	if ctx.Err() != nil || !s.live() || signal.Ignored(syscall.SIGCHLD) {
		return nil, ErrUnavailable
	}
	qfd, e := unix.Kqueue()
	if e != nil {
		return nil, ErrUnavailable
	}
	q := &held{file: os.NewFile(uintptr(qfd), "standalone-original-acme-kqueue")}
	s.files = append(s.files, q)
	o := &nativeChild{store: s, queue: q, reaped: true, preparation: true}
	if client {
		s.acme.client = o
	} else {
		s.acme.server = o
	}
	if _, e = unix.FcntlInt(uintptr(qfd), unix.F_SETFD, unix.FD_CLOEXEC); e != nil {
		s.quarantine()
		return o, ErrUnavailable
	}
	flags := []string{"/usr/sbin/httpd", "-d", "-f", f.base + "/httpd.conf"}
	if client {
		flags = []string{"/usr/sbin/acme-client", "-f", f.base + "/client.conf", "vectivium"}
	}
	o.cmd = &exec.Cmd{Path: flags[0], Args: flags, Env: []string{"PATH=/usr/bin:/bin:/usr/sbin:/sbin", "LANG=C", "LC_ALL=C", "TZ=UTC"}, Dir: "/"}
	if client {
		var fds [2]int
		if unix.Pipe2(fds[:], unix.O_CLOEXEC) != nil {
			return o, ErrUnavailable
		}
		a := s.acme
		a.reader, e = s.hold(fds[0], "acme-output-reader")
		if e != nil {
			_ = unix.Close(fds[1])
			return o, ErrUnavailable
		}
		a.writer, e = s.hold(fds[1], "acme-output-writer")
		if e != nil || unix.SetNonblock(a.reader.fd(), true) != nil {
			return o, ErrUnavailable
		}
		o.cmd.Stdout = a.writer.file // actual file, no Go copier goroutine
	}
	// No raw diagnostic/credential log. Stderr remains the fixed /dev/null.
	attempted, e := o.start(ctx, s.end.Add(-4*time.Second), 0)
	if client && s.acme.writer.close() != nil {
		o.uncertain = true
	}
	if !attempted {
		o.rejectBirth()
		return o, ErrUnavailable
	}
	if e != nil || o.uncertain || o.cmd.Process == nil || o.cmd.Process.Pid <= 1 {
		o.uncertain = true
		return o, ErrUnavailable
	}
	var ev unix.Kevent_t
	unix.SetKevent(&ev, o.cmd.Process.Pid, unix.EVFILT_PROC, unix.EV_ADD|unix.EV_ENABLE|unix.EV_ONESHOT)
	ev.Fflags = unix.NOTE_EXIT
	zero := unix.NsecToTimespec(0)
	if _, e = unix.Kevent(q.fd(), []unix.Kevent_t{ev}, nil, &zero); e != nil {
		o.uncertain = true
		return o, ErrUnavailable
	}
	return o, nil
}

func (o *nativeChild) finishACME(client bool) (bool, error) {
	if o == nil || o.reaped || o.sealed {
		return false, ErrUnavailable
	}
	done, e := o.poll()
	if e != nil || !done {
		return false, e
	}
	o.sealed = true // no later signal, even after Wait reports an error
	waitErr := o.cmd.Wait()
	state := o.cmd.ProcessState
	known := state != nil && state.Pid() == o.cmd.Process.Pid
	if waitErr != nil {
		exit, ok := waitErr.(*exec.ExitError)
		known = known && ok && exit.ProcessState == state
	}
	o.reaped = known
	closeErr := o.queue.close()
	code := -1
	if known {
		code = state.ExitCode()
	}
	if !known || o.uncertain || o.kill || closeErr != nil ||
		(!client && code != 0) || (client && (o.term || code < 0 || code > 2)) {
		o.uncertain = true
		return true, ErrUnavailable
	}
	if client {
		o.store.acme.clientExit = code
	}
	return true, nil
}

func (s *nativeStore) runACME(ctx context.Context, f *acmeFiles) error {
	if s.acme == nil || s.acme.files != f {
		return ErrUnavailable
	}
	a := s.acme
	var failure stopClock
	_, e := s.startACME(ctx, f, false)
	failed := e != nil
	if !failed {
		_, e = s.startACME(ctx, f, true)
		failed = e != nil
	}
	for {
		now := time.Now()
		// Reserve the last4s of the original preparation window for retiring
		// actual actors, rather than first noticing timeout after it is spent.
		if ctx.Err() != nil || !now.Before(s.end.Add(-4*time.Second)) {
			failed = true
		}
		if failed {
			limit := s.end
			if s.control != nil {
				if stop := s.control.deadline(); !stop.IsZero() && stop.Before(limit) {
					limit = stop
				}
			}
			failure.begin(now, limit)
			if !failure.live(now) {
				s.quarantine()
				return ErrUnavailable
			}
		}
		// Cache HAProxy's actual event for its outer sole Wait; never consume it
		// or replace s.process while acquiring a certificate.
		if original := s.process; original != nil && !original.preparation && !original.reaped {
			done, pe := original.poll()
			if pe != nil || done {
				failed = true
			}
			if failed {
				original.beginStop(now, failure.end)
				if s.control != nil {
					s.control.retiring(original.end)
				}
				if !original.acmeRetireStep(now) {
					failed = true
				}
			}
		}
		for _, o := range []*nativeChild{a.client, a.server} {
			if o == nil || o.sealed {
				continue
			}
			if o.cmd == nil || o.cmd.Process == nil {
				failed = true
				continue
			}
			done, pe := o.finishACME(o == a.client)
			if pe != nil {
				failed = true
			}
			if done {
				if o == a.server && (a.client == nil || !a.client.sealed || !a.outputEOF) {
					failed = true
				}
				continue
			}
			if failed || o == a.server && a.client != nil && a.client.sealed && a.outputEOF {
				o.beginStop(now, s.end)
			}
			if !o.origin.IsZero() {
				if !o.acmeRetireStep(now) {
					failed = true
				}
			}
		}
		if a.client != nil && a.client.sealed && a.client.reaped && !a.outputEOF {
			if _, e := a.outputClosed(); e != nil {
				failed = true
			}
		}
		spent := true
		for _, o := range []*nativeChild{a.server, a.client} {
			if o != nil && (!o.sealed || !o.reaped) || o == a.client && o != nil && !a.outputEOF {
				spent = false
			}
		}
		if spent {
			if failed {
				return ErrUnavailable
			}
			if !a.terminal() {
				return ErrUnavailable
			}
			if a.clientExit != 0 {
				return errACMERefused
			}
			return nil
		}
		// An uncertain Start/Wait may leave no signalable original object.
		// Retain it and its evidence rather than manufacturing cleanup.
		if !time.Now().Before(s.end) {
			s.quarantine()
			return ErrUnavailable
		}
		time.Sleep(10 * time.Millisecond)
	}
}

// May signal only this original still-unreaped object. The service object's
// exit event remains cached for the outer sole Wait. No descendant PID is used.
func (o *nativeChild) acmeRetireStep(now time.Time) bool {
	if o.sealed || o.reaped || o.cmd == nil || o.cmd.Process == nil || !o.live(now) {
		return false
	}
	if !o.term && !o.exitObserved {
		o.term = true
		if o.cmd.Process.Signal(syscall.SIGTERM) != nil {
			o.uncertain = true
		}
	}
	if !now.Before(o.killAt) && !o.kill && !o.exitObserved {
		o.kill = true
		if o.cmd.Process.Signal(syscall.SIGKILL) != nil {
			o.uncertain = true
		}
	}
	return !o.uncertain && !o.kill
}

func (s *nativeStore) readACME(f *acmeFiles) ([]byte, error) {
	if s.acme == nil || s.acme.files != f || !s.acme.terminal() || !s.live() {
		return nil, ErrUnavailable
	}
	names, e := s.names(s.acme.slot, 7)
	sort.Strings(names)
	if e != nil && e != io.EOF || fmt.Sprint(names) != "[chain.pem client.conf httpd.conf intent public]" {
		return nil, ErrUnavailable
	}
	names, e = s.namesMode(s.acme.challenges, 1, 0755)
	if e != nil && e != io.EOF || len(names) != 0 {
		return nil, ErrUnavailable
	}
	if _, e = s.readFile(s.maintenance.config, "account.pem", 16384); e != nil {
		return nil, e
	}
	chain, e := s.readMode(s.acme.slot, "chain.pem", 65536, 0444)
	if e != nil {
		return nil, e
	}
	key, e := s.readFile(s.maintenance.config, "domain.pem", 16384)
	if e != nil {
		return nil, e
	}
	return append(append(bytes.Clone(chain), '\n'), key...), nil
}

func (s *nativeStore) finishACME(f *acmeFiles, public []byte) error {
	if s.acme == nil || s.acme.files != f || !s.acme.terminal() || !s.live() {
		return ErrUnavailable
	}
	_, e := s.writeNew(s.acme.slot, "complete", []byte(digest(public)+"\n"))
	if e != nil {
		return e
	}
	for _, d := range []*held{s.acme.challenges, s.acme.public, s.acme.slot} {
		if d.close() != nil {
			s.quarantine()
			return ErrUnavailable
		}
	}
	return nil
}

// A known negative tool outcome does not invalidate a still-valid HAProxy
// generation. Retain bounded partial material and an immutable negative result;
// unknown writers, challenge residue, extra files or failed writes still refuse.
func (s *nativeStore) refuseACME(f *acmeFiles) error {
	if s.acme == nil || s.acme.files != f || !s.acme.terminal() || !s.live() {
		return ErrUnavailable
	}
	a := s.acme
	names, e := s.names(a.slot, 7)
	sort.Strings(names)
	if e != nil && e != io.EOF ||
		(fmt.Sprint(names) != "[client.conf httpd.conf intent public]" &&
			fmt.Sprint(names) != "[chain.pem client.conf httpd.conf intent public]") {
		return ErrUnavailable
	}
	if names[0] == "chain.pem" {
		if _, e = s.readMode(a.slot, "chain.pem", 65536, 0444); e != nil {
			return e
		}
	}
	names, e = s.namesMode(a.challenges, 1, 0755)
	if e != nil && e != io.EOF || len(names) != 0 {
		return ErrUnavailable
	}
	for _, name := range []string{"account.pem", "domain.pem"} {
		var st unix.Stat_t
		e := unix.Fstatat(s.maintenance.config.fd(), name, &st, unix.AT_SYMLINK_NOFOLLOW)
		if e == unix.ENOENT {
			continue // early ordinary CA/config rejection can precede keys
		}
		if e != nil {
			return ErrUnavailable
		}
		if _, e = s.readFile(s.maintenance.config, name, 16384); e != nil {
			return e
		}
	}
	if _, e = s.writeNew(a.slot, "refused", []byte("VWACME1-REFUSED\n")); e != nil {
		return e
	}
	for _, d := range []*held{a.challenges, a.public, a.slot} {
		if d.close() != nil {
			s.quarantine()
			return ErrUnavailable
		}
	}
	return nil
}
