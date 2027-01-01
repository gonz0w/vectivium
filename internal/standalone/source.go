//go:build vectivium_standalone_source

package standalone

import (
	"bytes"
	"context"
	"crypto/sha256"
	"encoding/binary"
	"encoding/hex"
	"encoding/pem"
	"errors"
	"sort"

	"github.com/gonz0w/vectivium/internal/plan"
)

var ErrUnavailable = errors.New("standalone lifecycle unavailable")

// A known policy withdrawal is terminal but is not an unexpected crash or a
// reason to spend the persisted same-generation recovery allowance.
var errPolicyWithdrawal = errors.New("current material withdrawn")
var errScheduledUpdate = errors.New("original service retired for selected update")

type Action uint8

const (
	Install Action = iota + 1
	Stage
	Start
	Apply
	Recover
)

// RunSource refuses before root, filesystem, credential or process effects.
// No caller switch, receipt, PID or test provider can enable this entry.
func RunSource(context.Context, Action) error { return ErrUnavailable }

// RunServiceSource keeps package/rc source unavailable until the independent
// exact OpenBSD service qualification is accepted. No caller can enable it.
func RunServiceSource(context.Context, string) (string, error) { return "", ErrUnavailable }

// Separate typed selection for the fixed updated-helper child. Expected digest
// narrows selection and grants no authority; this entry also always refuses.
func RunUpdatedSource(context.Context, string) error { return ErrUnavailable }

const (
	maxGenerations = 16
	maxJournal     = 4096
	startRecords   = 4 // validating, staged, starting, terminal
	maxSnapshot    = 3 * 1024 * 1024
	recordSize     = 209
)

type candidate struct {
	id    string
	files map[string][]byte
	names []string
}

// An existing generation is reusable only after the store re-reads its full
// protected snapshot. The content ID alone is never a reuse decision.
func sameCandidate(a, b *candidate) bool {
	if a == nil || b == nil || a.id != b.id || len(a.files) != len(b.files) || len(a.names) != len(b.names) {
		return false
	}
	for name, raw := range a.files {
		other, ok := b.files[name]
		if !ok || !bytes.Equal(raw, other) {
			return false
		}
	}
	for i, name := range a.names {
		if name != b.names[i] {
			return false
		}
	}
	return true
}

func prepare(model []byte, material map[string][]byte) (*candidate, error) {
	p, err := plan.ParseStandaloneSource(model)
	if err != nil {
		return nil, ErrUnavailable
	}
	names := p.MaterialNames()
	if len(material) != len(names) {
		return nil, ErrUnavailable
	}
	c := &candidate{files: map[string][]byte{"model.json": bytes.Clone(model)}, names: p.Names()}
	total := len(model)
	for _, name := range names {
		limit := 32768
		if name == "public.pem" {
			limit = 81920
		}
		raw, ok := material[name]
		if !ok || len(raw) == 0 || len(raw) > limit {
			return nil, ErrUnavailable
		}
		if !materialShape(raw, name == "public.pem") {
			return nil, ErrUnavailable
		}
		c.files[name] = bytes.Clone(raw)
		total += len(raw)
	}
	keys := make([]string, 0, len(c.files))
	for k := range c.files {
		keys = append(keys, k)
	}
	sort.Strings(keys)
	h := sha256.New()
	var size [8]byte
	for _, k := range keys {
		binary.BigEndian.PutUint64(size[:], uint64(len(k)))
		h.Write(size[:])
		h.Write([]byte(k))
		binary.BigEndian.PutUint64(size[:], uint64(len(c.files[k])))
		h.Write(size[:])
		h.Write(c.files[k])
	}
	c.id = hex.EncodeToString(h.Sum(nil))
	config, err := p.Render(c.id)
	if err != nil || total+len(config) > maxSnapshot {
		return nil, ErrUnavailable
	}
	c.files["frontend.cfg"] = config
	return c, nil
}

func materialShape(raw []byte, public bool) bool {
	certs, keys := 0, 0
	for len(bytes.TrimSpace(raw)) != 0 {
		raw = bytes.TrimSpace(raw)
		block, rest := pem.Decode(raw)
		if block == nil || len(block.Headers) != 0 || len(block.Bytes) == 0 || !bytes.HasPrefix(raw, []byte("-----BEGIN "+block.Type+"-----")) || bytes.Count(raw[:len(raw)-len(rest)], []byte("-----BEGIN ")) != 1 {
			return false
		}
		switch block.Type {
		case "CERTIFICATE":
			certs++
		case "PRIVATE KEY", "EC PRIVATE KEY", "RSA PRIVATE KEY":
			if !public {
				return false
			}
			keys++
			if len(raw)-len(rest) > 16384 {
				return false
			}
		default:
			return false
		}
		if certs > 8 || keys > 1 {
			return false
		}
		raw = rest
	}
	return certs > 0 && (public && keys == 1 || !public && keys == 0)
}

type phase uint8

const (
	idle phase = iota + 1
	staged
	validating
	starting
	stopped
	rejected
	failed
	enabling
	commissioned
)

type record struct {
	seq                       uint64
	phase                     phase
	current, previous, staged string
}

func identifier(s string) bool {
	if len(s) != 64 {
		return false
	}
	for _, c := range []byte(s) {
		if !(c >= '0' && c <= '9' || c >= 'a' && c <= 'f') {
			return false
		}
	}
	return true
}
func validRecord(r record) bool {
	if r.seq == 0 || r.seq > maxJournal || r.phase < idle || r.phase > commissioned {
		return false
	}
	for _, id := range []string{r.current, r.previous, r.staged} {
		if id != "" && !identifier(id) {
			return false
		}
	}
	switch r.phase {
	case idle:
		return r.seq == 1 && r.current == "" && r.previous == "" && r.staged == ""
	case staged, validating:
		return r.staged != ""
	case starting, stopped, failed:
		return r.current != "" && r.staged == ""
	case rejected:
		return r.staged == ""
	case enabling, commissioned:
		return r.staged != "" && r.current == "" && r.previous == ""
	}
	return false
}
func encode(r record) ([]byte, error) {
	if !validRecord(r) {
		return nil, ErrUnavailable
	}
	out := make([]byte, recordSize)
	copy(out, "VWSTAND1")
	binary.BigEndian.PutUint64(out[8:16], r.seq)
	out[16] = byte(r.phase)
	for i, id := range []string{r.current, r.previous, r.staged} {
		copy(out[17+i*64:17+(i+1)*64], id)
	}
	return out, nil
}
func decode(raw []byte) (record, error) {
	if len(raw) != recordSize || string(raw[:8]) != "VWSTAND1" {
		return record{}, ErrUnavailable
	}
	r := record{seq: binary.BigEndian.Uint64(raw[8:16]), phase: phase(raw[16])}
	ids := []*string{&r.current, &r.previous, &r.staged}
	for i, dst := range ids {
		b := raw[17+i*64 : 17+(i+1)*64]
		if !bytes.Equal(b, make([]byte, 64)) {
			*dst = string(b)
		}
	}
	if !validRecord(r) {
		return record{}, ErrUnavailable
	}
	return r, nil
}
func certain(r record) bool {
	return r.phase != validating && r.phase != starting && r.phase != enabling
}
func transition(a, b record) bool {
	if !validRecord(a) || !validRecord(b) || b.seq != a.seq+1 {
		return false
	}
	if certain(a) && b.phase == validating {
		return b.current == a.current && b.previous == a.previous
	}
	if a.phase == validating {
		return b.current == a.current && b.previous == a.previous && (b.phase == staged && b.staged == a.staged || b.phase == rejected && b.staged == "")
	}
	if a.phase == staged && b.phase == enabling {
		return a.current == "" && a.previous == "" && b.staged == a.staged
	}
	if a.phase == enabling && b.phase == commissioned {
		return b.staged == a.staged
	}
	if a.phase == staged && b.phase == starting {
		previous := a.previous
		if a.current != a.staged {
			previous = a.current
		}
		return b.current == a.staged && b.previous == previous && b.staged == ""
	}
	return a.phase == starting && (b.phase == stopped || b.phase == failed) && b.current == a.current && b.previous == a.previous && b.staged == ""
}

// backend is private and supplied only by the native root constructor. Tests
// intercept this exact coordinator in-package; no exported provider API exists.
type backend interface {
	load() (record, error)
	input() (*candidate, error)
	save(*candidate) error
	read(string) (*candidate, error)
	append(record) error
	validate(context.Context, *candidate) (known bool, err error)
	serve(context.Context, *candidate) (known bool, err error)
	quarantine()
}

// Only the private native store can spend an incident. It requires the actual
// original child's terminal state and continuously held writer/material owner.
// No public recovery receipt, supplied PID or alternate-generation fallback.
type recoveryBackend interface {
	backend
	claimRecovery(context.Context, string) error
}

func operate(ctx context.Context, action Action, b backend) error {
	if ctx == nil || ctx.Err() != nil || action < Install || action > Recover {
		return ErrUnavailable
	}
	r, err := b.load()
	if err != nil {
		return ErrUnavailable
	}
	return operateLoaded(ctx, action, b, r)
}

func operateLoaded(ctx context.Context, action Action, b backend, r record) error {
	return operateLoadedAttempt(ctx, action, b, r, true)
}

// A replacement may spend no further recovery claim, even when it fails.
func operateLoadedAttempt(ctx context.Context, action Action, b backend, r record, allowRecovery bool) error {
	if ctx == nil || ctx.Err() != nil || action < Install || action > Recover || !validRecord(r) || !certain(r) {
		return ErrUnavailable
	}
	var err error
	if action == Install {
		if r.phase == idle {
			return nil
		}
		return ErrUnavailable
	}
	if r.seq > maxJournal-startRecords {
		return ErrUnavailable
	}
	persist := func(next record) bool {
		next.seq = r.seq + 1
		if ctx.Err() != nil || !transition(r, next) || b.append(next) != nil {
			b.quarantine()
			return false
		}
		r = next
		return true
	}
	var c *candidate
	if action == Stage {
		c, err = b.input()
		if err != nil {
			return ErrUnavailable
		}
		if b.save(c) != nil {
			b.quarantine()
			return ErrUnavailable
		}
	} else {
		id := ""
		switch action {
		case Start:
			if r.staged != "" && r.current == "" {
				id = r.staged
			} else if r.staged == "" {
				id = r.current
			}
		case Apply:
			id = r.staged
		case Recover:
			id = r.previous
		}
		if !identifier(id) {
			return ErrUnavailable
		}
		c, err = b.read(id)
		if err != nil || c == nil || c.id != id {
			return ErrUnavailable
		}
	}
	if c == nil || !identifier(c.id) {
		return ErrUnavailable
	}
	v := r
	v.phase = validating
	v.staged = c.id
	if !persist(v) {
		return ErrUnavailable
	}
	validationKnown, validationErr := b.validate(ctx, c)
	if !validationKnown {
		b.quarantine()
		return ErrUnavailable
	}
	if validationErr != nil || ctx.Err() != nil {
		v = r
		v.phase = rejected
		v.staged = ""
		v.seq = r.seq + 1
		if !transition(r, v) || b.append(v) != nil {
			b.quarantine()
		}
		return ErrUnavailable
	}
	v = r
	v.phase = staged
	if !persist(v) {
		return ErrUnavailable
	}
	if action == Stage {
		return nil
	}
	if r.seq >= maxJournal-1 {
		return ErrUnavailable
	}
	v = r
	v.phase = starting
	v.staged = ""
	if v.current != c.id {
		v.previous = v.current
	}
	v.current = c.id
	if !persist(v) {
		return ErrUnavailable
	}
	known, serveErr := b.serve(ctx, c)
	if !known {
		b.quarantine()
		return ErrUnavailable
	}
	v = r
	v.phase = stopped
	if serveErr != nil && serveErr != errPolicyWithdrawal && serveErr != errScheduledUpdate {
		v.phase = failed
	}
	// A terminal record must persist even after normal cancellation; no new
	// start can depend on an unrecorded wait. Native append retains its own clock.
	v.seq = r.seq + 1
	if !transition(r, v) || b.append(v) != nil {
		b.quarantine()
		return ErrUnavailable
	}
	if serveErr == errPolicyWithdrawal {
		return ErrUnavailable
	}
	if serveErr == errScheduledUpdate {
		return errScheduledUpdate // terminal journal precedes package effects
	}
	if serveErr == nil && ctx.Err() == nil {
		if renewal, ok := b.(renewalBackend); ok {
			return renewal.completeRenewal(ctx, v)
		}
	}
	if serveErr != nil {
		// The durable failed outcome precedes the once-only recovery claim.
		// Re-entering reads and validates the SAME current immutable generation.
		// A replacement failure shares the spent claim, never a new incident.
		if allowRecovery && action != Recover && ctx.Err() == nil && v.seq <= maxJournal-claimRecords {
			if recovery, ok := b.(recoveryBackend); ok && recovery.claimRecovery(ctx, c.id) == nil {
				v.seq++ // claimRecovery appended one event, preserving the failed outcome.
				return operateLoadedAttempt(ctx, Start, b, v, false)
			}
		}
		return ErrUnavailable
	}
	return nil
}
