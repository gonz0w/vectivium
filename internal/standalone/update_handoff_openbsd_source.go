//go:build openbsd && (amd64 || arm64) && vectivium_standalone_source

package standalone

import (
	"context"
	"os"
	"os/exec"
	"time"

	"golang.org/x/sys/unix"
)

// No inherited lock, credential, permission token or caller-selected executable.
// The new fixed helper independently acquires the root writer and authenticates
// the expected release. Its bounded stdout reports actual ownership only.
func updateAndResumeNative(parent context.Context) (out error) {
	if parent == nil || parent.Err() != nil {
		return ErrUnavailable
	}
	ctx, cancel := context.WithCancel(parent)
	defer cancel()
	s, e := openNativeStoreUntil(ctx, false, time.Now().Add(120*time.Second), false)
	if e != nil {
		return ErrUnavailable
	}
	defer func() {
		if s.close() != nil {
			out = ErrUnavailable
		}
	}()
	r, e := s.load()
	if e != nil || r.phase != stopped || r.staged != "" || s.stoppedEndpointAbsent() != nil {
		return ErrUnavailable
	}
	state := &controlState{phase: "starting", cancel: cancel}
	s.control = state
	c, e := s.controlEndpoint()
	if e != nil {
		return ErrUnavailable
	}
	controlCtx, finish := context.WithCancel(context.Background())
	joined := make(chan bool, 1)
	go func() {
		known := c.serve(controlCtx, state)
		if !known {
			cancel()
		}
		joined <- known
	}()
	s.updateControlFinish, s.updateControlJoined = finish, joined
	return updateResumeLoaded(ctx, s, r)
}

func (s *nativeStore) retireUpdateControl(ctx context.Context) error {
	if s.updateControlFinish == nil || s.updateControlJoined == nil || s.endpoint == nil {
		return ErrUnavailable
	}
	s.updateControlFinish()
	// Retire the old endpoint and drain every admitted request before releasing
	// the writer. An accepted old STOP cancels this same lifetime before birth.
	remaining := time.Until(s.end)
	if remaining <= 0 {
		s.quarantine()
		return ErrUnavailable
	}
	timer := time.NewTimer(remaining)
	defer timer.Stop()
	select {
	case known := <-s.updateControlJoined:
		if !known {
			s.quarantine()
			return ErrUnavailable
		}
	case <-timer.C:
		s.quarantine()
		return ErrUnavailable
	}
	if s.retireEndpoint(s.endpoint) != nil || ctx.Err() != nil || !s.live() {
		return ErrUnavailable
	}
	if s.audit != nil && s.audit.close() != nil {
		s.quarantine()
		return ErrUnavailable
	}
	return nil
}

func (s *nativeStore) handoffUpdatedOwner(ctx context.Context) error {
	m := s.maintenance
	end, windowErr := updateHandoffDeadline(s.end, time.Now())
	if ctx.Err() != nil || m == nil || m.validated == nil || !s.releaseCurrent(m.validated) ||
		windowErr != nil || s.handoff != nil {
		return ErrUnavailable
	}
	raw, e := s.copyHeld(m.manifest, 65536)
	if e != nil {
		return e
	}
	expected := digest(raw)
	var fds [2]int
	if unix.Pipe2(fds[:], unix.O_CLOEXEC) != nil {
		return ErrUnavailable
	}
	reader, e := s.hold(fds[0], "updated-owner-status-reader")
	if e != nil {
		_ = unix.Close(fds[1])
		return e
	}
	writer, e := s.hold(fds[1], "updated-owner-status-writer")
	if e != nil || unix.SetNonblock(reader.fd(), true) != nil {
		return ErrUnavailable
	}
	qfd, e := unix.Kqueue()
	if e != nil {
		return e
	}
	q := &held{file: os.NewFile(uintptr(qfd), "updated-owner-kqueue")}
	s.files = append(s.files, q)
	o := &nativeChild{store: s, queue: q, reaped: true, preparation: true}
	s.handoff = o
	if _, e = unix.FcntlInt(uintptr(qfd), unix.F_SETFD, unix.FD_CLOEXEC); e != nil {
		return ErrUnavailable
	}
	o.cmd = &exec.Cmd{Path: "/usr/local/libexec/vectivium-supervisor",
		Args: []string{"/usr/local/libexec/vectivium-supervisor", "resume-update", expected},
		Env:  []string{"PATH=/usr/bin:/bin:/usr/sbin:/sbin", "LANG=C", "LC_ALL=C", "TZ=UTC"},
		Dir:  "/", Stdout: writer.file}
	// Actual exclusive writer release, not a passed descriptor or receipt. A
	// competing writer makes the new constructor/authentication refuse.
	if !s.releaseCurrent(m.validated) || s.lock.close() != nil {
		s.quarantine()
		return ErrUnavailable
	}
	attempted, birthErr := o.start(ctx, end, m.validated.Expires)
	if writer.close() != nil {
		o.uncertain = true
	}
	if !attempted {
		o.rejectBirth()
		return ErrUnavailable
	}
	if birthErr != nil || o.cmd.Process == nil || o.cmd.Process.Pid <= 1 {
		s.quarantine()
		return ErrUnavailable
	}
	var ev unix.Kevent_t
	unix.SetKevent(&ev, o.cmd.Process.Pid, unix.EVFILT_PROC, unix.EV_ADD|unix.EV_ENABLE|unix.EV_ONESHOT)
	ev.Fflags = unix.NOTE_EXIT
	zero := unix.NsecToTimespec(0)
	if _, e = unix.Kevent(q.fd(), []unix.Kevent_t{ev}, nil, &zero); e != nil {
		o.uncertain = true
	}
	want := []byte("VWUPDATED1 " + expected + "\n")
	got := make([]byte, len(want)+1)
	used := 0
	for {
		now := time.Now()
		done, pollErr := o.poll()
		if pollErr != nil {
			o.uncertain = true
		}
		if done {
			o.sealed = true
			waitErr := o.cmd.Wait()
			o.reaped = o.cmd.ProcessState != nil && o.cmd.ProcessState.Pid() == o.cmd.Process.Pid
			if waitErr != nil || !o.reaped || o.uncertain || q.close() != nil {
				s.quarantine()
			}
			return ErrUnavailable // no retry or old-image fallback
		}
		if ctx.Err() != nil || o.uncertain || !now.Before(end) {
			o.beginStop(now, s.end)
		}
		if !o.origin.IsZero() {
			_ = o.acmeRetireStep(now)
			if !o.live(now) {
				s.quarantine()
				return ErrUnavailable
			}
		} else {
			n, re := unix.Read(reader.fd(), got[used:])
			if re != unix.EINTR && re != unix.EAGAIN && re != unix.EWOULDBLOCK {
				if re != nil || n <= 0 || used+n > len(want) {
					o.uncertain = true
				} else {
					used += n
				}
			}
			if used == len(want) {
				if string(got[:used]) != string(want) || !birthCurrent(ctx, end, m.validated.Expires) {
					o.uncertain = true
				} else {
					// Positive handoff intentionally leaves this authenticated
					// helper alive. No consuming Wait/retirement is claimed.
					o.sealed, s.handoffDone = true, true
					if reader.close() != nil || q.close() != nil {
						s.quarantine()
						return ErrUnavailable
					}
					return nil
				}
			}
		}
		time.Sleep(time.Millisecond)
	}
}

func (s *nativeStore) acknowledgeUpdatedOwner(ctx context.Context) error {
	if s.updatedExpected == "" {
		return nil
	}
	if s.control == nil {
		return ErrUnavailable
	}
	c := s.control
	c.Lock()
	defer c.Unlock()
	if ctx.Err() != nil || c.explicitStop || c.stopping || !s.live() {
		return ErrUnavailable
	}
	raw := []byte("VWUPDATED1 " + s.updatedExpected + "\n")
	if n, e := os.Stdout.Write(raw); e != nil || n != len(raw) {
		return ErrUnavailable
	}
	s.updatedExpected = "" // observation once; not a transferable allow record
	return nil
}
