package oracles

import (
	"fmt"
	"os"
	"os/exec"
	"path/filepath"
	"strings"
	"testing"
)

const fakeCurl = `#!/bin/sh
headers= body=
while test "$#" -gt 0; do
 case "$1" in -D) headers=$2; shift 2;; -o) body=$2; shift 2;; -w) shift 2;; *) shift;; esac
done
test -n "$headers" && test -n "$body" || exit 99
printf '%s' "$FAKE_HEADERS" > "$headers"
printf '%s' "$FAKE_BODY" > "$body"
printf '%s' "$FAKE_METRICS"
printf '%s' "$FAKE_STDERR" >&2
case ${FAKE_REMOVE-} in body) rm -f "$body";; headers) rm -f "$headers";; metrics) rm -f "$VX_EVIDENCE/negative/metrics";; esac
exit "$FAKE_RC"
`

type response struct {
	rc                             int
	metrics, headers, body, stderr string
}

var good = response{0, "2 200\n", "HTTP/2 200\r\nx-vectivium-alpn: h2\r\n\r\n", "VECTIVIUM_ORIGIN_OK\n", ""}

func fixture(t *testing.T) (string, string, string) {
	t.Helper()
	dir := t.TempDir()
	bin := filepath.Join(dir, "bin")
	evidence := filepath.Join(dir, "evidence")
	for _, p := range []string{bin, evidence} {
		if err := os.Mkdir(p, 0700); err != nil {
			t.Fatal(err)
		}
	}
	if err := os.WriteFile(filepath.Join(bin, "curl"), []byte(fakeCurl), 0700); err != nil {
		t.Fatal(err)
	}
	lib, err := filepath.Abs("../native/probe_oracles.sh")
	if err != nil {
		t.Fatal(err)
	}
	return bin, evidence, lib
}

func invoke(t *testing.T, bin, evidence, lib, command string, r response) (string, bool) {
	return invokeWithRemoval(t, bin, evidence, lib, command, r, "")
}

func invokeWithRemoval(t *testing.T, bin, evidence, lib, command string, r response, remove string) (string, bool) {
	t.Helper()
	c := exec.Command("/bin/sh", "-c", `. "$1"; if `+command+`; then exit 0; else exit 1; fi`, "oracle", lib)
	c.Env = []string{"PATH=" + bin + ":/usr/bin:/bin", "HOME=" + evidence, "LC_ALL=C", "VX_EVIDENCE=" + evidence, "VX_CONTEXT=fixture1_config1", "VX_TARGET=127.0.0.1:8443",
		"FAKE_RC=" + fmt.Sprint(r.rc), "FAKE_METRICS=" + r.metrics, "FAKE_HEADERS=" + r.headers, "FAKE_BODY=" + r.body, "FAKE_STDERR=" + r.stderr, "FAKE_REMOVE=" + remove}
	out, err := c.CombinedOutput()
	return string(out), err == nil
}

func TestMissingNegativeArtifactsCannotPass(t *testing.T) {
	for _, file := range []string{"body", "headers", "metrics"} {
		t.Run(file, func(t *testing.T) {
			bin, e, lib := fixture(t)
			if out, ok := invoke(t, bin, e, lib, "vx_positive control 2 https://proxy.test", good); !ok {
				t.Fatal(out)
			}
			r := response{60, "0 000\n", "", "", "curl: (60) SSL certificate problem: self-signed certificate\n"}
			out, ok := invokeWithRemoval(t, bin, e, lib, "vx_negative negative peer-trust control https://proxy.test", r, file)
			if ok || strings.Contains(out, "PROBE_PASS") {
				t.Fatalf("missing negative %s accepted: %s", file, out)
			}
			if got, err := os.ReadFile(filepath.Join(e, "negative", "stderr")); err != nil || string(got) != r.stderr {
				t.Fatal("remaining diagnostics lost")
			}
		})
	}
}

func TestNegativeControlBinding(t *testing.T) {
	for _, corruption := range []string{"target", "context", "class", "body", "metrics", "headers", "stderr", "exit.code"} {
		t.Run(corruption, func(t *testing.T) {
			bin, e, lib := fixture(t)
			if out, ok := invoke(t, bin, e, lib, "vx_positive control 2 https://proxy.test", good); !ok {
				t.Fatal(out)
			}
			if err := os.WriteFile(filepath.Join(e, "control", corruption), []byte("stale-or-wrong\n"), 0600); err != nil {
				t.Fatal(err)
			}
			r := response{60, "0 000\n", "", "", "curl: (60) SSL certificate problem: self-signed certificate\n"}
			out, ok := invoke(t, bin, e, lib, "vx_negative negative peer-trust control https://proxy.test", r)
			if ok || strings.Contains(out, "PROBE_PASS") {
				t.Fatalf("corrupt %s control accepted: %s", corruption, out)
			}
			if got, err := os.ReadFile(filepath.Join(e, "negative", "stderr")); err != nil || string(got) != r.stderr {
				t.Fatal("failed classification lost evidence")
			}
		})
	}
}

func TestPositiveOracleDoesNotDependOnErrexit(t *testing.T) {
	cases := map[string]response{"valid": good,
		"fallback":        {0, "1.1 200\n", good.headers, good.body, ""},
		"status":          {0, "2 503\n", good.headers, good.body, ""},
		"body":            {0, good.metrics, good.headers, "wrong\n", ""},
		"extra body":      {0, good.metrics, good.headers, good.body + "\n", ""},
		"ALPN":            {0, good.metrics, "HTTP/2 200\r\nx-vectivium-alpn: http/1.1\r\n", good.body, ""},
		"duplicate ALPN":  {0, good.metrics, good.headers + "x-vectivium-alpn: h2\r\n", good.body, ""},
		"ALPN suffix":     {0, good.metrics, "x-vectivium-alpn: h2evil\r\n", good.body, ""},
		"metrics missing": {0, "", good.headers, good.body, ""},
		"metrics extra":   {0, good.metrics + "extra\n", good.headers, good.body, ""},
		"curl failure":    {28, good.metrics, good.headers, good.body, "curl: (28) timeout\n"},
	}
	for name, r := range cases {
		t.Run(name, func(t *testing.T) {
			bin, e, lib := fixture(t)
			out, ok := invoke(t, bin, e, lib, "vx_positive positive 2 https://proxy.test", r)
			want := name == "valid"
			if ok != want || strings.Contains(out, "PROBE_PASS") != want {
				t.Fatalf("ok=%v output=%s", ok, out)
			}
		})
	}
	bin, e, lib := fixture(t)
	h1 := response{0, "1.1 200\n", "HTTP/1.1 200 OK\r\nx-vectivium-alpn: http/1.1\r\n", good.body, ""}
	if out, ok := invoke(t, bin, e, lib, "vx_positive h1 1.1 https://proxy.test", h1); !ok {
		t.Fatalf("h1 failed: %s", out)
	}
	if out, ok := invoke(t, bin, e, lib, "vx_positive h1 1.1 https://proxy.test", h1); ok || strings.Contains(out, "PASS") {
		t.Fatal("duplicate case overwrote evidence")
	}
}

func TestExactNegativeClassificationAndEvidence(t *testing.T) {
	trust := response{60, "0 000\n", "", "", "curl: (60) SSL certificate problem: unable to get local issuer certificate\n"}
	name := response{60, "0 000\n", "", "", "curl: (60) SSL: no alternative certificate subject name matches target hostname 'wrong.test'\n"}
	cases := []struct {
		name, class string
		r           response
		pass        bool
	}{
		{"trust", "peer-trust", trust, true}, {"name", "peer-name", name, true},
		{"wrong class", "peer-name", trust, false}, {"success", "peer-trust", good, false},
		{"connect", "peer-trust", response{7, "0 000\n", "", "", "curl: (7) connect failed\n"}, false},
		{"timeout", "peer-trust", response{28, "0 000\n", "", "", trust.stderr}, false},
		{"generic handshake", "peer-trust", response{35, "0 000\n", "", "", "curl: (35) TLS connect error\n"}, false},
		{"generic receive", "client-required", response{56, "0 000\n", "", "", "curl: (56) reset\n"}, false},
		{"missing client", "client-required", response{56, "0 000\n", "", "", "curl: (56) TLS read: tlsv13 alert certificate required\n"}, true},
		{"bad client", "client-untrusted", response{35, "0 000\n", "", "", "curl: (35) TLS connect error: tlsv1 alert unknown ca\n"}, true},
		{"body despite error", "peer-trust", response{60, "0 000\n", "", good.body, trust.stderr}, false},
		{"malformed metrics", "peer-trust", response{60, "", "", "", trust.stderr}, false},
		{"empty stderr", "peer-trust", response{60, "0 000\n", "", "", ""}, false},
		{"expired is not wrong CA", "peer-trust", response{60, "0 000\n", "", "", "curl: (60) SSL certificate problem: certificate has expired\n"}, false},
		{"spoofed alert prefix", "client-required", response{56, "0 000\n", "", "", "garbage alert certificate required\n"}, false},
	}
	for _, c := range cases {
		t.Run(c.name, func(t *testing.T) {
			bin, e, lib := fixture(t)
			if out, ok := invoke(t, bin, e, lib, "vx_positive control 2 https://proxy.test", good); !ok {
				t.Fatal(out)
			}
			out, ok := invoke(t, bin, e, lib, "vx_negative negative "+c.class+" control https://proxy.test", c.r)
			if ok != c.pass || strings.Contains(out, "PROBE_PASS") != c.pass {
				t.Fatalf("ok=%v want=%v output=%s", ok, c.pass, out)
			}
			for file, want := range map[string]string{"exit.code": fmt.Sprint(c.r.rc) + "\n", "stderr": c.r.stderr, "metrics": c.r.metrics, "body": c.r.body} {
				got, err := os.ReadFile(filepath.Join(e, "negative", file))
				if err != nil || string(got) != want {
					t.Fatalf("lost %s: %q %v", file, got, err)
				}
			}
		})
	}
	bin, e, lib := fixture(t)
	if out, ok := invoke(t, bin, e, lib, "vx_negative n peer-trust missing https://proxy.test", trust); ok || strings.Contains(out, "PROBE_PASS") {
		t.Fatal("negative passed without positive control")
	}
}

func TestMissingPositiveArtifactsCannotPass(t *testing.T) {
	for _, file := range []string{"stderr", "body", "headers", "exit.code", "metrics", "context", "target", "class", "arguments"} {
		t.Run(file, func(t *testing.T) {
			bin, e, lib := fixture(t)
			if out, ok := invoke(t, bin, e, lib, "vx_positive control 2 https://proxy.test", good); !ok {
				t.Fatal(out)
			}
			if err := os.Remove(filepath.Join(e, "control", file)); err != nil {
				t.Fatal(err)
			}
			r := response{60, "0 000\n", "", "", "curl: (60) SSL certificate problem: self-signed certificate\n"}
			if out, ok := invoke(t, bin, e, lib, "vx_negative negative peer-trust control https://proxy.test", r); ok || strings.Contains(out, "PROBE_PASS") {
				t.Fatalf("missing %s accepted", file)
			}
		})
	}
}
