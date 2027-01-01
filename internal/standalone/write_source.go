//go:build vectivium_standalone_source

package standalone

import (
	"bytes"
	"io"

	"github.com/gonz0w/vectivium/internal/plan"
)

func planForInput(raw []byte) ([]string, error) {
	p, e := plan.ParseStandaloneSource(raw)
	if e != nil {
		return nil, ErrUnavailable
	}
	return p.MaterialNames(), nil
}

// Same write/readback/sync/close sequence for the actual owned file and focused
// in-package interception. No exported file/provider or runtime activation API.
type immutableFile interface {
	Write([]byte) (int, error)
	ReadAt([]byte, int64) (int, error)
	Sync() error
	Close() error
}

func writeImmutable(f immutableFile, raw []byte, verify, syncParent func() error) (err error) {
	closed := false
	defer func() {
		if !closed {
			closed = true
			if f.Close() != nil {
				err = ErrUnavailable
			}
		}
	}()
	if n, e := f.Write(raw); n != len(raw) || e != nil {
		return ErrUnavailable
	}
	copy := make([]byte, len(raw))
	if n, e := f.ReadAt(copy, 0); n != len(raw) || e != nil || !bytes.Equal(copy, raw) {
		return ErrUnavailable
	}
	var extra [1]byte
	if n, e := f.ReadAt(extra[:], int64(len(raw))); n != 0 || e != io.EOF {
		return ErrUnavailable
	}
	if verify() != nil || f.Sync() != nil || syncParent() != nil {
		return ErrUnavailable
	}
	closed = true
	if f.Close() != nil {
		return ErrUnavailable
	}
	return nil
}
