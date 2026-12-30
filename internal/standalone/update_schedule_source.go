//go:build vectivium_standalone_source

package standalone

import (
	"context"
	"time"
)

// Scheduling never selects a release. Only the private native preflight creates
// this state after actual signature/package admission. One due observation is
// spent even when fresh policy, time or control checks subsequently refuse.
type scheduledUpdate struct {
	after            time.Time
	considered, stop bool
	end              time.Time
}

// This suppresses replay only; it never authenticates a new candidate. The
// native caller must first read the actual closed completed history inventory.
func settledScheduledPin(raw, key, intent, retainedPin []byte) bool {
	pin, e := parseUpdatePin(raw)
	return e == nil && digest(key) == pin.ReleaseKeySHA256 && string(intent) == pin.ManifestSHA256+"\n" && string(retainedPin) == digest(raw)+"\n"
}

func scheduledUpdateCapacity(r record) bool {
	// Original terminal, then new owner validation/staged/start/terminal.
	return validRecord(r) && r.phase == starting && r.staged == "" && r.seq <= maxJournal-1-startRecords
}

func (u *scheduledUpdate) take(now time.Time) bool {
	if u == nil || u.considered || now.Before(u.after) {
		return false
	}
	u.considered = true
	u.end = now.Add(120 * time.Second)
	return true
}

func (c *controlState) admitScheduledUpdate(ctx context.Context, retirementEnd time.Time) bool {
	c.Lock()
	defer c.Unlock()
	if ctx == nil || ctx.Err() != nil || !time.Now().Before(retirementEnd) || c.phase != "owned-running" || c.stopping || c.explicitStop {
		return false
	}
	switch c.renewal {
	case "", "idle", "refused", "applied":
	default:
		return false
	}
	c.stopping, c.phase, c.end = true, "retiring", retirementEnd
	return true
}

// Only called after the original HAProxy wait, queue close and terminal journal.
// Accepted STOP is permanent and can never be reset by internal maintenance.
func (c *controlState) startScheduledUpdate(ctx context.Context) bool {
	c.Lock()
	defer c.Unlock()
	if ctx == nil || ctx.Err() != nil || c.explicitStop || !c.stopping || c.phase != "retiring" || !time.Now().Before(c.end) {
		return false
	}
	c.stopping, c.phase, c.end = false, "starting", time.Time{}
	return true
}
