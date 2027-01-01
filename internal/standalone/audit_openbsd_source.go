//go:build openbsd && (amd64 || arm64) && vectivium_standalone_source

package standalone

import "time"

// OpenBSD base sendsyslog needs no socket or path capability. Flags0 excludes
// console fallback. Kernel acceptance is not durable delivery/retention proof.
type localAudit struct {
	closed bool
	store  *nativeStore
}

func (s *nativeStore) openAudit() *auditLog {
	a := &auditLog{sink: &localAudit{store: s}}
	s.audit = a
	return a
}
func (l *localAudit) send(raw []byte) error {
	if l.closed || !l.live() {
		return ErrUnavailable
	}
	return sendAudit(raw)
}

func (l *localAudit) live() bool {
	s := l.store
	if s == nil || s.uncertain {
		return false
	}
	now := time.Now()
	if s.control != nil {
		end := s.control.deadline()
		if !end.IsZero() && !now.Before(end) {
			return false
		}
	}
	if p := s.process; p != nil && !p.preparation && !p.reaped {
		return p.origin.IsZero() || p.live(now)
	}
	return now.Before(s.end)
}
func (l *localAudit) close() error {
	if l.closed {
		return ErrUnavailable
	}
	l.closed = true
	return nil
}
