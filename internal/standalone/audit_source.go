//go:build vectivium_standalone_source

package standalone

import "sync"

type auditEvent uint8

const (
	auditStarting auditEvent = iota
	auditRunning
	auditRetiring
	auditStopped
	auditFailed
	auditCommissioning
	auditCommissioned
)

func auditRecord(e auditEvent) ([]byte, error) {
	var code string
	switch e {
	case auditStarting:
		code = "starting"
	case auditRunning:
		code = "owned-running"
	case auditRetiring:
		code = "retiring"
	case auditStopped:
		code = "stopped"
	case auditFailed:
		code = "failed"
	case auditCommissioning:
		code = "commissioning"
	case auditCommissioned:
		code = "commissioned"
	default:
		return nil, ErrUnavailable
	}
	// LOG_DAEMON|LOG_INFO, fixed tag and codes only. Local base syslog supplies
	// its own metadata; no caller text or diagnostic is ever interpolated.
	return []byte("<30>vectivium: event=" + code), nil
}

type auditSink interface {
	send([]byte) error
	close() error
}
type auditLog struct {
	sync.Mutex
	sink                     auditSink
	attempts                 uint8
	failed, accepted, closed bool
}

func (a *auditLog) emit(e auditEvent) error {
	a.Lock()
	defer a.Unlock()
	raw, err := auditRecord(e)
	if err != nil || len(raw) > 64 || a.closed || a.attempts >= 32 {
		a.failed = true
		return ErrUnavailable
	}
	a.attempts++
	if a.sink == nil || a.sink.send(raw) != nil {
		a.failed = true
		return ErrUnavailable
	}
	a.accepted = true
	return nil
}

func (a *auditLog) health() string {
	if a == nil {
		return "unavailable"
	}
	a.Lock()
	defer a.Unlock()
	if a.sink == nil {
		return "unavailable"
	}
	if a.failed {
		return "degraded"
	}
	if a.accepted {
		return "accepted"
	}
	return "unavailable"
}

func (a *auditLog) close() error {
	if a == nil {
		return nil
	}
	a.Lock()
	defer a.Unlock()
	if a.closed {
		return ErrUnavailable
	}
	a.closed = true
	if a.sink != nil && a.sink.close() != nil {
		a.failed = true
		return ErrUnavailable
	}
	return nil
}

func healthReply(phase, audit string) (string, error) {
	switch phase {
	case "starting", "owned-running", "retiring", "stopped", "failed", "uncertain":
	default:
		return "", ErrUnavailable
	}
	switch audit {
	case "accepted", "degraded", "unavailable":
	default:
		return "", ErrUnavailable
	}
	return "VWCTL1 " + phase + " audit-" + audit + " traffic-unqualified\n", nil
}

func validHealthReply(raw string) bool {
	for _, phase := range []string{"starting", "owned-running", "retiring", "stopped", "failed", "uncertain"} {
		for _, audit := range []string{"accepted", "degraded", "unavailable"} {
			want, _ := healthReply(phase, audit)
			if raw == want {
				return true
			}
		}
	}
	return false
}
