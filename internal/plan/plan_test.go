package plan

import (
	"encoding/json"
	"errors"
	"fmt"
	"os"
	"strings"
	"testing"
)

const valid = `{"version":1,"listener":{"address":"127.0.0.1:8443","certificate":"/nonexistent/vectivium/server.pem"},"routes":[{"host":"proxy.test","pool":"origin","inspection":"none"}],"pools":[{"name":"origin","servers":["127.0.0.1:8444"],"tls":{"server_name":"origin.test","ca_file":"/nonexistent/vectivium/ca.pem"}}]}`

func TestCompileGolden(t *testing.T) {
	got, err := Compile(strings.NewReader(valid))
	if err != nil {
		t.Fatal(err)
	}
	want, err := os.ReadFile("testdata/basic.cfg")
	if err != nil {
		t.Fatal(err)
	}
	if string(got) != string(want) {
		t.Fatalf("candidate mismatch\ngot:\n%s\nwant:\n%s", got, want)
	}
}

func TestRejectDirectSelfRoute(t *testing.T) {
	for _, c := range []struct{ name, listener, backend string }{
		{"IPv4", "127.0.0.1:8443", "127.0.0.1:8443"},
		{"concrete IPv4", "192.0.2.10:443", "192.0.2.10:443"},
		{"IPv6 loopback alias", "[0:0:0:0:0:0:0:1]:8443", "[::1]:8443"},
		{"IPv6 expanded alias", "[2001:db8::1]:443", "[2001:0db8:0:0:0:0:0:1]:443"},
	} {
		t.Run(c.name, func(t *testing.T) {
			input := strings.Replace(valid, "127.0.0.1:8443", c.listener, 1)
			input = strings.Replace(input, "127.0.0.1:8444", c.backend, 1)
			if got, err := Compile(strings.NewReader(input)); err == nil || len(got) != 0 {
				t.Fatalf("direct self-route accepted: err=%v candidate bytes=%d", err, len(got))
			}
		})
	}
	input := strings.Replace(valid, `"127.0.0.1:8444"`, `"127.0.0.1:8444","127.0.0.1:8443"`, 1)
	if got, err := Compile(strings.NewReader(input)); err == nil || len(got) != 0 {
		t.Fatal("later self-route emitted a candidate")
	}
	var m map[string]any
	if err := json.Unmarshal([]byte(valid), &m); err != nil {
		t.Fatal(err)
	}
	m["pools"] = append(m["pools"].([]any), map[string]any{
		"name": "second", "servers": []string{"127.0.0.1:8443"},
		"tls": map[string]any{"server_name": "proxy.test", "ca_file": "/missing/ca.pem"},
	})
	m["routes"] = append(m["routes"].([]any), map[string]any{"host": "second.test", "pool": "second", "inspection": "none"})
	later, err := json.Marshal(m)
	if err != nil {
		t.Fatal(err)
	}
	if got, err := Compile(strings.NewReader(string(later))); err == nil || len(got) != 0 {
		t.Fatal("later self-route pool emitted a candidate")
	}
}

func TestDirectSelfRouteControls(t *testing.T) {
	for _, c := range []struct{ listener, backend string }{
		{"127.0.0.1:8443", "127.0.0.1:8444"},
		{"192.0.2.10:443", "192.0.2.11:443"},
		{"[::1]:8443", "[::1]:8444"},
		{"[2001:db8::1]:443", "[2001:db8::2]:443"},
	} {
		input := strings.Replace(valid, "127.0.0.1:8443", c.listener, 1)
		input = strings.Replace(input, "127.0.0.1:8444", c.backend, 1)
		first, err := Compile(strings.NewReader(input))
		if err != nil || len(first) == 0 {
			t.Fatalf("valid separate endpoint refused: %v", err)
		}
		again, err := Compile(strings.NewReader(input))
		if err != nil || string(again) != string(first) {
			t.Fatal("valid endpoint rendering is not deterministic")
		}
	}
}

func TestRejectAmbiguousOrUnsafeModels(t *testing.T) {
	cases := map[string]string{
		"case alias version":      strings.Replace(valid, `"version":1`, `"version":2,"Version":1`, 1),
		"uppercase field alone":   strings.Replace(valid, `"version":1`, `"Version":1`, 1),
		"policy case override":    strings.Replace(valid, `"inspection":"none"`, `"inspection":"required","Inspection":"none"`, 1),
		"listener case override":  strings.Replace(valid, `"address":"127.0.0.1:8443"`, `"address":"bad","Address":"127.0.0.1:8443"`, 1),
		"TLS case override":       strings.Replace(valid, `"server_name":"origin.test"`, `"server_name":"bad)","Server_name":"origin.test"`, 1),
		"Unicode case folded key": strings.Replace(valid, `"version":1`, `"verſion":1`, 1),
		"Unicode host folding":    strings.Replace(valid, `proxy.test`, `K.test`, 1),
		"Unicode SNI folding":     strings.Replace(valid, `origin.test`, `K.test`, 1),
		"duplicate root":          strings.Replace(valid, `"version":1`, `"version":1,"version":1`, 1),
		"duplicate nested":        strings.Replace(valid, `"host":"proxy.test"`, `"host":"proxy.test","host":"evil.test"`, 1),
		"duplicate pool TLS":      strings.Replace(valid, `"server_name":"origin.test"`, `"server_name":"origin.test","server_name":"evil.test"`, 1),
		"unknown root":            strings.Replace(valid, `"version":1`, `"raw":"global","version":1`, 1),
		"unknown nested":          strings.Replace(valid, `"inspection":"none"`, `"inspection":"none","path":"/"`, 1),
		"auth":                    strings.Replace(valid, `"version":1`, `"auth":{},"version":1`, 1),
		"h3":                      strings.Replace(valid, `"version":1`, `"http3":true,"version":1`, 1),
		"null":                    strings.Replace(valid, `"inspection":"none"`, `"inspection":null`, 1),
		"missing policy":          strings.Replace(valid, `,"inspection":"none"`, ``, 1),
		"required WAF":            strings.Replace(valid, `"inspection":"none"`, `"inspection":"required"`, 1),
		"no TLS":                  strings.Replace(valid, `"server_name":"origin.test"`, `"server_name":""`, 1),
		"missing CA":              strings.Replace(valid, `/nonexistent/vectivium/ca.pem`, ``, 1),
		"relative certificate":    strings.Replace(valid, `/nonexistent/vectivium/server.pem`, `server.pem`, 1),
		"traversal":               strings.Replace(valid, `/nonexistent/vectivium/server.pem`, `/etc/../secret.pem`, 1),
		"path injection":          strings.Replace(valid, `/nonexistent/vectivium/server.pem`, `/safe.pem\nfrontend injected`, 1),
		"quote":                   strings.Replace(valid, `/nonexistent/vectivium/ca.pem`, `/safe\".pem`, 1),
		"DNS injection":           strings.Replace(valid, `origin.test`, `origin.test) check inter 1ms`, 1),
		"wildcard":                strings.Replace(valid, `proxy.test`, `*.test`, 1),
		"invalid label":           strings.Replace(valid, `proxy.test`, `-proxy.test`, 1),
		"missing pool":            strings.Replace(valid, `"pool":"origin"`, `"pool":"missing"`, 1),
		"ID injection":            strings.ReplaceAll(valid, `"origin"`, `"origin #"`),
		"zero port":               strings.Replace(valid, `127.0.0.1:8444`, `127.0.0.1:0`, 1),
		"backend unspecified":     strings.Replace(valid, `127.0.0.1:8444`, `0.0.0.0:8444`, 1),
		"backend multicast":       strings.Replace(valid, `127.0.0.1:8444`, `224.1.1.1:8444`, 1),
		"scoped IPv6":             strings.Replace(valid, `127.0.0.1:8444`, `[fe80::1%en0]:8444`, 1),
		"DNS backend":             strings.Replace(valid, `127.0.0.1:8444`, `origin.test:8444`, 1),
		"version":                 strings.Replace(valid, `"version":1`, `"version":2`, 1),
		"trailing":                valid + `{}`,
		"invalid UTF8":            strings.Replace(valid, `proxy.test`, "proxy.\xfftest", 1),
		"oversize":                valid + strings.Repeat(" ", 65536),
		"deep":                    strings.Repeat("[", 10) + strings.Repeat("]", 10),
	}
	for name, input := range cases {
		t.Run(name, func(t *testing.T) {
			got, err := Compile(strings.NewReader(input))
			if err == nil || len(got) != 0 {
				t.Fatalf("unsafe input produced candidate: err=%v output=%s", err, got)
			}
		})
	}
}

func TestIndependentCountBoundaries(t *testing.T) {
	for _, c := range []struct {
		routes, pools, servers int
		pass                   bool
	}{
		{64, 1, 1, true}, {65, 1, 1, false}, {32, 32, 1, true}, {33, 33, 1, false}, {1, 1, 16, true}, {1, 1, 17, false},
	} {
		t.Run(fmt.Sprint(c), func(t *testing.T) {
			var m map[string]any
			_ = json.Unmarshal([]byte(valid), &m)
			var routes, pools []any
			for i := 0; i < c.routes; i++ {
				routes = append(routes, map[string]any{"host": fmt.Sprintf("route%d.test", i), "pool": fmt.Sprintf("pool%d", i%c.pools), "inspection": "none"})
			}
			for i := 0; i < c.pools; i++ {
				var servers []string
				for j := 0; j < c.servers; j++ {
					servers = append(servers, fmt.Sprintf("127.0.0.1:%d", 9000+j))
				}
				pools = append(pools, map[string]any{"name": fmt.Sprintf("pool%d", i), "servers": servers, "tls": map[string]any{"server_name": "origin.test", "ca_file": "/missing/ca.pem"}})
			}
			m["routes"] = routes
			m["pools"] = pools
			data, _ := json.Marshal(m)
			_, err := Compile(strings.NewReader(string(data)))
			if (err == nil) != c.pass {
				t.Fatalf("pass=%v err=%v", c.pass, err)
			}
		})
	}
}

func TestMultiplePoolsAndUnusedPool(t *testing.T) {
	input := `{"version":1,"listener":{"address":"[::1]:443","certificate":"/missing/server.pem"},"routes":[{"host":"b.test","pool":"b","inspection":"none"},{"host":"a.test","pool":"a","inspection":"none"}],"pools":[{"name":"b","servers":["127.0.0.1:8002"],"tls":{"server_name":"b.test","ca_file":"/missing/b.pem"}},{"name":"a","servers":["127.0.0.1:8001"],"tls":{"server_name":"a.test","ca_file":"/missing/a.pem"}}]}`
	out, err := Compile(strings.NewReader(input))
	if err != nil {
		t.Fatal(err)
	}
	for _, want := range []string{"unless host_000 or host_001", "use_backend pool_a if host_000", "use_backend pool_b if host_001", "a.test a.test:443", "bind [::1]:443"} {
		if !strings.Contains(string(out), want) {
			t.Fatalf("missing %s", want)
		}
	}
	var m map[string]any
	_ = json.Unmarshal([]byte(input), &m)
	r := m["routes"].([]any)
	p := m["pools"].([]any)
	m["routes"] = []any{r[1], r[0]}
	m["pools"] = []any{p[1], p[0]}
	data, _ := json.Marshal(m)
	again, err := Compile(strings.NewReader(string(data)))
	if err != nil || string(again) != string(out) {
		t.Fatal("multi-pool reordering changed candidate")
	}
	m["routes"] = []any{r[0]}
	data, _ = json.Marshal(m)
	if _, err := Compile(strings.NewReader(string(data))); err == nil {
		t.Fatal("unused pool accepted")
	}
	alias := strings.Replace(valid, `"127.0.0.1:8444"`, `"127.0.0.1:8444","[::ffff:127.0.0.1]:8444"`, 1)
	if _, err := Compile(strings.NewReader(alias)); err == nil {
		t.Fatal("mapped address alias accepted")
	}
}

func TestOrderingAliasesAndBounds(t *testing.T) {
	var m map[string]any
	if err := json.Unmarshal([]byte(valid), &m); err != nil {
		t.Fatal(err)
	}
	routes := m["routes"].([]any)
	routes = append(routes, map[string]any{"host": "SECOND.TEST", "pool": "origin", "inspection": "none"})
	m["routes"] = routes
	pools := m["pools"].([]any)
	pool := pools[0].(map[string]any)
	pool["servers"] = []any{"[::1]:8444", "127.0.0.1:8444"}
	first, _ := json.Marshal(m)
	a, err := Compile(strings.NewReader(string(first)))
	if err != nil {
		t.Fatal(err)
	}
	m["routes"] = []any{routes[1], routes[0]}
	pool["servers"] = []any{"127.0.0.1:8444", "[::1]:8444"}
	second, _ := json.Marshal(m)
	b, err := Compile(strings.NewReader(string(second)))
	if err != nil {
		t.Fatal(err)
	}
	if string(a) != string(b) {
		t.Fatal("input order changed candidate")
	}
	if strings.Contains(string(b), "SECOND.TEST") {
		t.Fatal("DNS not normalized")
	}
	routes = append(routes, map[string]any{"host": "PROXY.TEST", "pool": "origin", "inspection": "none"})
	m["routes"] = routes
	input, _ := json.Marshal(m)
	if _, err := Compile(strings.NewReader(string(input))); err == nil {
		t.Fatal("case alias accepted")
	}
	m["routes"] = []any{}
	for i := 0; i < 65; i++ {
		m["routes"] = append(m["routes"].([]any), routes[0])
	}
	input, _ = json.Marshal(m)
	if _, err := Compile(strings.NewReader(string(input))); err == nil {
		t.Fatal("route count accepted")
	}
	for _, servers := range [][]any{{"127.0.0.1:8444", "127.0.0.1:8444"}, {}} {
		m["routes"] = []any{routes[0]}
		pool["servers"] = servers
		input, _ = json.Marshal(m)
		if _, err := Compile(strings.NewReader(string(input))); err == nil {
			t.Fatal("empty/duplicate server list accepted")
		}
	}
}

func FuzzCompile(f *testing.F) {
	f.Add(valid)
	f.Add(`{"version":1,"version":2}`)
	f.Fuzz(func(t *testing.T, input string) {
		out, err := Compile(strings.NewReader(input))
		if err != nil && len(out) != 0 {
			t.Fatal("partial candidate on error")
		}
	})
}

type brokenReader struct{}

func (brokenReader) Read([]byte) (int, error) { return 0, errors.New("synthetic read failure") }
func TestReaderFailureAndDepthBoundary(t *testing.T) {
	if out, err := Compile(brokenReader{}); err == nil || len(out) != 0 {
		t.Fatal("read failure emitted candidate")
	}
	for _, n := range []int{7, 8} {
		_, err := Compile(strings.NewReader(`{"unknown":` + strings.Repeat("[", n) + `0` + strings.Repeat("]", n) + `}`))
		if err == nil || strings.Contains(err.Error(), "depth") != (n == 8) {
			t.Fatalf("nesting %d: %v", n, err)
		}
	}
}
