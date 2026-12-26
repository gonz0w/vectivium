//go:build vectivium_standalone_source

package standalone

import (
	"bytes"
	"context"
	"encoding/pem"
	"fmt"
	"io"
	"strings"
	"testing"
	"time"
)

const modelInput = `{"version":1,"listener":{"address":"192.0.2.10:443","certificate":"/etc/vectivium/standalone/input/public.pem"},"routes":[{"host":"app.example.test","pool":"origin","inspection":"none"}],"pools":[{"name":"origin","servers":["192.0.2.20:8443"],"tls":{"server_name":"origin.example.test","ca_file":"/etc/vectivium/standalone/input/root_origin.pem"}}]}`

// One-byte public envelopes are deliberately NOT real certificates/keys.
// No tests call native crypto/file/root/process/listener constructors.
func materials() map[string][]byte {
	cert := pem.EncodeToMemory(&pem.Block{Type: "CERTIFICATE", Bytes: []byte{1}})
	key := pem.EncodeToMemory(&pem.Block{Type: "PRIVATE KEY", Bytes: []byte{2}})
	return map[string][]byte{"public.pem": append(bytes.Clone(cert), key...), "root_origin.pem": cert}
}
func example(t *testing.T, host string) *candidate {
	t.Helper()
	raw := strings.ReplaceAll(modelInput, "app.example.test", host)
	c, e := prepare([]byte(raw), materials())
	if e != nil {
		t.Fatal(e)
	}
	return c
}

type memoryBackend struct {
	r                             record
	rows                          []record
	items                         map[string]*candidate
	next                          *candidate
	calls                         []string
	fail                          string
	validationKnown, servingKnown bool
	quarantined                   bool
	serveAction                   func(context.Context)
	validateAction                func(context.Context)
}

func memory(t *testing.T) *memoryBackend {
	return &memoryBackend{r: record{seq: 1, phase: idle}, items: map[string]*candidate{}, next: example(t, "app.example.test"), validationKnown: true, servingKnown: true}
}
func (m *memoryBackend) hit(s string) error {
	m.calls = append(m.calls, s)
	if m.fail == s {
		return ErrUnavailable
	}
	return nil
}
func (m *memoryBackend) load() (record, error)      { return m.r, m.hit("load") }
func (m *memoryBackend) input() (*candidate, error) { return m.next, m.hit("input") }
func (m *memoryBackend) save(c *candidate) error {
	if e := m.hit("save"); e != nil {
		return e
	}
	if prior := m.items[c.id]; prior != nil {
		if m.hit("reuse:"+c.id) != nil || !sameCandidate(prior, c) {
			return ErrUnavailable
		}
		return nil
	}
	if len(m.items) >= maxGenerations {
		return ErrUnavailable
	}
	if e := m.hit("create:" + c.id); e != nil {
		return e
	}
	m.items[c.id] = c
	return nil
}
func (m *memoryBackend) read(id string) (*candidate, error) {
	e := m.hit("read:" + id)
	if m.items[id] == nil {
		return nil, ErrUnavailable
	}
	return m.items[id], e
}
func (m *memoryBackend) append(r record) error {
	if e := m.hit(fmt.Sprintf("append:%d", r.phase)); e != nil {
		return e
	}
	if m.quarantined || !transition(m.r, r) {
		return ErrUnavailable
	}
	m.r = r
	m.rows = append(m.rows, r)
	return nil
}
func (m *memoryBackend) validate(ctx context.Context, c *candidate) (bool, error) {
	if ctx == nil {
		panic("lost context")
	}
	e := m.hit("validate:" + c.id)
	if m.validateAction != nil {
		m.validateAction(ctx)
	}
	return m.validationKnown, e
}
func (m *memoryBackend) serve(ctx context.Context, c *candidate) (bool, error) {
	e := m.hit("serve:" + c.id)
	if m.serveAction != nil {
		m.serveAction(ctx)
	}
	return m.servingKnown, e
}
func (m *memoryBackend) quarantine() { m.quarantined = true; m.calls = append(m.calls, "quarantine") }

func TestIndependentCandidateClosure(t *testing.T) {
	raw := []byte(modelInput)
	material := materials()
	c, e := prepare(raw, material)
	if e != nil {
		t.Fatal(e)
	}
	want := bytes.Clone(c.files["public.pem"])
	raw[0] = '!'
	material["public.pem"][0] = '!'
	if !bytes.Equal(c.files["public.pem"], want) {
		t.Fatal("aliased imported snapshot")
	}
	config := string(c.files["frontend.cfg"])
	for _, s := range []string{"alpn h2,http/1.1", "backend pool_origin", "192.0.2.20:8443 ssl verify required", "generations/" + c.id + "/public.pem", "ssl-load-extra-files none"} {
		if !strings.Contains(config, s) {
			t.Fatal("missing standalone binding", s)
		}
	}
	for _, s := range []string{"AGPAIR", "Aegvium-", "inspector", "/input/", "master-worker", "program ", "daemon\n"} {
		if strings.Contains(config, s) {
			t.Fatal("extra authority", s)
		}
	}
}
func TestCandidateRejectsUnsupportedPolicyAndMaterial(t *testing.T) {
	for _, raw := range []string{strings.Replace(modelInput, `"none"`, `"required"`, 1), strings.Replace(modelInput, "/etc/vectivium/standalone/input/public.pem", "/tmp/public.pem", 1), strings.Replace(modelInput, "root_origin.pem", "../root_origin.pem", 1), modelInput + "{}", strings.Repeat(" ", 65537)} {
		if _, e := prepare([]byte(raw), materials()); e == nil {
			t.Fatal("untrusted model accepted")
		}
	}
	for _, modify := range []func(map[string][]byte){func(m map[string][]byte) { delete(m, "public.pem") }, func(m map[string][]byte) { m["extra.pem"] = []byte{1} }, func(m map[string][]byte) { m["public.pem"] = bytes.Repeat([]byte{'a'}, 81921) }, func(m map[string][]byte) { m["root_origin.pem"] = []byte("junk") }, func(m map[string][]byte) { m["public.pem"] = append(m["public.pem"], m["public.pem"]...) }} {
		m := materials()
		modify(m)
		if _, e := prepare([]byte(modelInput), m); e == nil {
			t.Fatal("material mismatch accepted")
		}
	}
}
func TestJournalExactLayoutAndSequence(t *testing.T) {
	a := record{seq: 1, phase: idle}
	id := strings.Repeat("a", 64)
	b := record{seq: 2, phase: validating, staged: id}
	for _, r := range []record{a, b, {seq: 3, phase: staged, staged: id}, {seq: 4, phase: starting, current: id}, {seq: 5, phase: stopped, current: id}} {
		raw, e := encode(r)
		if e != nil || len(raw) != 209 {
			t.Fatal("layout")
		}
		got, e := decode(raw)
		if e != nil || got != r {
			t.Fatal("lost current/previous/staged")
		}
		for n := 0; n < len(raw); n++ {
			if _, e := decode(raw[:n]); e == nil {
				t.Fatal("truncated journal")
			}
		}
		if _, e := decode(append(raw, 0)); e == nil {
			t.Fatal("trailing journal")
		}
	}
	if !transition(a, b) || transition(a, record{seq: 2, phase: starting, current: id}) || transition(b, record{seq: 3, phase: staged, staged: strings.Repeat("b", 64)}) {
		t.Fatal("impossible transition")
	}
}
func TestStageApplyAndExplicitPreviousRecovery(t *testing.T) {
	m := memory(t)
	ctx := context.Background()
	first := m.next
	if operate(ctx, Install, m) != nil || operate(ctx, Stage, m) != nil || m.r.current != "" || m.r.staged != first.id {
		t.Fatal("stage selected current")
	}
	if operate(ctx, Start, m) != nil || m.r.phase != stopped || m.r.current != first.id || m.r.previous != "" {
		t.Fatal("first original service")
	}
	second := example(t, "second.example.test")
	m.next = second
	if operate(ctx, Stage, m) != nil || m.r.current != first.id || m.r.staged != second.id {
		t.Fatal("stage changed old current")
	}
	if operate(ctx, Start, m) == nil {
		t.Fatal("start silently applied pending change")
	}
	if operate(ctx, Apply, m) != nil || m.r.current != second.id || m.r.previous != first.id {
		t.Fatal("stopped apply")
	}
	before := len(m.calls)
	if operate(ctx, Recover, m) != nil || m.r.current != first.id || m.r.previous != second.id {
		t.Fatal("explicit previous recovery")
	}
	if strings.Join(m.calls[before:], "|") != "load|read:"+first.id+"|append:3|validate:"+first.id+"|append:2|append:4|serve:"+first.id+"|append:5" {
		t.Fatal("recovery skipped validation or original owner", m.calls[before:])
	}
}
func TestNoAutomaticFallbackAfterKnownOrUnknownFailure(t *testing.T) {
	for _, known := range []bool{true, false} {
		m := memory(t)
		ctx := context.Background()
		if operate(ctx, Stage, m) != nil || operate(ctx, Start, m) != nil {
			t.Fatal("setup")
		}
		old := m.r.current
		m.next = example(t, "second.example.test")
		if operate(ctx, Stage, m) != nil {
			t.Fatal("stage")
		}
		m.servingKnown = known
		m.fail = "serve:" + m.next.id
		before := len(m.calls)
		if operate(ctx, Apply, m) == nil {
			t.Fatal("start failure hidden")
		}
		calls := strings.Join(m.calls[before:], "|")
		if strings.Contains(calls, "serve:"+old) {
			t.Fatal("automatic fallback")
		}
		if known {
			if m.r.phase != failed || m.r.previous != old || m.quarantined {
				t.Fatal("known failure became uncertain")
			}
		} else {
			if m.r.phase != starting || !m.quarantined {
				t.Fatal("unknown birth lost intent")
			}
			before = len(m.calls)
			if operate(ctx, Recover, m) == nil || len(m.calls) != before+1 {
				t.Fatal("uncertain intent permitted recovery")
			}
		}
	}
}

func TestRepeatedStageRevalidatesWithoutRewritingCurrentOrHistory(t *testing.T) {
	m := memory(t)
	ctx := context.Background()
	if operate(ctx, Stage, m) != nil || operate(ctx, Start, m) != nil {
		t.Fatal("first stage/start")
	}
	first := m.r.current
	m.next = example(t, "second.example.test")
	if operate(ctx, Stage, m) != nil || operate(ctx, Apply, m) != nil {
		t.Fatal("first stopped update")
	}
	current, previous := m.r.current, m.r.previous
	if previous != first {
		t.Fatal("lost previous")
	}
	// Fresh imported bytes for the same configuration, not a saved receipt.
	m.next = example(t, "second.example.test")
	before := len(m.calls)
	if operate(ctx, Stage, m) != nil || m.r.current != current || m.r.previous != previous || m.r.staged != current || len(m.items) != 2 {
		t.Fatal("repeat stage changed current/history or duplicated generation")
	}
	want := "load|input|save|reuse:" + current + "|append:3|validate:" + current + "|append:2"
	if strings.Join(m.calls[before:], "|") != want {
		t.Fatal("reuse wrote a generation or skipped fresh validation", m.calls[before:])
	}
	if operate(ctx, Apply, m) != nil || m.r.current != current || m.r.previous != previous || m.r.phase != stopped {
		t.Fatal("unchanged stopped apply changed recovery history")
	}
	if operate(ctx, Start, m) != nil || m.r.current != current || m.r.previous != previous {
		t.Fatal("explicit restart")
	}
	// A prior successful validator cannot authorize reuse after later rejection.
	m.fail = "validate:" + current
	before = len(m.calls)
	if operate(ctx, Stage, m) == nil || m.r.phase != rejected || m.r.current != current || m.r.previous != previous || m.r.staged != "" || m.quarantined {
		t.Fatal("old validation bypassed a fresh known rejection")
	}
	for _, call := range m.calls[before:] {
		if strings.HasPrefix(call, "create:") || strings.HasPrefix(call, "serve:") {
			t.Fatal("rejected retained candidate rewrote or started service", call)
		}
	}
}

func TestFullGenerationStoreCanReselectRetainedButCannotCreate(t *testing.T) {
	m := memory(t)
	ctx := context.Background()
	for i := 0; i < maxGenerations; i++ {
		m.next = example(t, fmt.Sprintf("app%d.example.test", i))
		action := Apply
		if i == 0 {
			action = Start
		}
		if operate(ctx, Stage, m) != nil || operate(ctx, action, m) != nil {
			t.Fatal("populate retained store", i)
		}
	}
	m.next = example(t, "app0.example.test")
	before := len(m.calls)
	if operate(ctx, Stage, m) != nil || len(m.items) != maxGenerations || m.quarantined {
		t.Fatal("verified retained selection should not require free capacity")
	}
	if strings.Contains(strings.Join(m.calls[before:], "|"), "create:") {
		t.Fatal("existing generation rewritten")
	}
	if operate(ctx, Apply, m) != nil || m.r.current != m.next.id {
		t.Fatal("explicit retained apply")
	}
	m.next = example(t, "new.example.test")
	before = len(m.calls)
	if operate(ctx, Stage, m) == nil || len(m.items) != maxGenerations || !m.quarantined {
		t.Fatal("full store admitted new generation")
	}
	for _, call := range m.calls[before:] {
		if strings.HasPrefix(call, "create:") || strings.HasPrefix(call, "validate:") || strings.HasPrefix(call, "serve:") {
			t.Fatal("full store attempted dependent work", call)
		}
	}
}

func TestRetainedGenerationMismatchNeverReusesOrRepairs(t *testing.T) {
	for _, corrupt := range []string{"bytes", "missing", "extra", "names", "read"} {
		t.Run(corrupt, func(t *testing.T) {
			m := memory(t)
			ctx := context.Background()
			if operate(ctx, Stage, m) != nil || operate(ctx, Start, m) != nil {
				t.Fatal("setup")
			}
			beforeRecord := m.r
			m.next = example(t, "app.example.test")
			prior := m.items[m.next.id]
			switch corrupt {
			case "bytes":
				prior.files["public.pem"][0] ^= 1
			case "missing":
				delete(prior.files, "root_origin.pem")
			case "extra":
				prior.files["extra"] = []byte("unexpected")
			case "names":
				prior.names[0] = "other.example.test"
			case "read":
				m.fail = "reuse:" + m.next.id
			}
			before := len(m.calls)
			if operate(ctx, Stage, m) == nil || m.r != beforeRecord || !m.quarantined || len(m.items) != 1 {
				t.Fatal("mismatched retained content was repaired or selected")
			}
			for _, call := range m.calls[before:] {
				if strings.HasPrefix(call, "create:") || strings.HasPrefix(call, "append:") || strings.HasPrefix(call, "validate:") || strings.HasPrefix(call, "serve:") {
					t.Fatal("uncertain retained snapshot permitted dependent work", call)
				}
			}
		})
	}
}
func TestValidationIntentSurvivesUnknownAndKnownFailure(t *testing.T) {
	for _, known := range []bool{true, false} {
		m := memory(t)
		m.validationKnown = known
		m.fail = "validate:" + m.next.id
		if operate(context.Background(), Stage, m) == nil {
			t.Fatal("invalid candidate staged")
		}
		if known {
			if m.r.phase != rejected || m.r.current != "" || m.r.staged != "" {
				t.Fatal("failed validator selected candidate")
			}
		} else if m.r.phase != validating || !m.quarantined {
			t.Fatal("unknown validator lost intent")
		}
		for _, call := range m.calls {
			if strings.HasPrefix(call, "serve:") {
				t.Fatal("validator failure launched service")
			}
		}
	}
}
func TestPublishAndJournalFailuresRetainOwnership(t *testing.T) {
	for _, point := range []string{"save", "append:3", "append:2"} {
		m := memory(t)
		m.fail = point
		if operate(context.Background(), Stage, m) == nil || !m.quarantined {
			t.Fatal("publication/journal failure not retained", point)
		}
	}
	m := memory(t)
	if operate(context.Background(), Stage, m) != nil {
		t.Fatal("setup")
	}
	m.fail = "append:5"
	if operate(context.Background(), Start, m) == nil || !m.quarantined || m.r.phase != starting {
		t.Fatal("lost terminal persistence")
	}
}
func TestCancellationAndCapacityBeforeEffects(t *testing.T) {
	for _, action := range []Action{0, 6} {
		m := memory(t)
		if RunSource(context.Background(), action) != ErrUnavailable || operate(context.Background(), action, m) == nil || len(m.calls) != 0 {
			t.Fatal("unavailable operation gained effects")
		}
	}
	ctx, cancel := context.WithCancel(context.Background())
	cancel()
	m := memory(t)
	if operate(ctx, Stage, m) == nil || len(m.calls) != 0 {
		t.Fatal("canceled call began")
	}
	m = memory(t)
	m.r = record{seq: maxJournal - 3, phase: stopped, current: m.next.id}
	if operate(context.Background(), Stage, m) == nil || len(m.calls) != 1 {
		t.Fatal("insufficient terminal journal reserve")
	}
	m = memory(t)
	if operate(context.Background(), Stage, m) != nil {
		t.Fatal("setup")
	}
	ctx, cancel = context.WithCancel(context.Background())
	m.serveAction = func(got context.Context) {
		if got != ctx {
			t.Fatal("cancellation lifetime replaced")
		}
		cancel()
	}
	if operate(ctx, Start, m) != nil || m.r.phase != stopped {
		t.Fatal("certain terminal wait not persisted after cancellation")
	}
}

func TestKnownValidatorCancellationPersistsRejectionWithoutService(t *testing.T) {
	m := memory(t)
	ctx, cancel := context.WithCancel(context.Background())
	m.validateAction = func(got context.Context) {
		if got != ctx {
			t.Fatal("validator cancellation lifetime replaced")
		}
		cancel()
	}
	if operate(ctx, Stage, m) == nil || m.r.phase != rejected || m.quarantined {
		t.Fatal("known canceled validator outcome not persisted")
	}
	for _, call := range m.calls {
		if strings.HasPrefix(call, "serve:") {
			t.Fatal("canceled validator launched service")
		}
	}
}

func TestRetirementClockNeverRenewsOrOutlivesPreparation(t *testing.T) {
	origin := time.Unix(100, 0)
	var c stopClock
	if c.live(origin) {
		t.Fatal("unstarted clock")
	}
	c.begin(origin, time.Time{})
	c.begin(origin.Add(time.Second), origin.Add(time.Hour))
	if c.origin != origin || c.killAt != origin.Add(2*time.Second) || c.end != origin.Add(4*time.Second) || !c.live(origin) || c.live(origin.Add(4*time.Second)) || c.live(origin.Add(-time.Nanosecond)) {
		t.Fatal("renewed retirement or late action")
	}
	var limited stopClock
	limited.begin(origin, origin.Add(time.Second))
	if limited.end != origin.Add(time.Second) || limited.live(origin.Add(time.Second)) {
		t.Fatal("parent limit exceeded")
	}
	var exhausted stopClock
	exhausted.begin(origin, origin)
	if exhausted.live(origin) {
		t.Fatal("exhausted validator received late signal budget")
	}
}

type fakeFile struct {
	raw    []byte
	fail   string
	calls  []string
	closed int
}

func (f *fakeFile) Write(p []byte) (int, error) {
	f.calls = append(f.calls, "write")
	f.raw = bytes.Clone(p)
	if f.fail == "write" {
		return len(p) / 2, ErrUnavailable
	}
	return len(p), nil
}
func (f *fakeFile) ReadAt(p []byte, at int64) (int, error) {
	f.calls = append(f.calls, "read")
	if f.fail == "read" {
		return 0, ErrUnavailable
	}
	if len(p) == 0 {
		return 0, nil
	}
	if at >= int64(len(f.raw)) {
		return 0, io.EOF
	}
	n := copy(p, f.raw[at:])
	if f.fail == "mismatch" && n > 0 {
		p[0] ^= 1
	}
	return n, nil
}
func (f *fakeFile) Sync() error {
	f.calls = append(f.calls, "fsync")
	if f.fail == "fsync" {
		return ErrUnavailable
	}
	return nil
}
func (f *fakeFile) Close() error {
	f.closed++
	f.calls = append(f.calls, "close")
	if f.fail == "close" {
		return ErrUnavailable
	}
	return nil
}
func TestImmutableWriteFailureOrderingAndOneClose(t *testing.T) {
	for _, failure := range []string{"", "write", "read", "mismatch", "verify", "fsync", "directory", "close"} {
		t.Run(failure, func(t *testing.T) {
			f := &fakeFile{fail: failure}
			verify := func() error {
				f.calls = append(f.calls, "verify")
				if failure == "verify" {
					return ErrUnavailable
				}
				return nil
			}
			dir := func() error {
				f.calls = append(f.calls, "directory")
				if failure == "directory" {
					return ErrUnavailable
				}
				return nil
			}
			err := writeImmutable(f, []byte("immutable synthetic"), verify, dir)
			if (err == nil) != (failure == "") || f.closed != 1 {
				t.Fatal("failure/Close uncertainty lost", failure, f.calls)
			}
			if failure == "" && strings.Join(f.calls, "|") != "write|read|read|verify|fsync|directory|close" {
				t.Fatal("durability ordering", f.calls)
			}
		})
	}
}

func TestEmptyImmutableLockHasExactEOFAndOneClose(t *testing.T) {
	f := &fakeFile{}
	if writeImmutable(f, nil, func() error { return nil }, func() error { return nil }) != nil || len(f.raw) != 0 || f.closed != 1 || strings.Join(f.calls, "|") != "write|read|read|fsync|close" {
		t.Fatal("empty lock publication", f.calls)
	}
}
