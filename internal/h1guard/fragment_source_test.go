//go:build vectivium_guard_source

package h1guard

import (
	"encoding/hex"
	"fmt"
	"os/exec"
	"strconv"
	"strings"
	"testing"
)

// The installed portable PCRE2 tool exercises the exact source expressions.
// This is not HAProxy config parsing, native action ordering or TLS evidence.
const portablePCRE = "/opt/homebrew/Cellar/pcre2/10.47_1/bin/pcre2grep"

type vector struct {
	name, wire string
	want       bool
}

func pcre(t *testing.T, pattern string, subjects []string, capture bool) map[int]string {
	t.Helper()
	args := []string{"--no-jit", "--match-limit=100000", "--depth-limit=10000"}
	if capture {
		args = append(args, "-n", "-o1")
	} else {
		args = append(args, "--line-offsets")
	}
	args = append(args, "-e", pattern)
	cmd := exec.Command(portablePCRE, args...)
	cmd.Stdin = strings.NewReader(strings.Join(subjects, "\n") + "\n")
	out, err := cmd.Output()
	if err != nil {
		e, ok := err.(*exec.ExitError)
		if !ok || e.ExitCode() != 1 { // PCRE errors are failures, never no-match.
			t.Fatalf("portable PCRE2 failed: %v, stderr=%q", err, cmdError(err))
		}
	}
	got := make(map[int]string)
	for _, line := range strings.Split(strings.TrimSuffix(string(out), "\n"), "\n") {
		if line == "" {
			continue
		}
		n, value, ok := strings.Cut(line, ":")
		i, conv := strconv.Atoi(n)
		if !ok || conv != nil || i < 1 || i > len(subjects) {
			t.Fatalf("unexpected PCRE2 output %q", line)
		}
		if _, duplicate := got[i-1]; duplicate {
			t.Fatalf("multiple matches for subject %d", i)
		}
		got[i-1] = value
	}
	return got
}

func cmdError(err error) string {
	if e, ok := err.(*exec.ExitError); ok {
		return string(e.Stderr)
	}
	return ""
}

func check(t *testing.T, pattern string, cases []vector) {
	t.Helper()
	subjects := make([]string, len(cases))
	for i, v := range cases {
		subjects[i] = hex.EncodeToString([]byte(v.wire))
	}
	got := pcre(t, pattern, subjects, false)
	for i, v := range cases {
		_, match := got[i]
		if match != v.want {
			t.Errorf("%s: match=%v, want=%v", v.name, match, v.want)
		}
	}
}

func TestPortablePCREHeaderPolicy(t *testing.T) {
	_, _, allowed := patterns()
	get := "GET / HTTP/1.1\r\nHost: example.test\r\n"
	post := "POST / HTTP/1.1\r\nHost: example.test\r\n"
	cases := []vector{
		{"get", get + "\r\n", true},
		{"single-cl", post + "Content-Length: 7\r\n\r\n", true},
		{"cl-in-middle", post + "Content-Length: 7\r\nX: y\r\n\r\n", true},
		{"equal-duplicate", post + "Content-Length: 7\r\nContent-Length: 7\r\n\r\n", false},
		{"conflicting-duplicate", post + "Content-Length: 7\r\nContent-Length: 8\r\n\r\n", false},
		{"nonadjacent-duplicate", post + "content-length: 7\r\nX: y\r\nCONTENT-LENGTH: 7\r\n\r\n", false},
		{"comma-equal", post + "Content-Length: 7,7\r\n\r\n", false},
		{"comma-conflict", post + "Content-Length: 7, 8\r\n\r\n", false},
		{"lookalike-field", get + "X-Content-Length: 7,8\r\n\r\n", true},
		{"lookalike-value", get + "X: Content-Length: 7,8\r\n\r\n", true},
		{"fold", get + "X: y\r\n continuation\r\n\r\n", false},
		{"bare-lf", "GET / HTTP/1.1\nHost: example.test\n\n", false},
		{"nul", get + "X: a\x00b\r\n\r\n", false},
		{"space-before-colon", get + "Content-Length : 7\r\n\r\n", false},
		{"second-header-block", get + "\r\nGET / HTTP/1.1\r\n\r\n", false},
		// Numeric/serialization validation is deliberately an enclosing policy.
		{"empty-cl-framing-only", post + "Content-Length:\r\n\r\n", true},
		{"leading-zero-framing-only", post + "Content-Length: 007\r\n\r\n", true},
	}
	for _, name := range []string{"Transfer-Encoding", "Content-Encoding", "Trailer", "Expect", "Upgrade"} {
		for _, form := range []string{name, strings.ToLower(name), strings.ToUpper(name)} {
			cases = append(cases, vector{form, get + form + ": x\r\n\r\n", false})
		}
	}
	for i := range "content-length" {
		name := []byte("content-length")
		if name[i] >= 'a' && name[i] <= 'z' {
			name[i] -= 'a' - 'A'
		}
		cases = append(cases, vector{fmt.Sprintf("duplicate-case-%d", i), post + "content-length: 7\r\n" + string(name) + ": 7\r\n\r\n", false})
	}
	check(t, allowed, cases)
}

func TestPortablePCREByteGrammar(t *testing.T) {
	_, _, allowed := patterns()
	cases := make([]vector, 0, 512)
	for b := 0; b < 256; b++ {
		token := b >= '0' && b <= '9' || b >= 'A' && b <= 'Z' || b >= 'a' && b <= 'z' || strings.ContainsRune("!#$%&'*+-.^_`|~", rune(b))
		value := b == '\t' || b >= 32 && b != 127
		cases = append(cases,
			vector{fmt.Sprintf("name-%02x", b), "GET / HTTP/1.1\r\n" + string([]byte{byte(b)}) + ": x\r\n\r\n", token},
			vector{fmt.Sprintf("value-%02x", b), "GET / HTTP/1.1\r\nX: " + string([]byte{byte(b)}) + "\r\n\r\n", value})
	}
	check(t, allowed, cases)
}

func TestPortablePCREFragmentAndHeaderCapture(t *testing.T) {
	complete, capture, allowed := patterns()
	header := "POST / HTTP/1.1\r\nHost: example.test\r\nContent-Length: 42\r\n\r\n"
	cases := make([]vector, 0, len(header)+4)
	for i := 0; i <= len(header); i++ {
		cases = append(cases, vector{fmt.Sprintf("prefix-%d", i), header[:i], i == len(header)})
	}
	// The cap applies to the captured first header, not body/coalesced traffic.
	exact := "GET / HTTP/1.1\r\nX: " + strings.Repeat("a", 4096-len("GET / HTTP/1.1\r\nX: \r\n\r\n")) + "\r\n\r\n"
	tooLong := strings.Replace(exact, "X: ", "X: a", 1)
	if len(exact) != 4096 || len(tooLong) != 4097 {
		t.Fatal("bad independent boundary vectors")
	}
	cases = append(cases, vector{"exact-4096", exact, true}, vector{"over-cap-clipped", tooLong[:4096], false})
	check(t, complete, cases)
	check(t, allowed, []vector{{"exact-4096", exact, true}})
	trailers := []string{"body\x00\r\nTransfer-Encoding: chunked\r\n", "GET /next HTTP/1.1\r\nContent-Length: 1\r\nContent-Length: 1\r\n\r\n"}
	subjects := []string{}
	for _, trailing := range trailers {
		subjects = append(subjects, hex.EncodeToString([]byte(header+trailing)))
	}
	got := pcre(t, capture, subjects, true)
	for i := range subjects {
		if got[i] != hex.EncodeToString([]byte(header)) {
			t.Errorf("capture %d includes non-header or loses bytes", i)
		}
	}
}

func TestSourceFragmentBoundaryObligations(t *testing.T) {
	source := SourceFragment()
	// These are source-layout obligations only, not a HAProxy action simulator.
	ordered := []string{
		"reject if { var(sess.vw_h1_seen) -m found }",
		"unset-var(sess.vw_h1_raw)",
		"req.payload(0,0),bytes(0,4096),hex,lower",
		"reject unless vw_h1_hex_ok",
		"reject if !vw_h1_complete WAIT_END",
		"tcp-request content set-var(sess.vw_h1_head)",
		"reject unless vw_h1_allowed",
		"set-var(sess.vw_h1_seen) int(1)",
		"switch-mode http proto h1",
		"http-request deny unless { http_first_req }",
	}
	last := -1
	for _, text := range ordered {
		i := strings.Index(source, text)
		if i <= last {
			t.Fatalf("missing/out-of-order source obligation %q", text)
		}
		last = i
	}
	if strings.Contains(source, "proto none") || strings.Contains(source, "req.proto_http") {
		t.Fatal("source disables upgrade or invokes an earlier HTTP parser")
	}
}
