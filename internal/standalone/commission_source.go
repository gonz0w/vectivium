//go:build vectivium_standalone_source

package standalone

import "context"

// The private native actor supplies actual store/process methods. Neither a
// caller-supplied receipt nor a test provider reaches the public refused entry.
type commissioningBackend interface {
	backend
	selected() record
	enable(context.Context) (bool, error)
	enabled(context.Context) (bool, error)
}

func commissionThenStart(ctx context.Context, b commissioningBackend) error {
	if ctx == nil || ctx.Err() != nil {
		return ErrUnavailable
	}
	r, e := b.load()
	if e != nil {
		return ErrUnavailable
	}
	return commissionThenStartLoaded(ctx, b, r)
}

func commissionThenStartLoaded(ctx context.Context, b commissioningBackend, r record) error {
	// Four setup writes plus four startup writes, before any enable action.
	if !validRecord(r) || !certain(r) || r.current != "" || r.previous != "" || r.seq > maxJournal-8 {
		return ErrUnavailable
	}
	if commissionLoaded(ctx, b, r) != nil {
		return ErrUnavailable
	}
	// Same actor, cancellation and native preparation deadline. The native
	// caller already owns the control endpoint and retains its writer lock.
	return operateLoaded(ctx, Start, b, b.selected())
}

func commission(ctx context.Context, b commissioningBackend) error {
	if ctx == nil || ctx.Err() != nil {
		return ErrUnavailable
	}
	r, e := b.load()
	if e != nil {
		return ErrUnavailable
	}
	return commissionLoaded(ctx, b, r)
}

func commissionLoaded(ctx context.Context, b commissioningBackend, r record) error {
	if ctx == nil || ctx.Err() != nil || !validRecord(r) || !certain(r) || r.current != "" || r.previous != "" || r.seq >= maxJournal-4 {
		return ErrUnavailable
	}
	if operateLoaded(ctx, Stage, b, r) != nil {
		return ErrUnavailable
	}
	r = b.selected()
	if !validRecord(r) || r.phase != staged || r.current != "" || r.previous != "" || ctx.Err() != nil {
		return ErrUnavailable
	}
	intent := r
	intent.seq++
	intent.phase = enabling
	if !transition(r, intent) || b.append(intent) != nil {
		b.quarantine()
		return ErrUnavailable
	}
	// Intent precedes both fixed base commands. Unknown/partial enable, failed
	// readback or cancellation leaves intent retained, with no rollback/retry.
	known, e := b.enable(ctx)
	if !known || e != nil || ctx.Err() != nil {
		b.quarantine()
		return ErrUnavailable
	}
	known, e = b.enabled(ctx)
	if !known || e != nil || ctx.Err() != nil {
		b.quarantine()
		return ErrUnavailable
	}
	out := intent
	out.seq++
	out.phase = commissioned
	if !transition(intent, out) || b.append(out) != nil {
		b.quarantine()
		return ErrUnavailable
	}
	return nil
}
