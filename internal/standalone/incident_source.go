//go:build vectivium_standalone_source

package standalone

import (
	"bytes"
	"context"
	"fmt"
	"strings"
)

// These are events, never service phases. A journal event advances the sequence
// without changing the terminal outcome, current generation or rollback target.
const (
	recoveryClaimed phase = commissioned + 1
	recoveryRearmed phase = commissioned + 2
	claimRecords          = 1 + startRecords
	rearmRecords          = 1 + startRecords + claimRecords
)

type incidentEntry struct {
	seq  uint64
	id   string
	kind string
}

type incidentLog struct {
	spent     map[string]bool
	entries   []incidentEntry
	lastRearm uint64
}

func (l *incidentLog) legacy(id string, raw []byte) error {
	if !identifier(id) || string(raw) != "VWR1\n"+id+"\n" || l.spent[id] {
		return ErrUnavailable
	}
	if l.spent == nil {
		l.spent = make(map[string]bool)
	}
	l.spent[id] = true
	l.entries = append(l.entries, incidentEntry{0, id, "legacy-claimed"})
	return nil
}

func recoveryTerminal(r record) bool {
	return validRecord(r) && (r.phase == failed || r.phase == stopped)
}

// Use the fixed record size. Bind the event to the exact preceding terminal
// state and next slot. The unused staged field holds a corruption check.
func (l *incidentLog) event(r record, kind phase) ([]byte, error) {
	if !recoveryTerminal(r) {
		return nil, ErrUnavailable
	}
	var magic string
	switch kind {
	case recoveryClaimed:
		if r.phase != failed || l.spent[r.current] || l.lastRearm == r.seq || r.seq > maxJournal-claimRecords {
			return nil, ErrUnavailable
		}
		magic = "VWCLAIM1"
	case recoveryRearmed:
		if !l.spent[r.current] || r.seq > maxJournal-rearmRecords {
			return nil, ErrUnavailable
		}
		magic = "VWREARM1"
	default:
		return nil, ErrUnavailable
	}
	r.seq++
	raw, err := encode(r)
	if err != nil {
		return nil, err
	}
	copy(raw, magic)
	payload := raw[:recordSize-64]
	copy(raw[len(payload):], digest(payload))
	return raw, nil
}

// Replay only a contiguous journal, seeded with the immutable legacy markers.
// A spent claim survives failed validation, helper loss and generation changes.
func (l *incidentLog) replay(prior record, raw []byte) (record, error) {
	if len(raw) != recordSize {
		return record{}, ErrUnavailable
	}
	var kind phase
	switch string(raw[:8]) {
	case "VWCLAIM1":
		kind = recoveryClaimed
	case "VWREARM1":
		kind = recoveryRearmed
	default:
		r, err := decode(raw)
		if err != nil || (prior.seq == 0 && r.phase != idle) || (prior.seq != 0 && !transition(prior, r)) {
			return record{}, ErrUnavailable
		}
		if r.phase == failed || r.phase == stopped {
			label := "stopped"
			if r.phase == failed {
				label = "failed"
			}
			l.entries = append(l.entries, incidentEntry{r.seq, r.current, label})
		}
		return r, nil
	}
	want, err := l.event(prior, kind)
	if err != nil || !bytes.Equal(raw, want) {
		return record{}, ErrUnavailable
	}
	if l.spent == nil {
		l.spent = make(map[string]bool)
	}
	prior.seq++
	l.spent[prior.current] = kind == recoveryClaimed
	label := "claimed"
	if kind == recoveryRearmed {
		l.lastRearm = prior.seq
		label = "rearmed"
	}
	l.entries = append(l.entries, incidentEntry{prior.seq, prior.current, label})
	return prior, nil
}

func (l *incidentLog) history() string {
	var out strings.Builder
	for _, entry := range l.entries {
		fmt.Fprintf(&out, "%d %s %s\n", entry.seq, entry.id, entry.kind)
	}
	return out.String()
}

func (l *incidentLog) status(r record) string {
	allowance := "available"
	if l.spent[r.current] {
		allowance = "exhausted"
	}
	state := "stopped"
	if r.phase == failed {
		state = "failed"
	}
	return fmt.Sprintf("generation %s\nterminal %s\nrecovery %s\njournal-free %d\n", r.current, state, allowance, maxJournal-r.seq)
}

type rearmBackend interface {
	read(string) (*candidate, error)
	recoverySpent(string) bool
	checkRearm(*candidate) error
	appendIncident(phase) error
	quarantine()
}

// Only the stopped writer supplies this backend. No service or validator birth,
// generation selection or alternate credentials are part of rearming.
func canRearm(ctx context.Context, b rearmBackend, r record) bool {
	if ctx == nil || ctx.Err() != nil || !recoveryTerminal(r) || r.seq > maxJournal-rearmRecords || !b.recoverySpent(r.current) {
		return false
	}
	c, err := b.read(r.current)
	if err != nil || c == nil || c.id != r.current || ctx.Err() != nil || b.checkRearm(c) != nil || ctx.Err() != nil {
		return false
	}
	return true
}

func rearmRecovery(ctx context.Context, b rearmBackend, r record) error {
	if !canRearm(ctx, b, r) {
		return ErrUnavailable
	}
	if b.appendIncident(recoveryRearmed) != nil {
		b.quarantine()
		return ErrUnavailable
	}
	return nil
}
