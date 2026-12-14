//go:build vectivium_standalone_source

package standalone

import (
	"bytes"
	"context"
)

func validFirstBootBinding(raw []byte) bool {
	return len(raw) == 73 && bytes.HasPrefix(raw, []byte("VWBOOT1\n")) && raw[72] == '\n' && identifier(string(raw[8:72]))
}

// Automatic rc startup cannot substitute for commissioning or an explicit
// restart after failure. Decide before publishing the control endpoint.
func loadBoot(b backend, selection []byte) (record, error) {
	r, err := b.load()
	if err != nil || !validRecord(r) {
		return record{}, ErrUnavailable
	}
	switch r.phase {
	case commissioned, stopped:
		return r, nil
	case idle:
		// The native owner must still compare the actual inputs before setup.
		if validFirstBootBinding(selection) {
			return r, nil
		}
	}
	return record{}, ErrUnavailable
}

// The existing product setup owner records deferred first-boot acquisition.
// No installer callback, public provider or fabricated certificate is accepted.
type firstBootBackend interface {
	commissioningBackend
	firstBootInputs() ([]byte, error)
	firstBootIntent([]byte) error
	firstBootComplete([]byte) error
}

func prepareFirstBoot(ctx context.Context, b firstBootBackend) error {
	if ctx == nil || ctx.Err() != nil {
		return ErrUnavailable
	}
	r, e := b.load()
	if e != nil || !validRecord(r) || r.phase != idle {
		return ErrUnavailable
	}
	binding, e := b.firstBootInputs()
	if e != nil || !validFirstBootBinding(binding) || ctx.Err() != nil {
		return ErrUnavailable
	}
	if b.firstBootIntent(binding) != nil {
		b.quarantine()
		return ErrUnavailable
	}
	known, e := b.enable(ctx)
	if !known || e != nil || ctx.Err() != nil {
		b.quarantine()
		return ErrUnavailable
	}
	known, e = b.enabled(ctx)
	if !known || e != nil || ctx.Err() != nil || b.firstBootComplete(binding) != nil {
		b.quarantine()
		return ErrUnavailable
	}
	return nil
}
