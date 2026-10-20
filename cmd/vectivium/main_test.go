package main

import (
	"bytes"
	"errors"
	"strings"
	"testing"
)

const input = `{"version":1,"listener":{"address":"127.0.0.1:8443","certificate":"/missing/server.pem"},"routes":[{"host":"proxy.test","pool":"origin","inspection":"none"}],"pools":[{"name":"origin","servers":["127.0.0.1:8444"],"tls":{"server_name":"origin.test","ca_file":"/missing/ca.pem"}}]}`

func TestCLI(t *testing.T) {
	for _, c := range []struct {
		name     string
		args     []string
		input    string
		code     int
		contains string
	}{
		{"check", []string{"check"}, input, 0, "native validation pending"},
		{"render", []string{"render"}, input, 0, "frontend public"},
		{"invalid check", []string{"check"}, `{}`, 1, ""},
		{"invalid render", []string{"render"}, input + `{}`, 1, ""},
		{"apply unsupported", []string{"apply"}, input, 2, ""},
		{"flags unsupported", []string{"render", "--raw"}, input, 2, ""},
		{"missing verb", nil, input, 2, ""},
	} {
		t.Run(c.name, func(t *testing.T) {
			var out, errOut bytes.Buffer
			code := run(c.args, strings.NewReader(c.input), &out, &errOut)
			if code != c.code {
				t.Fatalf("exit %d want %d, stderr=%s", code, c.code, &errOut)
			}
			if c.code != 0 && out.Len() != 0 {
				t.Fatal("failed command emitted candidate")
			}
			if c.code == 0 && !strings.Contains(out.String(), c.contains) {
				t.Fatalf("missing output %s", c.contains)
			}
		})
	}
}

type brokenWriter struct{}

func (brokenWriter) Write([]byte) (int, error) { return 0, errors.New("synthetic write failure") }
func TestOutputFailure(t *testing.T) {
	var diagnostics bytes.Buffer
	if code := run([]string{"render"}, strings.NewReader(input), brokenWriter{}, &diagnostics); code != 1 || !strings.Contains(diagnostics.String(), "output failed") {
		t.Fatal("output error reported success")
	}
}

func TestRejectDirectSelfRouteCLI(t *testing.T) {
	for _, verb := range []string{"check", "render"} {
		var out, diagnostics bytes.Buffer
		self := strings.Replace(input, "127.0.0.1:8444", "127.0.0.1:8443", 1)
		if code := run([]string{verb}, strings.NewReader(self), &out, &diagnostics); code != 1 || out.Len() != 0 || diagnostics.Len() == 0 || diagnostics.Len() > 256 {
			t.Fatalf("%s accepted direct self-route or emitted candidate: stdout=%d diagnostics=%d", verb, out.Len(), diagnostics.Len())
		}
	}
}
