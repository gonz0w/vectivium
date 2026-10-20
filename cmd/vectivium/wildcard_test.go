package main

import (
	"bytes"
	"strings"
	"testing"
)

func wildcardCLIModel(listener, backend string) string {
	return strings.NewReplacer("127.0.0.1:8443", listener, "127.0.0.1:8444", backend).Replace(input)
}

func TestRejectWildcardLoopbackSelfRouteCLI(t *testing.T) {
	for _, c := range []struct{ name, listener, backend string }{
		{"IPv4 loopback", "0.0.0.0:8443", "127.0.0.1:8443"},
		{"IPv4 loopback range", "0.0.0.0:443", "127.23.45.67:443"},
		{"IPv6 loopback", "[::]:8443", "[::1]:8443"},
		{"IPv6 expanded aliases", "[0:0:0:0:0:0:0:0]:443", "[0:0:0:0:0:0:0:1]:443"},
	} {
		for _, verb := range []string{"check", "render"} {
			t.Run(c.name+"/"+verb, func(t *testing.T) {
				var out, diagnostics bytes.Buffer
				code := run([]string{verb}, strings.NewReader(wildcardCLIModel(c.listener, c.backend)), &out, &diagnostics)
				if code != 1 || out.Len() != 0 || diagnostics.Len() == 0 || diagnostics.Len() > 256 {
					t.Fatalf("%s accepted wildcard loopback self-route or emitted candidate: code=%d stdout=%d diagnostics=%d", verb, code, out.Len(), diagnostics.Len())
				}
			})
		}
	}
}

func TestRejectLaterWildcardLoopbackSelfRouteCLI(t *testing.T) {
	first := wildcardCLIModel("0.0.0.0:8443", "192.0.2.10:8443")
	later := strings.Replace(first, `"192.0.2.10:8443"`, `"192.0.2.10:8443","127.0.0.2:8443"`, 1)
	for _, verb := range []string{"check", "render"} {
		var out, diagnostics bytes.Buffer
		code := run([]string{verb}, strings.NewReader(later), &out, &diagnostics)
		if code != 1 || out.Len() != 0 || diagnostics.Len() == 0 || diagnostics.Len() > 256 {
			t.Fatalf("%s accepted later wildcard loopback self-route or emitted candidate: code=%d stdout=%d diagnostics=%d", verb, code, out.Len(), diagnostics.Len())
		}
	}
}

func TestWildcardLoopbackSelfRouteCLIControls(t *testing.T) {
	for _, c := range []struct{ name, listener, backend string }{
		{"different port", "0.0.0.0:8443", "127.0.0.1:9443"},
		{"remote same port", "0.0.0.0:8443", "192.0.2.10:8443"},
		{"IPv6 different port", "[::]:8443", "[::1]:9443"},
		{"cross family", "[::]:8443", "127.0.0.1:8443"},
	} {
		for _, verb := range []string{"check", "render"} {
			t.Run(c.name+"/"+verb, func(t *testing.T) {
				var out, diagnostics bytes.Buffer
				code := run([]string{verb}, strings.NewReader(wildcardCLIModel(c.listener, c.backend)), &out, &diagnostics)
				if code != 0 || diagnostics.Len() != 0 {
					t.Fatalf("%s refused distinct wildcard control: code=%d diagnostics=%s", verb, code, &diagnostics)
				}
				if verb == "check" {
					if out.String() != "model valid; native validation pending\n" {
						t.Fatal("check control emitted an unexpected result")
					}
				} else if !strings.Contains(out.String(), "bind "+c.listener+" ssl crt ") || !strings.Contains(out.String(), "server s000 "+c.backend+" ssl verify required ") {
					t.Fatal("render control did not preserve its endpoints")
				}
			})
		}
	}
}
