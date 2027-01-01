//go:build openbsd && (amd64 || arm64) && vectivium_standalone_source

package standalone

import (
	"bytes"
	"context"
	"fmt"
	"time"

	"golang.org/x/sys/unix"
)

// Authenticate before any HAProxy birth, under the unchanged startup deadline.
// This does not fetch a release or reload delivery/policy during service life.
func (s *nativeStore) prepareScheduledUpdate(ctx context.Context) error {
	if s.scheduleChecked {
		return nil
	}
	s.scheduleChecked = true
	if s.updatedExpected != "" { // this exact pin was just installed/authenticated
		return nil
	}
	raw, pin, err := s.pendingSchedule()
	if err != nil || pin == nil {
		return err
	}
	m := s.maintenance
	selected, e := s.release(ctx)
	if e != nil || !bytes.Equal(raw, m.policy) || !s.releaseCurrent(selected) {
		return ErrUnavailable
	}
	s.scheduled = &scheduledUpdate{after: time.Unix(pin.InstallAfter, 0)}
	return nil
}

// Inspect policy and completed history without launching any tool. A rearm
// refuses a pending selection. Only startup may authenticate it for execution.
func (s *nativeStore) pendingSchedule() ([]byte, *updatePin, error) {
	if s.openMaintenance() != nil {
		return nil, nil, ErrUnavailable
	}
	m := s.maintenance
	var st unix.Stat_t
	if e := unix.Fstatat(m.config.fd(), "update.json", &st, unix.AT_SYMLINK_NOFOLLOW); e == unix.ENOENT {
		return nil, nil, nil // no optional update policy: independent manual operation
	} else if e != nil {
		return nil, nil, ErrUnavailable
	}
	raw, e := s.readFile(m.config, "update.json", 65536)
	if e != nil {
		return nil, nil, e
	}
	pin, e := parseUpdatePin(raw)
	if e != nil {
		return nil, nil, e
	}
	if pin.InstallAfter == 0 {
		return nil, nil, nil
	}
	previous, e := s.maintenanceHistory(m.history, false)
	if e != nil {
		return nil, nil, e
	}
	if previous != 0 {
		d, e := s.open(m.history, fmt.Sprintf("%020d", previous), true, 0700)
		if e != nil {
			return nil, nil, e
		}
		intent, e := s.readFile(d, "intent", 65)
		retainedPin, pe := s.readFile(d, "pin.sha256", 65)
		closed := d.close()
		if closed != nil {
			s.quarantine()
		}
		if e != nil || pe != nil || closed != nil {
			return nil, nil, ErrUnavailable
		}
		if string(intent) == pin.ManifestSHA256+"\n" {
			key, e := s.readFile(m.config, "release.pub", 8192)
			if e != nil || !settledScheduledPin(raw, key, intent, retainedPin) {
				return nil, nil, ErrUnavailable
			}
			return nil, nil, nil // exact completed policy/key, never a replay grant
		}
	}
	return raw, pin, nil
}

// Called only by the continuously owned original service-child loop. The fixed
// maintenance origin includes policy readback, old retirement and every package
// or helper effect. The ordinary four-second stop bound remains separate.
func (s *nativeStore) scheduleOwnedUpdate(ctx context.Context, o *nativeChild) {
	u := s.scheduled
	now := time.Now()
	if s.control == nil || !o.origin.IsZero() || o.reaped || o.sealed || !u.take(now) {
		return
	}
	s.end = u.end
	retirementEnd := now.Add(4 * time.Second)
	exited, pollErr := o.poll()
	if pollErr != nil {
		o.uncertain = true
		o.beginStop(now, retirementEnd)
		return
	}
	if exited {
		return // normal loop consumes the unsolicited exit; no update intent
	}
	if ctx.Err() != nil || s.maintenance == nil || !s.releaseCurrent(s.maintenance.validated) || !scheduledUpdateCapacity(s.latest) || !s.control.admitScheduledUpdate(ctx, retirementEnd) {
		if s.uncertain {
			o.uncertain = true
			o.beginStop(now, retirementEnd)
		}
		return // known refusal leaves current service; no second attempt
	}
	u.stop, o.updateStop = true, true
	o.beginStop(now, retirementEnd)
}

func (s *nativeStore) beginScheduledContinuation(ctx context.Context) bool {
	u, o := s.scheduled, s.process
	if u == nil || !u.stop || o == nil || !o.updateStop || !o.reaped || !o.sealed || o.uncertain || o.queue.fd() >= 0 || s.latest.phase != stopped || !s.live() || !s.control.startScheduledUpdate(ctx) {
		return false
	}
	s.end = u.end // same origin, not a new 120-second allowance after retirement
	return true
}
