//go:build openbsd && vectivium_standalone_source

package standalone

import (
	"context"
	"time"

	"golang.org/x/sys/unix"
)

// Persist one spent incident for this generation before any replacement
// validation/birth. Retain forever with the generation; reboot, helper death,
// a replacement failure and elapsed time never remove or renew this marker.
// This first version is deliberately stricter than automatic healthy rearming:
// one claim per generation. Explicit rearm/restore migration is not implemented.
func (s *nativeStore) claimRecovery(ctx context.Context, id string) error {
	if ctx == nil || ctx.Err() != nil || !s.live() || s.recoveryAttempted ||
		!identifier(id) || s.latest.phase != failed || s.latest.current != id ||
		s.latest.seq > maxJournal-startRecords || s.process == nil || !s.process.reaped ||
		!s.process.sealed || s.process.uncertain || s.process.preparation ||
		s.process.queue == nil || s.process.queue.fd() >= 0 {
		return ErrUnavailable
	}
	if s.control != nil && !s.control.recoveryReady(ctx) {
		return ErrUnavailable
	}
	lock, e := s.stat(s.lock)
	if e != nil || !protection(lock, false, 0600) || !s.name(s.state, s.lock, "writer.lock", lock) {
		return ErrUnavailable
	}
	directory, e := s.stat(s.incidents)
	if e != nil || !protection(directory, true, 0700) || !s.name(s.state, s.incidents, "incidents", directory) {
		return ErrUnavailable
	}
	var existing unix.Stat_t
	if unix.Fstatat(s.incidents.fd(), id, &existing, unix.AT_SYMLINK_NOFOLLOW) != unix.ENOENT {
		return ErrUnavailable
	}
	// A distinct recovery admission uses the unchanged four-second startup cap.
	// Origin is before the durable claim; it is not renewed after validation.
	// The previous child's wait, queue and signal authority are already consumed.
	end := time.Now().Add(4 * time.Second)
	s.recoveryAttempted = true
	if _, e = s.writeNew(s.incidents, id, []byte("VWR1\n"+id+"\n")); e != nil {
		s.quarantine()
		return ErrUnavailable
	}
	if ctx.Err() != nil || !s.live() || !time.Now().Before(end) {
		return ErrUnavailable
	}
	if s.control != nil && !s.control.recoveryPending(ctx) {
		return ErrUnavailable
	}
	s.end = end
	return nil
}
