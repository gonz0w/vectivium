//go:build vectivium_pair_source

package inspectorpair

import "encoding/binary"

// Route2Source is detached configuration DATA. Structural validation does not
// establish role/anchor consistency across routes, authentication or readiness.
// InspectorName/server anchor apply to both explicitly distinct endpoints.
type Route2Source struct {
	ID, PublicName, PolicyPin                  string
	PublicPort                                 uint16
	FrontendPeers                              []string
	ControlAddress, DataAddress, InspectorName string
	ControlPort, DataPort                      uint16
	ServerAnchor, FrontendAnchor               [32]byte
}

// BuildDescriptor2Source encodes only AGPAIR2/M2-H1/3. No sorting, inference,
// endpoint fallback, keys, TLS, history or process operation occurs. Input must
// not be mutated concurrently; the returned bounded bytes are caller-owned.
func BuildDescriptor2Source(generation string, routes []Route2Source) ([]byte, error) {
	n, err := descriptor2Size(generation, routes)
	if err != nil {
		return nil, err
	}
	w := descriptor2Writer{out: make([]byte, n)}
	w.put([]byte("AGPAIR2\n"))
	w.put([]byte(generation))
	w.put([]byte("M2-H1/3"))
	w.u8(len(routes))
	for _, r := range routes {
		w.str8(r.ID)
		w.str16(r.PublicName)
		w.u16(int(r.PublicPort))
		w.put([]byte(r.PolicyPin))
		w.u8(len(r.FrontendPeers))
		for _, peer := range r.FrontendPeers {
			w.str16(peer)
		}
		w.str8(r.ControlAddress)
		w.u16(int(r.ControlPort))
		w.str8(r.DataAddress)
		w.u16(int(r.DataPort))
		w.str16(r.InspectorName)
		w.put(r.ServerAnchor[:])
		w.put(r.FrontendAnchor[:])
	}
	for _, limit := range []uint32{4096, 5120, 2048, 4096, 4096} {
		w.u32(limit)
	}
	w.u8(4)
	w.u8(8)
	if w.bad || w.at != n {
		return nil, errDescriptor
	}
	return w.out, nil
}

// Every count and individual grammar/length is checked before output allocation
// or writing. The sum is bounded by these small maxima before the8192 ceiling.
func descriptor2Size(generation string, routes []Route2Source) (int, error) {
	if !lowerHex(generation, 32) || len(routes) < 1 || len(routes) > 8 {
		return 0, errDescriptor
	}
	n := 8 + 32 + 7 + 1 + 22
	previous := ""
	authorities := make(map[string]map[uint16]bool, len(routes))
	for _, r := range routes {
		if !identifier(r.ID) || r.ID <= previous || !dns(r.PublicName) || r.PublicPort == 0 || !lowerHex(r.PolicyPin, 64) || len(r.FrontendPeers) < 1 || len(r.FrontendPeers) > 8 || !canonicalIP(r.ControlAddress) || !canonicalIP(r.DataAddress) || r.ControlPort == 0 || r.DataPort == 0 || r.ControlAddress == r.DataAddress && r.ControlPort == r.DataPort || !dns(r.InspectorName) {
			return 0, errDescriptor
		}
		previous = r.ID
		ports := authorities[r.PublicName]
		if ports == nil {
			ports = make(map[uint16]bool)
			authorities[r.PublicName] = ports
		}
		if ports[r.PublicPort] {
			return 0, errDescriptor
		}
		ports[r.PublicPort] = true
		n += 1 + len(r.ID) + 2 + len(r.PublicName) + 2 + 64 + 1 + 1 + len(r.ControlAddress) + 2 + 1 + len(r.DataAddress) + 2 + 2 + len(r.InspectorName) + 64
		last := ""
		for _, peer := range r.FrontendPeers {
			if !dns(peer) || peer <= last {
				return 0, errDescriptor
			}
			last = peer
			n += 2 + len(peer)
		}
		if n > 8192 {
			return 0, errDescriptor
		}
	}
	return n, nil
}

type descriptor2Writer struct {
	out []byte
	at  int
	bad bool
}

func (w *descriptor2Writer) put(b []byte) {
	if w.bad || len(b) > len(w.out)-w.at {
		w.bad = true
		return
	}
	w.at += copy(w.out[w.at:], b)
}
func (w *descriptor2Writer) u8(n int) {
	if n < 0 || n > 255 {
		w.bad = true
		return
	}
	w.put([]byte{byte(n)})
}
func (w *descriptor2Writer) u16(n int) {
	if n < 0 || n > 65535 {
		w.bad = true
		return
	}
	var b [2]byte
	binary.BigEndian.PutUint16(b[:], uint16(n))
	w.put(b[:])
}
func (w *descriptor2Writer) u32(n uint32) {
	var b [4]byte
	binary.BigEndian.PutUint32(b[:], n)
	w.put(b[:])
}
func (w *descriptor2Writer) str8(s string)  { w.u8(len(s)); w.put([]byte(s)) }
func (w *descriptor2Writer) str16(s string) { w.u16(len(s)); w.put([]byte(s)) }
