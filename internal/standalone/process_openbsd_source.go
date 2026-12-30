//go:build openbsd && vectivium_standalone_source

package standalone

import (
	"context"
	"os"
	"os/exec"
	"os/signal"
	"syscall"
	"time"

	"golang.org/x/sys/unix"
)

// This adapts the paired original-child ownership algorithm, without importing
// paired state or a supplied process/PID. It is private and never called by tests.
type nativeChild struct {
	store                      *nativeStore
	material                   *materialWindow
	cmd                        *exec.Cmd
	queue                      *held
	reaped, sealed, term, kill bool
	stopClock
	uncertain                 bool
	preparation               bool
	exitObserved, renewalStop bool
	policyStop                bool
	updateStop                bool
}

func (s *nativeStore) validate(ctx context.Context, c *candidate) (bool, error) {
	if ctx == nil || ctx.Err() != nil || !s.live() {
		return true, ErrUnavailable
	}
	w, err := s.inspectMaterial(c)
	if err != nil {
		return true, ErrUnavailable
	}
	s.material = w
	known, e := s.runChild(ctx, c, true)
	return known, e
}
func (s *nativeStore) serve(ctx context.Context, c *candidate) (bool, error) {
	w, err := s.inspectMaterial(c)
	if err != nil {
		return !s.uncertain, errPolicyWithdrawal
	}
	s.material = w
	if s.prepareScheduledUpdate(ctx) != nil {
		return !s.uncertain, errPolicyWithdrawal // no child/recovery for a bad pin
	}
	known, e := s.runChild(ctx, c, false)
	if known && s.process != nil && s.process.policyStop && ctx.Err() == nil && !s.uncertain {
		return true, errPolicyWithdrawal
	}
	if known && s.process != nil && s.process.updateStop && ctx.Err() == nil && !s.uncertain {
		return true, errScheduledUpdate
	}
	// An unrequested clean exit is also a service failure, not a stop request.
	if known && s.renewal != nil && s.process.renewalStop && ctx.Err() == nil && !s.uncertain {
		return true, nil // known intentional renewal retirement, not an incident
	}
	if known && e == nil && ctx.Err() == nil {
		e = ErrUnavailable
	}
	return known, e
}

// Only admission of an actual engine child replaces the active window.
// Checking a saved renewal must not change the current service's lifetime.
func (s *nativeStore) inspectMaterial(c *candidate) (materialWindow, error) {
	var w materialWindow
	if s.checkCertificatePolicy(c) != nil || w.validate(c, s.certificateRoots, time.Now()) != nil {
		return materialWindow{}, ErrUnavailable
	}
	return w, nil
}

func (s *nativeStore) runChild(ctx context.Context, c *candidate, validation bool) (bool, error) {
	kind := ownedServe
	if validation {
		kind = ownedValidate
	}
	return s.runOwned(ctx, c, kind)
}

type ownedKind uint8

const (
	ownedValidate ownedKind = iota
	ownedServe
	ownedEnable
	ownedEnabled
	ownedReleaseVerify
	ownedPackageUpdate
)

func (s *nativeStore) selected() record { return s.latest }
func (s *nativeStore) enable(ctx context.Context) (bool, error) {
	return s.runOwned(ctx, nil, ownedEnable)
}
func (s *nativeStore) enabled(ctx context.Context) (bool, error) {
	return s.runOwned(ctx, nil, ownedEnabled)
}

// Closed native commands share the original owner. No supplied argv/path,
// PID, callback or public command runner exists.
func (s *nativeStore) runOwned(ctx context.Context, c *candidate, kind ownedKind) (bool, error) {
	if ctx == nil || ctx.Err() != nil || !s.live() || signal.Ignored(syscall.SIGCHLD) || s.process != nil && !s.process.reaped {
		return true, ErrUnavailable
	}
	validation := kind != ownedServe
	commandEnd := s.end
	if kind == ownedValidate {
		// Maintenance's separate window must not expand the existing four-
		// second HAProxy validator cap or renew an earlier startup origin.
		if cap := time.Now().Add(4 * time.Second); cap.Before(commandEnd) {
			commandEnd = cap
		}
	}
	var extras []*os.File
	var flags []string
	switch kind {
	case ownedValidate, ownedServe:
		config, e := s.config(c)
		if e != nil {
			return true, e
		}
		if !s.admitEngine() {
			// A changed privilege boundary is not a process crash. Never
			// spend a recovery attempt starting under the same conflict.
			return !s.uncertain, errPolicyWithdrawal
		}
		extras = []*os.File{config.file}
		flags = []string{"/usr/local/sbin/haproxy", "-db", "-f", "/dev/fd/3"}
		if kind == ownedValidate {
			flags[1] = "-c"
		}
	case ownedEnable:
		flags = []string{"/usr/sbin/rcctl", "enable", "vectivium"}
	case ownedEnabled:
		flags = []string{"/usr/sbin/rcctl", "get", "vectivium", "status"}
	case ownedReleaseVerify:
		m := s.maintenance
		if m == nil || m.key.fd() < 0 || m.signature.fd() < 0 || m.manifest.fd() < 0 {
			return true, ErrUnavailable
		}
		extras = []*os.File{m.key.file, m.signature.file, m.manifest.file}
		flags = []string{"/usr/bin/signify", "-V", "-q", "-p", "/dev/fd/3", "-x", "/dev/fd/4", "-m", "/dev/fd/5"}
	case ownedPackageUpdate:
		m := s.maintenance
		if m == nil || m.validated == nil || m.attempt == nil {
			return true, ErrUnavailable
		}
		flags = []string{"/usr/sbin/pkg_add", "-I", "-r"}
		for _, p := range m.validated.Packages {
			flags = append(flags, "/var/db/vectivium/maintenance/incoming/updates/"+p.Name)
		}
	default:
		return true, ErrUnavailable
	}
	qfd, e := unix.Kqueue()
	if e != nil {
		return true, ErrUnavailable
	}
	q := &held{file: os.NewFile(uintptr(qfd), "standalone-original-child-kqueue")}
	s.files = append(s.files, q)
	if _, e = unix.FcntlInt(uintptr(qfd), unix.F_SETFD, unix.FD_CLOEXEC); e != nil {
		s.quarantine()
		return false, ErrUnavailable
	}
	o := &nativeChild{store: s, queue: q, reaped: true, preparation: validation}
	if kind == ownedServe || kind == ownedValidate {
		o.material = &s.material
	}
	s.process = o
	childPath := "PATH=/usr/bin:/bin:/usr/local/bin"
	if kind == ownedEnable || kind == ownedEnabled || kind == ownedReleaseVerify || kind == ownedPackageUpdate {
		childPath = "PATH=/usr/bin:/bin:/usr/sbin:/sbin"
	}
	o.cmd = &exec.Cmd{Path: flags[0], Args: flags, ExtraFiles: extras, Env: []string{childPath, "LANG=C", "LC_ALL=C", "TZ=UTC"}, Dir: "/"}
	if kind == ownedPackageUpdate {
		o.cmd.Env = append(o.cmd.Env, "PKG_PATH=/var/db/vectivium/maintenance/incoming/updates")
	}
	// Nil standard streams use owned /dev/null files, no Go copy goroutines,
	// raw candidate diagnostics or credential/request output.
	if !s.live() || ctx.Err() != nil || validation && !time.Now().Before(commandEnd) || kind == ownedPackageUpdate && !s.releaseCurrent(s.maintenance.validated) {
		return o.rejectBirth()
	}
	if kind == ownedServe && s.updatedExpected != "" && !s.releaseCurrent(s.maintenance.validated) {
		return o.rejectBirth()
	}
	expires := int64(0)
	if kind == ownedPackageUpdate {
		expires = s.maintenance.validated.Expires
	}
	if kind == ownedServe && s.updatedExpected != "" {
		expires = s.maintenance.validated.Expires
	}
	attempted, birthErr := o.start(ctx, commandEnd, expires)
	if !attempted {
		return o.rejectBirth()
	}
	if birthErr != nil || o.cmd.Process == nil || o.cmd.Process.Pid <= 1 {
		s.quarantine()
		return false, ErrUnavailable
	}
	var ev unix.Kevent_t
	unix.SetKevent(&ev, o.cmd.Process.Pid, unix.EVFILT_PROC, unix.EV_ADD|unix.EV_ENABLE|unix.EV_ONESHOT)
	ev.Fflags = unix.NOTE_EXIT
	zero := unix.NsecToTimespec(0)
	if _, e = unix.Kevent(q.fd(), []unix.Kevent_t{ev}, nil, &zero); e != nil {
		o.uncertain = true
		o.beginStop(time.Now(), commandEnd)
	}
	if !validation && s.control != nil && !o.uncertain {
		if s.acknowledgeUpdatedOwner(ctx) != nil {
			o.uncertain = true
			o.beginStop(time.Now(), commandEnd)
		}
		if !o.uncertain {
			s.control.set("owned-running")
		}
		if s.audit != nil && !o.uncertain {
			_ = s.audit.emit(auditRunning)
		}
	}
	for {
		if !validation {
			s.scheduleOwnedMaintenance(ctx, o)
			s.prepareOwnedRenewal(ctx, c, o)
		}
		now := time.Now()
		if ctx.Err() != nil || validation && !now.Before(commandEnd) {
			limit := time.Time{}
			if validation {
				limit = commandEnd
			}
			o.beginStop(now, limit)
		}
		if !o.origin.IsZero() {
			if !validation && s.control != nil {
				s.control.retiring(o.end)
			}
			if !o.live(now) {
				s.quarantine()
				return false, ErrUnavailable
			}
			if !o.term && !o.exitObserved {
				o.term = true
				if !validation && s.audit != nil {
					_ = s.audit.emit(auditRetiring)
				}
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
		}
		done, pollErr := o.poll()
		if pollErr != nil {
			o.uncertain = true
			limit := time.Time{}
			if validation {
				limit = commandEnd
			}
			o.beginStop(now, limit)
		}
		if done {
			o.sealed = true // revoke every signal before the sole consuming wait
			waitErr := o.cmd.Wait()
			state := o.cmd.ProcessState
			known := state != nil && state.Pid() == o.cmd.Process.Pid
			if waitErr != nil {
				exit, ok := waitErr.(*exec.ExitError)
				known = known && ok && exit.ProcessState == state
			}
			o.reaped = known
			if !validation {
				if o.origin.IsZero() {
					s.end = now.Add(4 * time.Second)
				} else {
					s.end = o.end
				}
			}
			completionEnd := s.end
			if validation {
				completionEnd = commandEnd
			}
			if !known || o.uncertain || !time.Now().Before(completionEnd) {
				if !validation && s.control != nil {
					s.control.set("uncertain")
				}
				s.quarantine()
				return false, ErrUnavailable
			}
			if o.queue.close() != nil {
				if !validation && s.control != nil {
					s.control.set("uncertain")
				}
				s.quarantine()
				return false, ErrUnavailable
			}
			if !validation && s.control != nil {
				s.control.childTerminal(waitErr != nil || ctx.Err() == nil)
			}
			if waitErr != nil {
				return true, ErrUnavailable
			}
			return true, nil
		}
		time.Sleep(10 * time.Millisecond)
	}
}

// Runs in the original service loop; there is no timer goroutine, second root
// writer or credential exposure. Time/policy come from the admitted current
// snapshot. Missing optional policy preserves manually provisioned operation.
func (s *nativeStore) scheduleOwnedMaintenance(ctx context.Context, o *nativeChild) {
	if !o.origin.IsZero() || o.sealed {
		return
	}
	now := time.Now()
	due, err := s.material.renew(now, s.certificatePolicy != nil && s.control != nil)
	if err != nil {
		o.policyStop = true
		o.beginStop(now, time.Time{})
		return
	}
	// Keep a due one-shot update ahead of automatic renewal.
	s.scheduleOwnedUpdate(ctx, o)
	if due && o.origin.IsZero() && !o.exitObserved {
		s.control.scheduledRenewal(now)
	}
}

func (o *nativeChild) beginStop(now, limit time.Time) {
	if o.sealed {
		return
	}
	if o.store.control != nil {
		end := o.store.control.deadline()
		if !end.IsZero() && (limit.IsZero() || end.Before(limit)) {
			limit = end
		}
	}
	o.stopClock.begin(now, limit)
}
func (o *nativeChild) poll() (bool, error) {
	if o.sealed || o.reaped || o.cmd == nil || o.cmd.Process == nil || o.queue.fd() < 0 {
		return false, ErrUnavailable
	}
	if o.exitObserved {
		return true, nil
	}
	var events [1]unix.Kevent_t
	zero := unix.NsecToTimespec(0)
	n, e := unix.Kevent(o.queue.fd(), nil, events[:], &zero)
	if e != nil {
		return false, e
	}
	if n == 0 {
		return false, nil
	}
	v := events[0]
	if n != 1 || v.Ident != uint64(o.cmd.Process.Pid) || v.Filter != unix.EVFILT_PROC || v.Flags&unix.EV_ERROR != 0 || v.Fflags&unix.NOTE_EXIT == 0 {
		return false, ErrUnavailable
	}
	o.exitObserved = true
	return true, nil
}

// Only this actual command object can attempt birth. The same mutex used to
// accept control STOP spans the final check and Start, with no preparation in it.
func (o *nativeChild) start(ctx context.Context, commandEnd time.Time, expires int64) (bool, error) {
	c := o.store.control
	if c != nil {
		if !c.admitBirth(ctx) {
			return false, ErrUnavailable
		}
		defer c.finishBirth()
	}
	if o.material != nil && !o.material.current(time.Now()) {
		o.policyStop = true
		return false, ErrUnavailable
	}
	if !birthCurrent(ctx, commandEnd, expires) || !o.store.live() {
		return false, ErrUnavailable
	}
	o.reaped = false // any attempted Start failure retains uncertain birth
	return true, o.cmd.Start()
}
func (o *nativeChild) rejectBirth() (bool, error) {
	// This path is strictly before Start; consume only our unused queue.
	if !o.reaped || o.sealed || o.queue == nil || o.queue.close() != nil {
		o.store.quarantine()
		return false, ErrUnavailable
	}
	o.sealed = true
	return true, ErrUnavailable
}
