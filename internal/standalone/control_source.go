//go:build vectivium_standalone_source

package standalone

import (
	"context"
	"io"
	"sync"
	"time"
)

// Fixed local protocol. No argument, caller-supplied PID, path or command exists.
type controlState struct {
	sync.Mutex
	phase    string
	cancel   context.CancelFunc
	stopping bool
	end      time.Time
	audit    *auditLog
}

// One request window spans read and reply. After admission, only the fixed reply
// may drain across server-finish cancellation; neither absolute deadline renews.
type controlWindow struct {
	ctx        context.Context
	end        time.Time
	retirement func() time.Time
}

func (w controlWindow) live() bool {
	if w.ctx == nil || w.ctx.Err() != nil {
		return false
	}
	end := w.end
	if w.retirement != nil {
		ownerEnd := w.retirement()
		if !ownerEnd.IsZero() && ownerEnd.Before(end) {
			end = ownerEnd
		}
	}
	return time.Now().Before(end)
}

func (w controlWindow) admittedReply() controlWindow {
	w.ctx = context.Background()
	return w
}

func (c *controlState) set(phase string) {
	c.Lock()
	defer c.Unlock()
	switch phase {
	case "starting", "owned-running", "retiring", "stopped", "failed", "uncertain":
		if !c.stopping || phase != "owned-running" {
			c.phase = phase
		}
	default:
		c.phase = "uncertain"
	}
}

func (c *controlState) childTerminal(failed bool) {
	c.Lock()
	defer c.Unlock()
	if c.stopping {
		return
	}
	c.phase = "stopped"
	if failed {
		c.phase = "failed"
	}
}

func (c *controlState) recoveryPending() bool {
	c.Lock()
	defer c.Unlock()
	if c.stopping || c.phase != "failed" {
		return false
	}
	c.phase = "starting"
	return true
}

// readControl requires EOF as well as the exact bytes. Native callers supply a
// deadline-bounded nonblocking reader; a partial command cannot cancel service.
func readControl(r io.Reader) (string, error) {
	var raw [33]byte
	n, err := io.ReadFull(r, raw[:])
	if err != io.EOF && err != io.ErrUnexpectedEOF {
		return "", ErrUnavailable
	}
	s := string(raw[:n])
	if s != "VWCTL1 STATUS\n" && s != "VWCTL1 STOP\n" && s != "VWCTL1 HEALTH\n" {
		return "", ErrUnavailable
	}
	return s, nil
}

func (c *controlState) reply(request string, uid, gid uint32) (string, error) {
	c.Lock()
	if uid != 0 || gid != 0 || c.cancel == nil {
		c.Unlock()
		return "", ErrUnavailable
	}
	if request == "VWCTL1 HEALTH\n" {
		phase, audit := c.phase, c.audit
		c.Unlock() // audit emission consults the control deadline: never nest C→A
		return healthReply(phase, audit.health())
	}
	defer c.Unlock()
	if request == "VWCTL1 STOP\n" {
		if !c.stopping {
			c.stopping = true
			c.end = time.Now().Add(4 * time.Second)
			c.phase = "retiring"
			c.cancel()
		}
		return "VWCTL1 retirement-pending\n", nil
	}
	if request != "VWCTL1 STATUS\n" {
		return "", ErrUnavailable
	}
	switch c.phase {
	case "starting", "owned-running", "retiring", "stopped", "failed", "uncertain":
		return "VWCTL1 " + c.phase + "\n", nil
	}
	return "", ErrUnavailable
}

func (c *controlState) deadline() time.Time {
	c.Lock()
	defer c.Unlock()
	return c.end
}

func (c *controlState) retiring(end time.Time) {
	c.Lock()
	defer c.Unlock()
	c.stopping = true
	c.phase = "retiring"
	if c.end.IsZero() || end.Before(c.end) {
		c.end = end
	}
}
