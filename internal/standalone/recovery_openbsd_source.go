//go:build openbsd && vectivium_standalone_source

package standalone

import (
	"context"
	"fmt"
	"time"
)

// A claim consumes one journal slot before replacement validation or birth.
// A different generation has its own allowance even under the same owner.
func (s *nativeStore) claimRecovery(ctx context.Context, id string) error {
	if ctx == nil || ctx.Err() != nil || !s.live() ||
		!identifier(id) || s.latest.phase != failed || s.latest.current != id ||
		s.latest.seq > maxJournal-claimRecords || s.recoverySpent(id) || s.process == nil || !s.process.reaped ||
		!s.process.sealed || s.process.uncertain || s.process.preparation ||
		s.process.queue == nil || s.process.queue.fd() >= 0 {
		return ErrUnavailable
	}
	if s.control != nil && !s.control.recoveryReady(ctx) {
		return ErrUnavailable
	}
	// A distinct recovery admission uses the unchanged four-second startup cap.
	// Origin is before the durable claim; it is not renewed after validation.
	// The previous child's wait, queue and signal authority are already consumed.
	end := time.Now().Add(4 * time.Second)
	if s.appendIncident(recoveryClaimed) != nil {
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

func (s *nativeStore) recoverySpent(id string) bool { return s.recovery.spent[id] }

func (s *nativeStore) appendIncident(kind phase) error {
	raw, err := s.recovery.event(s.latest, kind)
	if err != nil || !s.live() {
		return ErrUnavailable
	}
	lock, e := s.stat(s.lock)
	if e != nil || !protection(lock, false, 0600) || lock.Size != 0 || !s.name(s.state, s.lock, "writer.lock", lock) {
		return ErrUnavailable
	}
	for _, dir := range []*held{s.incidents, s.journal} {
		st, e := s.stat(dir)
		if e != nil || !protection(st, true, 0700) || !s.name(s.state, dir, dir.file.Name(), st) {
			return ErrUnavailable
		}
	}
	if _, err = s.writeNew(s.journal, fmt.Sprintf("%016x", s.latest.seq+1), raw); err != nil {
		return ErrUnavailable
	}
	next, err := s.recovery.replay(s.latest, raw)
	if err != nil || !s.live() {
		return ErrUnavailable
	}
	s.latest = next
	return nil
}

func (s *nativeStore) checkRearm(c *candidate) error {
	if s.process != nil || s.control != nil || s.renewal != nil || s.handoff != nil || s.acme != nil ||
		c.id != s.latest.current ||
		s.stoppedEndpointAbsent() != nil {
		return ErrUnavailable
	}
	if _, err := s.inspectMaterial(c); err != nil {
		return ErrUnavailable
	}
	_, pending, err := s.pendingSchedule()
	if err != nil || pending != nil {
		return ErrUnavailable
	}
	return nil
}

// The nonblocking writer lock, settled maintenance inventory, terminal journal
// and absent endpoint are all required. No client-supplied process identity.
func stoppedRecovery(ctx context.Context, verb string) (out string, err error) {
	s, err := openNativeStore(ctx, false)
	if err != nil {
		return "", ErrUnavailable
	}
	defer func() {
		if s.close() != nil {
			out, err = "", ErrUnavailable
		}
	}()
	r, err := s.load()
	if err != nil || !recoveryTerminal(r) || s.stoppedEndpointAbsent() != nil {
		return "", ErrUnavailable
	}
	switch verb {
	case "recovery-status":
		eligible := canRearm(ctx, s, r)
		if !s.live() {
			return "", ErrUnavailable
		}
		return s.recovery.status(r) + fmt.Sprintf("rearm-eligible %t\n", eligible), nil
	case "recovery-history":
		return s.recovery.history(), nil
	case "recovery-rearm":
		if rearmRecovery(ctx, s, r) == nil {
			return "rearmed, service remains stopped\n", nil
		}
	}
	return "", ErrUnavailable
}
