//go:build openbsd && vectivium_standalone_source

package standalone

import "io"

// Check only engine births. A broken engine installation must not disable
// control STOP or the terminal inventory/lock checks performed by its client.
func (s *nativeStore) admitEngine() bool {
	etc, err := s.open(s.root, "etc", true, 0755)
	if err != nil {
		return false
	}
	passwd, err := s.readMode(etc, "passwd", 1<<20, 0644)
	if err != nil {
		return false
	}
	groups, err := s.readMode(etc, "group", 1<<20, 0644)
	if err != nil {
		return false
	}
	parent, err := s.open(s.root, "var", true, 0755)
	if err != nil {
		return false
	}
	jail, err := s.open(parent, "haproxy", true, 0755)
	if err != nil {
		return false
	}
	before, err := s.stat(jail)
	if err != nil {
		return false
	}
	// Readdirnames(1) must report EOF, not just an empty result on error.
	names, err := jail.file.Readdirnames(1)
	if err != io.EOF || !engineAllowed(string(passwd), string(groups), len(names), lookupEngine) ||
		!s.name(parent, jail, "haproxy", before) {
		return false
	}
	if jail.close() != nil || parent.close() != nil || etc.close() != nil {
		s.quarantine()
		return false
	}
	return true
}
