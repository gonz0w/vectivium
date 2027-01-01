//go:build vectivium_pair_source

package inspectorpair

// These controls operate only on detached public bytes/configuration. They do
// not call client/TLS/credential constructors, protected history or child/OS APIs.
import (
	"bytes"
	"crypto/sha256"
	"encoding/binary"
	"encoding/hex"
	"encoding/json"
	"os"
	"strings"
	"testing"
)

func coreDescriptor2Fixture(t *testing.T) ([]byte, []byte) {
	t.Helper()
	raw, err := os.ReadFile("testdata/agpair2_m2_h1_3.json")
	if err != nil {
		t.Fatal(err)
	}
	var f struct {
		Descriptor string `json:"descriptor_hex"`
		Prepared   string `json:"prepared_hex"`
	}
	if json.Unmarshal(raw, &f) != nil {
		t.Fatal("literal fixture")
	}
	d, e1 := hex.DecodeString(f.Descriptor)
	q, e2 := hex.DecodeString(f.Prepared)
	if e1 != nil || e2 != nil || len(d) != 326 || len(q) != 104 {
		t.Fatal("literal lengths")
	}
	return d, q
}

func literalRoute2() Route2Source {
	r := Route2Source{ID: "app_primary", PublicName: "app.example.test", PublicPort: 443, PolicyPin: strings.Repeat("01", 32), FrontendPeers: []string{"front-a.internal.test", "front-b.internal.test"}, ControlAddress: "192.0.2.10", ControlPort: 8443, DataAddress: "192.0.2.20", DataPort: 9443, InspectorName: "inspect.internal.test"}
	for i := 0; i < 32; i++ {
		r.ServerAnchor[i], r.FrontendAnchor[i] = byte(i), byte(255-i)
	}
	return r
}

// This independent spec expression is not a production pairing/allow operation.
func descriptor2TupleData(raw []byte) [104]byte {
	var q [104]byte
	copy(q[:8], "AGCHECK1")
	copy(q[8:40], raw[8:40])
	d, c := sha256.Sum256(raw), sha256.Sum256(raw[40:47])
	copy(q[40:72], d[:])
	copy(q[72:], c[:])
	return q
}

func TestDescriptor2BuilderMatchesIndependentLiteral(t *testing.T) {
	literal, q := coreDescriptor2Fixture(t)
	got, err := BuildDescriptor2Source("0123456789abcdef0123456789abcdef", []Route2Source{literalRoute2()})
	if err != nil || !bytes.Equal(got, literal) || cap(got) != len(got) {
		t.Fatal("builder differs from independently serialized literal")
	}
	computed := descriptor2TupleData(got)
	if !bytes.Equal(computed[:], q) {
		t.Fatal("full version/profile/endpoint digest binding")
	}
}

func TestDescriptor2ProjectionAndCopiesAreData(t *testing.T) {
	literal, _ := coreDescriptor2Fixture(t)
	d, err := parseDescriptor(literal)
	if err != nil {
		t.Fatal(err)
	}
	p, err := d.pairProjection()
	if err != nil || p.Version != 2 || p.Profile != "M2-H1/3" || p.Generation != "0123456789abcdef0123456789abcdef" || len(p.Routes) != 1 {
		t.Fatal("explicit version/profile")
	}
	r := p.Routes[0]
	want := literalRoute2()
	if r.ID != want.ID || r.PublicName != want.PublicName || r.PublicPort != want.PublicPort || r.PolicyPin != want.PolicyPin || !slicesEqual(r.FrontendPeers, want.FrontendPeers) || r.InspectorAddress != want.ControlAddress || r.InspectorPort != want.ControlPort || r.DataAddress != want.DataAddress || r.DataPort != want.DataPort || r.InspectorName != want.InspectorName || r.ServerAnchor != want.ServerAnchor || r.FrontendAnchor != want.FrontendAnchor {
		t.Fatal("both endpoints/route/anchors")
	}
	literal[0] = 'X'
	p.Routes[0].FrontendPeers[0] = "changed.invalid"
	owned := d.ownedBytes()
	owned[0] = 'X'
	again, err := d.pairProjection()
	if err != nil || again.Version != 2 || again.Routes[0].FrontendPeers[0] != "front-a.internal.test" || d.ownedBytes()[0] != 'A' {
		t.Fatal("projection/caller alias")
	}
}

func slicesEqual(a, b []string) bool {
	return len(a) == len(b) && strings.Join(a, "\x00") == strings.Join(b, "\x00")
}

func TestDescriptor2PreservesAGPAIR1ControlOnly(t *testing.T) {
	old, oldQ := fixture(t)
	d, err := parseDescriptor(old)
	if err != nil {
		t.Fatal(err)
	}
	p, err := d.pairProjection()
	if err != nil || p.Version != 1 || p.Profile != "M2-H1/1" || len(p.Routes) != 1 || p.Routes[0].InspectorAddress != "192.0.2.10" || p.Routes[0].InspectorPort != 8443 || p.Routes[0].DataAddress != "" || p.Routes[0].DataPort != 0 || !bytes.Equal(d.ownedBytes(), old) {
		t.Fatal("old projection acquired DATA or changed bytes")
	}
	q := descriptor2TupleData(old)
	if !bytes.Equal(q[:], oldQ) {
		t.Fatal("old independent tuple changed")
	}
}

func TestDescriptor2EndpointChangesBindFullDigest(t *testing.T) {
	base := literalRoute2()
	raw, _ := BuildDescriptor2Source("0123456789abcdef0123456789abcdef", []Route2Source{base})
	q := descriptor2TupleData(raw)
	for _, tc := range []struct {
		name string
		r    Route2Source
	}{
		{"data_address", func() Route2Source { r := base; r.DataAddress = "192.0.2.21"; return r }()},
		{"data_port", func() Route2Source { r := base; r.DataPort = 9444; return r }()},
		{"control_address", func() Route2Source { r := base; r.ControlAddress = "192.0.2.11"; return r }()},
		{"control_port", func() Route2Source { r := base; r.ControlPort = 8444; return r }()},
	} {
		got, err := BuildDescriptor2Source("0123456789abcdef0123456789abcdef", []Route2Source{tc.r})
		if err != nil {
			t.Fatal(tc.name, err)
		}
		changedQ := descriptor2TupleData(got)
		if q == changedQ || !bytes.Equal(q[72:], changedQ[72:]) {
			t.Fatal("full D changes, C stays profile-bound", tc.name)
		}
		d, err := parseDescriptor(got)
		if err != nil {
			t.Fatal(tc.name, err)
		}
		p, err := d.pairProjection()
		if err != nil || p.Routes[0].InspectorAddress != tc.r.ControlAddress || p.Routes[0].InspectorPort != tc.r.ControlPort || p.Routes[0].DataAddress != tc.r.DataAddress || p.Routes[0].DataPort != tc.r.DataPort {
			t.Fatal("endpoint inference/cross-change", tc.name)
		}
	}
}

func TestDescriptor2TupleDistinctionAndIPRules(t *testing.T) {
	for _, tc := range []struct {
		address string
		port    uint16
		valid   bool
	}{
		{"192.0.2.10", 8443, false}, // exact same tuple
		{"192.0.2.10", 9443, true},  // same address, distinct explicit port
		{"192.0.2.20", 8443, true},  // same port, distinct canonical address
		{"2001:db8::20", 9443, true},
		{"2001:0db8::20", 9443, false},
		{"::ffff:192.0.2.20", 9443, false},
		{"fe80::1%em0", 9443, false},
		{"0.0.0.0", 9443, false}, {"::", 9443, false},
		{"224.0.0.1", 9443, false}, {"ff02::1", 9443, false},
		{"255.255.255.255", 9443, false}, {"192.0.2.020", 9443, false},
		{"inspect.internal.test", 9443, false}, {"192.0.2.20", 0, false},
	} {
		r := literalRoute2()
		r.DataAddress, r.DataPort = tc.address, tc.port
		got, err := BuildDescriptor2Source("0123456789abcdef0123456789abcdef", []Route2Source{r})
		if (err == nil) != tc.valid {
			t.Fatal("endpoint grammar", tc)
		}
		if err == nil {
			if _, err := parseDescriptor(got); err != nil {
				t.Fatal("builder/parser endpoint agreement", tc)
			}
		}
	}
}

func TestDescriptor2RejectsHeaderSwapsAndAllTruncations(t *testing.T) {
	raw, _ := coreDescriptor2Fixture(t)
	for _, pair := range [][2]string{{"AGPAIR1\n", "M2-H1/3"}, {"AGPAIR2\n", "M2-H1/1"}, {"AGPAIR2\n", "M2-H1/2"}, {"AGPAIR3\n", "M2-H1/3"}} {
		bad := bytes.Clone(raw)
		copy(bad[:8], pair[0])
		copy(bad[40:47], pair[1])
		if _, err := parseDescriptor(bad); err == nil {
			t.Fatal("unknown/mixed header pair", pair)
		}
	}
	for n := 0; n < len(raw); n++ {
		if _, err := parseDescriptor(raw[:n]); err == nil {
			t.Fatal("truncation", n)
		}
	}
	for _, bad := range [][]byte{append(bytes.Clone(raw), 0), make([]byte, 8193)} {
		if _, err := parseDescriptor(bad); err == nil {
			t.Fatal("trailing/global size")
		}
	}
}

func TestDescriptor2RejectsWireEndpointAndLimitChanges(t *testing.T) {
	raw, _ := coreDescriptor2Fixture(t)
	dataAt := bytes.Index(raw, []byte("192.0.2.20"))
	controlAt := bytes.Index(raw, []byte("192.0.2.10"))
	if dataAt < 0 || controlAt < 0 {
		t.Fatal("literal endpoint positions")
	}
	badTuple := bytes.Clone(raw)
	copy(badTuple[dataAt:dataAt+10], "192.0.2.10")
	binary.BigEndian.PutUint16(badTuple[dataAt+10:dataAt+12], 8443)
	badDataPort, badControlPort := bytes.Clone(raw), bytes.Clone(raw)
	binary.BigEndian.PutUint16(badDataPort[dataAt+10:dataAt+12], 0)
	binary.BigEndian.PutUint16(badControlPort[controlAt+10:controlAt+12], 0)
	cases := [][]byte{badTuple, badDataPort, badControlPort}
	for _, index := range []int{len(raw) - 22, len(raw) - 18, len(raw) - 14, len(raw) - 10, len(raw) - 6, len(raw) - 2, len(raw) - 1} {
		bad := bytes.Clone(raw)
		bad[index] ^= 1
		cases = append(cases, bad)
	}
	for i, bad := range cases {
		if _, err := parseDescriptor(bad); err == nil {
			t.Fatal("wire mutation", i)
		}
	}
}

func TestDescriptor2BuilderRefusesBoundsOrderAndDuplicates(t *testing.T) {
	for _, g := range []string{"", strings.Repeat("0", 31), strings.Repeat("0", 33), strings.Repeat("A", 32), strings.Repeat("x", 8193)} {
		if out, err := BuildDescriptor2Source(g, []Route2Source{literalRoute2()}); err == nil || out != nil {
			t.Fatal("generation bounds")
		}
	}
	for _, rs := range [][]Route2Source{nil, make([]Route2Source, 9)} {
		if out, err := BuildDescriptor2Source(strings.Repeat("0", 32), rs); err == nil || out != nil {
			t.Fatal("route count")
		}
	}
	for _, change := range []func(*Route2Source){
		func(r *Route2Source) { r.ID = strings.Repeat("a", 33) },
		func(r *Route2Source) { r.PublicName = strings.Repeat("a", 254) },
		func(r *Route2Source) { r.PublicPort = 0 },
		func(r *Route2Source) { r.PolicyPin = strings.Repeat("a", 63) },
		func(r *Route2Source) { r.PolicyPin = strings.Repeat("A", 64) },
		func(r *Route2Source) { r.FrontendPeers = nil },
		func(r *Route2Source) { r.FrontendPeers = make([]string, 9) },
		func(r *Route2Source) { r.FrontendPeers = []string{"front-b.internal.test", "front-a.internal.test"} },
		func(r *Route2Source) { r.FrontendPeers = []string{"front-a.internal.test", "front-a.internal.test"} },
		func(r *Route2Source) { r.ControlAddress = strings.Repeat("a", 46) },
		func(r *Route2Source) { r.ControlPort = 0 },
		func(r *Route2Source) { r.DataAddress = "" },
		func(r *Route2Source) { r.InspectorName = "Inspect.internal.test" },
	} {
		r := literalRoute2()
		change(&r)
		if out, err := BuildDescriptor2Source(strings.Repeat("0", 32), []Route2Source{r}); err == nil || out != nil {
			t.Fatal("invalid route")
		}
	}
	a, b := literalRoute2(), literalRoute2()
	b.ID, b.PublicName = "b", "b.example.test"
	for _, rs := range [][]Route2Source{{b, a}, {a, a}, {func() Route2Source { x := a; x.ID = "a"; return x }(), func() Route2Source { x := a; x.ID = "b"; return x }()}} {
		if out, err := BuildDescriptor2Source(strings.Repeat("0", 32), rs); err == nil || out != nil {
			t.Fatal("ordering/duplicate authority")
		}
	}
}

func boundaryRoutes2(publicLength int) []Route2Source {
	routes := make([]Route2Source, 8)
	for i := range routes {
		r := literalRoute2()
		r.ID = string(rune('a' + i))
		r.PublicName = r.ID + ".example.test"
		r.FrontendPeers = nil
		for j := 0; j < 8; j++ {
			// Eight distinct sorted100-byte canonical DNS peers, two labels.
			r.FrontendPeers = append(r.FrontendPeers, string(rune('a'+j))+strings.Repeat("x", 62)+"."+strings.Repeat("y", 36))
		}
		routes[i] = r
	}
	routes[0].PublicName = "a." + strings.Repeat("x", publicLength-2)
	return routes
}

func TestDescriptor2Exact8192And8193WireCeiling(t *testing.T) {
	// Independent layout arithmetic:70fixed bytes +8*(214+8*100),
	// plus10 bytes for first public name24 instead of14, is exactly8192.
	raw, err := BuildDescriptor2Source(strings.Repeat("0", 32), boundaryRoutes2(24))
	if err != nil || len(raw) != 8192 {
		t.Fatal("inclusive8192 ceiling", len(raw), err)
	}
	if _, err := parseDescriptor(raw); err != nil {
		t.Fatal("exact-cap parser", err)
	}
	if out, err := BuildDescriptor2Source(strings.Repeat("0", 32), boundaryRoutes2(25)); err == nil || out != nil {
		t.Fatal("builder accepted8193")
	}
	// Independent wire insertion changes only first public DNS length/data;
	// this is structurally valid8193 data, not an artificial trailing byte.
	tooBig := append(bytes.Clone(raw[:76]), 'x')
	tooBig = append(tooBig, raw[76:]...)
	binary.BigEndian.PutUint16(tooBig[50:52], 25)
	if len(tooBig) != 8193 {
		t.Fatal("wire boundary construction")
	}
	if _, err := parseDescriptor(tooBig); err == nil {
		t.Fatal("parser accepted8193")
	}
}

func TestDescriptor2BuilderOutputDoesNotAliasInputs(t *testing.T) {
	r := literalRoute2()
	raw, err := BuildDescriptor2Source(strings.Repeat("0", 32), []Route2Source{r})
	if err != nil {
		t.Fatal(err)
	}
	before := bytes.Clone(raw)
	r.FrontendPeers[0] = "changed.invalid"
	r.ControlAddress, r.DataAddress = "127.0.0.1", "127.0.0.2"
	r.ServerAnchor[0] ^= 1
	if !bytes.Equal(raw, before) {
		t.Fatal("builder input alias")
	}
}
