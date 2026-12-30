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
	phase        string
	cancel       context.CancelFunc
	stopping     bool
	explicitStop bool
	renewal      string
	renewalEnd   time.Time
	renewalCount int
	end          time.Time
	audit        *auditLog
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
			if phase == "owned-running" && c.renewal == "applying" {
				c.renewal = "applied"
			}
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

// Caller holds the control lock.
func (c *controlState) recoveryAllowedLocked(ctx context.Context) bool {
	return ctx != nil && ctx.Err() == nil && !c.stopping && !c.explicitStop && c.phase == "failed"
}

// Check eligibility without announcing a startup before the claim is durable.
func (c *controlState) recoveryReady(ctx context.Context) bool {
	c.Lock()
	defer c.Unlock()
	return c.recoveryAllowedLocked(ctx)
}

func (c *controlState) recoveryPending(ctx context.Context) bool {
	c.Lock()
	defer c.Unlock()
	if !c.recoveryAllowedLocked(ctx) {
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
	if s != "VWCTL1 STATUS\n" && s != "VWCTL1 STOP\n" && s != "VWCTL1 HEALTH\n" && s != "VWCTL1 RENEW\n" && s != "VWCTL1 RENEWAL\n" {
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
	if request == "VWCTL1 RENEWAL\n" {
		status := c.renewal
		if status == "" {
			status = "idle"
		}
		return "VWCTL1 renewal-" + status + "\n", nil
	}
	if request == "VWCTL1 RENEW\n" {
		if !c.queueRenewal(time.Now()) {
			return "", ErrUnavailable
		}
		return "VWCTL1 renewal-pending\n", nil
	}
	if request == "VWCTL1 STOP\n" {
		firstStop := !c.explicitStop
		c.explicitStop = true
		if !c.stopping {
			c.stopping = true
			c.end = time.Now().Add(4 * time.Second)
			c.phase = "retiring"
		}
		if firstStop {
			c.cancel()
		} // also cancel during internal renewal retirement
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

// Called with the control mutex held. Both scheduled and explicit requests use
// the same finite admission; a terminal result can be replaced, a pending one
// cannot. Persistent generation/ACME inventories separately bound durable work.
func (c *controlState) queueRenewal(now time.Time) bool {
	if c.phase != "owned-running" || c.stopping || c.explicitStop || c.renewalCount >= maxGenerations {
		return false
	}
	switch c.renewal {
	case "", "refused", "applied":
	default:
		return false
	}
	c.renewalCount++
	c.renewal, c.renewalEnd = "queued", now.Add(120*time.Second)
	return true
}
func (c *controlState) scheduledRenewal(now time.Time) bool {
	c.Lock()
	defer c.Unlock()
	return c.queueRenewal(now)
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

// One maintenance request belongs to this actual service owner. Its pending
// acknowledgement is never a completion or an authority accepted by another actor.
func (c *controlState) takeRenewal() (time.Time, bool) {
	c.Lock()
	defer c.Unlock()
	if c.renewal != "queued" || c.stopping {
		return time.Time{}, false
	}
	c.renewal = "preparing"
	return c.renewalEnd, true
}
func (c *controlState) renewalResult(status string) {
	c.Lock()
	defer c.Unlock()
	c.renewal = status
}
func (c *controlState) renewalStart() bool {
	c.Lock()
	defer c.Unlock()
	if c.explicitStop || c.renewal != "prepared" {
		return false
	}
	// The former child's consuming wait and terminal journal are already spent.
	// This is a new startup, not an extension of its retirement deadline.
	c.stopping, c.end, c.phase, c.renewal = false, time.Time{}, "starting", "applying"
	return true
}

// The caller is the actual private native child owner. A successful admission
// holds this mutex until its one Start attempt returns. No permission object is
// exported or transferable. Preparation must finish before this critical section.
func (c *controlState) admitBirth(ctx context.Context) bool {
	c.Lock()
	if ctx == nil || ctx.Err() != nil || c.stopping || c.explicitStop {
		c.Unlock()
		return false
	}
	return true
}
func (c *controlState) finishBirth() { c.Unlock() }

// Used at the actual final Start boundary, after any control-lock wait. The
// captured command deadline and authenticated expiry are never renewed here.
func birthCurrent(ctx context.Context, end time.Time, expires int64) bool {
	now := time.Now()
	return ctx != nil && ctx.Err() == nil && !end.IsZero() && now.Before(end) && (expires == 0 || now.Unix() < expires)
}
