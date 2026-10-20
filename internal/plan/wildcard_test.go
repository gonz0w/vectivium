package plan

import (
	"strings"
	"testing"
)

// These endpoint pairs are independent source-policy oracles. Accepted controls
// make no claim about native reachability, dual-stack admission or loop freedom.
func wildcardModel(listener, backend string) string {
	return strings.NewReplacer("127.0.0.1:8443", listener, "127.0.0.1:8444", backend).Replace(valid)
}

func TestRejectWildcardLoopbackSelfRoute(t *testing.T) {
	for _, c := range []struct{ name, listener, backend string }{
		{"IPv4 loopback", "0.0.0.0:8443", "127.0.0.1:8443"},
		{"IPv4 loopback second address", "0.0.0.0:8443", "127.0.0.2:8443"},
		{"IPv4 loopback range", "0.0.0.0:443", "127.23.45.67:443"},
		{"IPv6 loopback", "[::]:8443", "[::1]:8443"},
		{"IPv6 expanded aliases", "[0:0:0:0:0:0:0:0]:443", "[0:0:0:0:0:0:0:1]:443"},
	} {
		t.Run(c.name, func(t *testing.T) {
			got, err := Compile(strings.NewReader(wildcardModel(c.listener, c.backend)))
			if err == nil || len(got) != 0 {
				t.Fatalf("wildcard loopback self-route accepted: err=%v candidate bytes=%d", err, len(got))
			}
		})
	}
}

func TestRejectLaterWildcardLoopbackSelfRoute(t *testing.T) {
	first := wildcardModel("0.0.0.0:8443", "192.0.2.10:8443")
	laterServer := strings.Replace(first, `"192.0.2.10:8443"`, `"192.0.2.10:8443","127.0.0.2:8443"`, 1)
	laterPool := `{"version":1,"listener":{"address":"[::]:8443","certificate":"/missing/server.pem"},"routes":[{"host":"first.test","pool":"first","inspection":"none"},{"host":"last.test","pool":"last","inspection":"none"}],"pools":[{"name":"first","servers":["[2001:db8::10]:8443"],"tls":{"server_name":"first.test","ca_file":"/missing/first.pem"}},{"name":"last","servers":["[::1]:8443"],"tls":{"server_name":"last.test","ca_file":"/missing/last.pem"}}]}`
	for name, input := range map[string]string{"later server": laterServer, "later pool": laterPool} {
		t.Run(name, func(t *testing.T) {
			if got, err := Compile(strings.NewReader(input)); err == nil || len(got) != 0 {
				t.Fatalf("later wildcard loopback self-route accepted: err=%v candidate bytes=%d", err, len(got))
			}
		})
	}
}

func TestWildcardLoopbackSelfRouteControls(t *testing.T) {
	for _, c := range []struct{ name, listener, backend string }{
		{"IPv4 different port", "0.0.0.0:8443", "127.0.0.1:9443"},
		{"IPv6 different port", "[::]:8443", "[::1]:9443"},
		{"IPv4 remote same port", "0.0.0.0:8443", "192.0.2.10:8443"},
		{"IPv6 remote same port", "[::]:8443", "[2001:db8::10]:8443"},
		{"IPv4 listener IPv6 backend", "0.0.0.0:8443", "[::1]:8443"},
		{"IPv6 listener IPv4 backend", "[::]:8443", "127.0.0.1:8443"},
		{"concrete IPv4 different loopback", "127.0.0.1:8443", "127.0.0.2:8443"},
		{"concrete IPv6 different address", "[::1]:8443", "[2001:db8::10]:8443"},
	} {
		t.Run(c.name, func(t *testing.T) {
			input := wildcardModel(c.listener, c.backend)
			got, err := Compile(strings.NewReader(input))
			if err != nil || len(got) == 0 {
				t.Fatalf("distinct wildcard control refused: err=%v candidate bytes=%d", err, len(got))
			}
			if !strings.Contains(string(got), "bind "+c.listener+" ssl crt ") || !strings.Contains(string(got), "server s000 "+c.backend+" ssl verify required ") {
				t.Fatal("control did not preserve its listener/backend endpoints")
			}
			again, err := Compile(strings.NewReader(input))
			if err != nil || string(got) != string(again) {
				t.Fatal("wildcard control rendering is not deterministic")
			}
		})
	}
}

func TestWildcardDoesNotRelaxExistingRefusals(t *testing.T) {
	for _, c := range []struct{ name, input string }{
		{"required WAF", strings.Replace(wildcardModel("0.0.0.0:8443", "192.0.2.10:8443"), `"inspection":"none"`, `"inspection":"required"`, 1)},
		{"mapped IPv6", wildcardModel("[::]:8443", "[::ffff:127.0.0.1]:8443")},
		{"unspecified backend", wildcardModel("0.0.0.0:8443", "0.0.0.0:9443")},
	} {
		t.Run(c.name, func(t *testing.T) {
			if got, err := Compile(strings.NewReader(c.input)); err == nil || len(got) != 0 {
				t.Fatalf("existing refusal relaxed: err=%v candidate bytes=%d", err, len(got))
			}
		})
	}
}
