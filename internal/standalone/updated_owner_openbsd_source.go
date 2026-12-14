//go:build openbsd && (amd64 || arm64) && vectivium_standalone_source

package standalone

import (
	"bytes"
	"context"
	"fmt"
	"runtime"
	"time"

	"golang.org/x/sys/unix"
)

// This entry is reached only by a newly invoked dedicated helper main. The
// constructor is once-per-process, so the updater cannot reinterpret itself as
// a fresh installed owner. It independently authenticates retained material;
// neither an old-helper completion digest nor an executable pathname is proof.
func (s *nativeStore) authenticateUpdatedOwner(ctx context.Context, expected string) error {
	var output unix.Stat_t
	if !identifier(expected) || unix.Fstat(1, &output) != nil || output.Mode&unix.S_IFMT != unix.S_IFIFO ||
		ctx == nil || ctx.Err() != nil || !s.live() || s.openMaintenance() != nil {
		return ErrUnavailable
	}
	r, e := s.load()
	if e != nil || r.phase != stopped || r.staged != "" || !identifier(r.current) || s.stoppedEndpointAbsent() != nil {
		return ErrUnavailable
	}
	m := s.maintenance
	sequence, e := s.maintenanceHistory(m.history, false)
	if e != nil || sequence == 0 || m.validated != nil {
		return ErrUnavailable
	}
	m.attempt, e = s.open(m.history, fmt.Sprintf("%020d", sequence), true, 0700)
	if e != nil {
		return e
	}
	raw, e := s.readFile(m.attempt, "manifest.json", 65536)
	if e != nil || digest(raw) != expected {
		return ErrUnavailable
	}
	signature, e := s.readFile(m.attempt, "manifest.sig", 16384)
	if e != nil {
		return e
	}
	key, e := s.readFile(m.attempt, "release.pub", 8192)
	if e != nil {
		return e
	}
	currentKey, e := s.readFile(m.config, "release.pub", 8192)
	if e != nil || !bytes.Equal(currentKey, key) {
		return ErrUnavailable
	}
	policy, e := s.readFile(m.config, "update.json", 65536)
	if e != nil {
		return e
	}
	pin, e := s.readFile(m.attempt, "pin.sha256", 65)
	if e != nil || string(pin) != digest(policy)+"\n" {
		return ErrUnavailable
	}
	release, e := parseUpdatedSelection(raw, policy, key, pin, expected, runtime.GOARCH, sequence, time.Now())
	if e != nil {
		return ErrUnavailable
	}
	m.policy, m.validated = bytes.Clone(policy), release
	m.key, e = s.heldBytes(m.attempt, "release.pub", key)
	if e != nil {
		return e
	}
	m.signature, e = s.heldBytes(m.attempt, "manifest.sig", signature)
	if e != nil {
		return e
	}
	m.manifest, e = s.heldBytes(m.attempt, "manifest.json", raw)
	if e != nil {
		return e
	}
	known, e := s.runOwned(ctx, nil, ownedReleaseVerify)
	if !known || e != nil || !s.releaseCurrent(release) {
		return ErrUnavailable
	}
	known, e = s.installedRelease(ctx, release)
	if !known || e != nil || !s.releaseCurrent(release) {
		return ErrUnavailable
	}
	s.updatedExpected = expected
	return nil
}
