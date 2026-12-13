//go:build vectivium_standalone_source

package plan

import (
	"bytes"
	"encoding/json"
	"errors"
	"net/netip"
)

const StandaloneInputSource = "/etc/vectivium/standalone/input/"

// StandaloneSource is detached validated model data, not privileged admission.
// Existing preview grammar/bounds/inspection=none remain the sole route model.
type StandaloneSource struct{ model model }

func ParseStandaloneSource(raw []byte) (*StandaloneSource, error) {
	if _, err := Compile(bytes.NewReader(raw)); err != nil {
		return nil, err
	}
	var m model
	if json.Unmarshal(raw, &m) != nil || validate(&m) != nil {
		return nil, errors.New("invalid standalone model")
	}
	if m.Listener.Certificate != StandaloneInputSource+"public.pem" {
		return nil, errors.New("standalone public material reference")
	}
	for _, p := range m.Pools {
		if p.TLS.CAFile != StandaloneInputSource+"root_"+p.Name+".pem" {
			return nil, errors.New("standalone root material reference")
		}
	}
	return &StandaloneSource{model: m}, nil
}

func (s *StandaloneSource) MaterialNames() []string {
	if s == nil {
		return nil
	}
	out := []string{"public.pem"}
	for _, p := range s.model.Pools {
		out = append(out, "root_"+p.Name+".pem")
	}
	return out
}

func (s *StandaloneSource) Names() []string {
	if s == nil {
		return nil
	}
	out := make([]string, len(s.model.Routes))
	for i, r := range s.model.Routes {
		out[i] = r.Host
	}
	return out
}

// The ACME source owner uses the actual validated frontend address. HTTP-01
// has fixed port80; it cannot share a TLS listener already occupying that port.
func (s *StandaloneSource) HTTP01Address() (string, error) {
	if s == nil {
		return "", errors.New("missing standalone model")
	}
	a, e := netip.ParseAddrPort(s.model.Listener.Address)
	if e != nil || a.Port() == 80 {
		return "", errors.New("HTTP-01 listener conflict")
	}
	return a.Addr().String(), nil
}

// Render binds only fixed protected immutable generation paths, never raw config.
func (s *StandaloneSource) Render(id string) ([]byte, error) {
	if s == nil || len(id) != 64 {
		return nil, errors.New("standalone generation")
	}
	for _, c := range []byte(id) {
		if !(c >= '0' && c <= '9' || c >= 'a' && c <= 'f') {
			return nil, errors.New("standalone generation")
		}
	}
	m := s.model
	m.Pools = append([]pool(nil), m.Pools...)
	base := "/var/db/vectivium/standalone/generations/" + id + "/"
	m.Listener.Certificate = base + "public.pem"
	for i := range m.Pools {
		m.Pools[i].TLS.CAFile = base + "root_" + m.Pools[i].Name + ".pem"
	}
	// Only the privileged standalone engine uses the release package identity.
	// Do not inherit a sample config or accept these settings from the model.
	const global = `global
    nbthread 1
    ssl-load-extra-files none
    zero-warning
    user _haproxy
    group _haproxy
    chroot /var/haproxy

`
	out := append([]byte(global), render(m)...)
	if len(out) > 1048576 {
		return nil, errors.New("standalone rendered limit")
	}
	return out, nil
}
