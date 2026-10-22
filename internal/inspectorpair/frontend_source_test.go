//go:build vectivium_pair_source && vectivium_guard_source

package inspectorpair

import (
	"bytes"
	"strings"
	"testing"
)

func TestFrontendLiteralBindingAndImmutableOutput(t *testing.T) {
	d, q := coreDescriptor2Fixture(t)
	c, err := RenderFrontendSource(d, "front-a.internal.test", "192.0.2.30:443")
	tuple := c.Tuple()
	if err != nil || !bytes.Equal(tuple[:], q) {
		t.Fatal("candidate not bound to independent full descriptor tuple")
	}
	want := c.Bytes()
	for i := range d {
		d[i] = 0
	}
	copy := c.Bytes()
	copy[0] = '!'
	if !bytes.Equal(c.Bytes(), want) {
		t.Fatal("candidate retains caller/returned storage")
	}
	text := string(want)
	for _, s := range []string{"bind 192.0.2.30:443 ssl", "server inspector 192.0.2.20:9443 ssl verify required", "verifyhost inspect.internal.test", "Aegvium-Generation 0123456789abcdef0123456789abcdef", "str(app_primary)", "app[.]example[.]test(:443)?"} {
		if !strings.Contains(text, s) {
			t.Fatalf("missing binding %q", s)
		}
	}
	if strings.Contains(text, "192.0.2.10:8443") {
		t.Fatal("CONTROL is not a data destination")
	}
}

func TestFrontendRejectsLegacyAndUnboundInput(t *testing.T) {
	d, _ := coreDescriptor2Fixture(t)
	old, _ := fixture(t)
	for _, raw := range [][]byte{nil, old, d[:len(d)-1], append(bytes.Clone(d), 0), make([]byte, 8193)} {
		if c, err := RenderFrontendSource(raw, "front-a.internal.test", "192.0.2.30:443"); err == nil || len(c.Bytes()) != 0 {
			t.Fatal("invalid DATA descriptor accepted")
		}
	}
	for _, listen := range []string{"", "0.0.0.0:443", "[::1]:443", "[::ffff:192.0.2.30]:443", "192.0.2.30:0", "192.0.2.30:0443", "192.0.2.30:443\nprogram bad", "localhost:443", "192.0.2.10:8443", "192.0.2.20:9443"} {
		if _, err := RenderFrontendSource(d, "front-a.internal.test", listen); err == nil {
			t.Fatalf("bad listener %q", listen)
		}
	}
	for _, role := range []string{"", "front-c.internal.test", "inspect.internal.test", "front-a.internal.test\nprogram bad"} {
		if _, err := RenderFrontendSource(d, role, "192.0.2.30:443"); err == nil {
			t.Fatal("unbound role")
		}
	}
}

func TestFrontendNoOriginOrNormalizedFactsFallback(t *testing.T) {
	d, _ := coreDescriptor2Fixture(t)
	c, err := RenderFrontendSource(d, "front-a.internal.test", "192.0.2.30:443")
	if err != nil {
		t.Fatal(err)
	}
	s := string(c.Bytes())
	if strings.Count(s, "\n  server ") != 1 || strings.Count(s, "http-request set-header Aegvium-") != 6 || strings.Count(s, "default_backend ") != 1 {
		t.Fatal("closed destination/context cardinality")
	}
	for _, forbidden := range []string{"accept-proxy", "accept-netscaler-cip", "set-src", "set-dst", "use-server", "resolvers ", "redispatch", "program ", "master-worker", "daemon\n", "stats socket", "option forwardfor", "unique-id-header", "http-request set-header Host", "set-uri", "set-path", "Aegvium-Client"} {
		if strings.Contains(s, forbidden) {
			t.Fatalf("unselected authority %q", forbidden)
		}
	}
	guard := strings.Index(s, "tcp-request content switch-mode http proto h1")
	firstHTTP := strings.Index(s, "\n  http-request ")
	for _, fetch := range []string{"fc_src", "fc_src_port", "fc_dst", "fc_dst_port", "ssl_fc_sni"} {
		at := strings.Index(s, " "+fetch+"\n")
		if at < 0 || at >= guard || guard >= firstHTTP {
			t.Fatal("facts must precede HTTP conversion on same session")
		}
	}
	for _, required := range []string{"no-ssl-reuse", "http-reuse never", "retries 0", "ssl-load-extra-files none", "req.hdr_names -m reg -i", "req.body_len,sub(txn.vw_size) eq 0", "var(txn.vw_seq),sub(txn.vw_previous) eq 1"} {
		if !strings.Contains(s, required) {
			t.Fatalf("missing closed rule %q", required)
		}
	}
	// The counter is initialized once, refuses its finite boundary BEFORE add,
	// and any failed store/copy refuses before any internal field is emitted.
	stop := strings.Index(s, "ge 9223372036854775807")
	add := strings.Index(s, "set-var(proc.vw_seq) var(txn.vw_previous),add(1)")
	checked := strings.Index(s, "sub(txn.vw_previous) eq 1")
	meta := strings.Index(s, "http-request set-header Aegvium-")
	if strings.Count(s, "set-var proc.vw_seq int(0)") != 1 || !(stop < add && add < checked && checked < meta) {
		t.Fatal("counter can wrap/reuse before refusal")
	}
}

func TestFrontendRouteAndDataMutationStayBound(t *testing.T) {
	r := literalRoute2()
	d, err := BuildDescriptor2Source("0123456789abcdef0123456789abcdef", []Route2Source{r})
	if err != nil {
		t.Fatal(err)
	}
	a, _ := RenderFrontendSource(d, "front-a.internal.test", "192.0.2.30:443")
	r.DataPort = 9444
	r.PublicPort = 8443
	r.PublicName = "other.example.test"
	d, err = BuildDescriptor2Source("0123456789abcdef0123456789abcdef", []Route2Source{r})
	if err != nil {
		t.Fatal(err)
	}
	b, err := RenderFrontendSource(d, "front-a.internal.test", "192.0.2.30:443")
	if err != nil || a.Tuple() == b.Tuple() {
		t.Fatal("mutations lost from full binding")
	}
	s := string(b.Bytes())
	if !strings.Contains(s, "server inspector 192.0.2.20:9444 ") || !strings.Contains(s, "other[.]example[.]test:8443$") || strings.Contains(s, "app[.]example[.]test") {
		t.Fatal("stale route/destination")
	}
}
