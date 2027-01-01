//go:build vectivium_standalone_source

package standalone

import "time"

// stopClock only accounts the original retirement window. It conveys no
// process identity or signal authority and never renews an existing deadline.
type stopClock struct{ origin, killAt, end time.Time }

func (c *stopClock) begin(now, limit time.Time) {
	if !c.origin.IsZero() {
		return
	}
	c.origin = now
	c.killAt = now.Add(2 * time.Second)
	c.end = now.Add(4 * time.Second)
	if !limit.IsZero() && limit.Before(c.end) {
		c.end = limit
	}
}

func (c stopClock) live(now time.Time) bool {
	return !c.origin.IsZero() && !now.Before(c.origin) && now.Before(c.end)
}
