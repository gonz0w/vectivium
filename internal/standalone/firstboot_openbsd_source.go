//go:build openbsd && (amd64 || arm64) && vectivium_standalone_source

package standalone

import (
	"bytes"
	"encoding/json"
	"io"
	"sort"

	"golang.org/x/sys/unix"
)

const firstBootIntentName = "first-boot.intent"
const firstBootReadyName = "first-boot.ready"

// Bind actual model, explicit trust and every supplied backend root while
// public.pem is absent. This is deferred setup identity, not positive crypto or
// traffic acceptance; ordinary first-boot admission must establish those.
func (s *nativeStore) firstBootInputs() ([]byte, error) {
	if !s.live() || !s.initialACME || s.openMaintenance() != nil {
		return nil, ErrUnavailable
	}
	model, e := s.readFile(s.inputDir, "model.json", 65536)
	if e != nil {
		return nil, e
	}
	material, e := planForInput(model)
	if e != nil {
		return nil, e
	}
	names, e := s.names(s.inputDir, 35)
	if e != nil && e != io.EOF || len(names) != len(material) {
		return nil, ErrUnavailable
	}
	want := []string{"model.json"}
	values := map[string]string{"model.json": digest(model)}
	for _, name := range material {
		if name == "public.pem" {
			continue
		}
		want = append(want, name)
		raw, e := s.readFile(s.inputDir, name, 32768)
		if e != nil || !materialShape(raw, false) {
			return nil, ErrUnavailable
		}
		values[name] = digest(raw)
	}
	sort.Strings(names)
	sort.Strings(want)
	if len(names) != len(want) {
		return nil, ErrUnavailable
	}
	for i := range want {
		if names[i] != want[i] {
			return nil, ErrUnavailable
		}
	}
	raw, roots, e := s.readCertificateTrust()
	if e != nil || !bytes.Equal(raw, s.certificatePolicyBytes) || !bytes.Equal(roots, s.certificateRoots) {
		return nil, ErrUnavailable
	}
	values["certificate-policy"] = digest(raw)
	values["frontend-trust"] = digest(roots)
	encoded, e := json.Marshal(values)
	if e != nil {
		return nil, ErrUnavailable
	}
	return []byte("VWBOOT1\n" + digest(encoded) + "\n"), nil
}

func (s *nativeStore) firstBootIntent(binding []byte) error {
	if s.openMaintenance() != nil || !validFirstBootBinding(binding) {
		return ErrUnavailable
	}
	_, e := s.writeNew(s.maintenance.config, firstBootIntentName, binding)
	return e
}
func (s *nativeStore) firstBootComplete(binding []byte) error {
	intent, e := s.readFile(s.maintenance.config, firstBootIntentName, 73)
	if e != nil || !validFirstBootBinding(binding) || !bytes.Equal(intent, binding) {
		return ErrUnavailable
	}
	_, e = s.writeNew(s.maintenance.config, firstBootReadyName, binding)
	return e
}

// Incomplete enable/setup never becomes retry authority after helper restart.
// These immutable markers remain even after successful first-boot provisioning.
func (s *nativeStore) firstBootSelection() ([]byte, error) {
	if s.openMaintenance() != nil {
		return nil, ErrUnavailable
	}
	var st unix.Stat_t
	e := unix.Fstatat(s.maintenance.config.fd(), firstBootIntentName, &st, unix.AT_SYMLINK_NOFOLLOW)
	if e == unix.ENOENT {
		if unix.Fstatat(s.maintenance.config.fd(), firstBootReadyName, &st, unix.AT_SYMLINK_NOFOLLOW) != unix.ENOENT {
			return nil, ErrUnavailable
		}
		return nil, nil
	}
	if e != nil {
		return nil, ErrUnavailable
	}
	intent, e := s.readFile(s.maintenance.config, firstBootIntentName, 73)
	if e != nil || !validFirstBootBinding(intent) {
		return nil, ErrUnavailable
	}
	ready, e := s.readFile(s.maintenance.config, firstBootReadyName, 73)
	if e != nil || !bytes.Equal(ready, intent) {
		return nil, ErrUnavailable
	}
	return ready, nil
}
