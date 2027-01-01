//go:build vectivium_standalone_source

package standalone

import (
	"context"
	"crypto/x509"
	"strings"
	"testing"
	"time"
)

type acmeMemory struct {
	calls        []string
	fail         string
	cancel       context.CancelFunc
	quarantined  bool
	cleanRefusal bool
}

func (m *acmeMemory) hit(name string) error {
	m.calls = append(m.calls, name)
	if m.cancel != nil && name == m.fail {
		m.cancel()
	}
	if name == m.fail {
		return ErrUnavailable
	}
	return nil
}
func (m *acmeMemory) claimACME(p *certificatePolicy, model []byte) (*acmeFiles, error) {
	if e := m.hit("durable-claim"); e != nil {
		return nil, e
	}
	return p.acmeConfiguration(model, 1)
}
func (m *acmeMemory) runACME(context.Context, *acmeFiles) error {
	if m.cleanRefusal {
		m.calls = append(m.calls, "actual-producer-terminal")
		return errACMERefused
	}
	return m.hit("actual-producer-terminal")
}
func (m *acmeMemory) readACME(*acmeFiles) ([]byte, error) {
	if e := m.hit("read-material"); e != nil {
		return nil, e
	}
	return []byte("inert intercepted producer bytes; not a credential"), nil
}
func (m *acmeMemory) finishACME(*acmeFiles, []byte) error { return m.hit("persist-observation") }
func (m *acmeMemory) refuseACME(*acmeFiles) error         { return m.hit("persist-refusal") }
func (m *acmeMemory) quarantine()                         { m.quarantined = true; m.calls = append(m.calls, "quarantine") }

func TestACMEProducerClaimPrecedesToolsAndAllFailurePathsRetainUncertainty(t *testing.T) {
	p, e := parseCertificatePolicy(policyJSON(t, "acme-http-01", "https://ca.example.test/directory"), []string{"app.example.test"})
	if e != nil {
		t.Fatal(e)
	}
	for _, fail := range []string{"", "durable-claim", "actual-producer-terminal", "read-material", "persist-observation"} {
		m := &acmeMemory{fail: fail}
		public, e := produceACME(context.Background(), m, p, []byte(modelInput))
		if (e == nil) != (fail == "") || m.quarantined != (fail != "" && fail != "durable-claim") {
			t.Fatal(fail, e, m.calls)
		}
		want := []string{"durable-claim", "actual-producer-terminal", "read-material", "persist-observation"}
		if fail != "" {
			for i, n := range want {
				if n == fail {
					want = want[:i+1]
					break
				}
			}
			if fail != "durable-claim" {
				want = append(want, "quarantine")
			}
		}
		if strings.Join(m.calls, ",") != strings.Join(want, ",") {
			t.Fatal(fail, m.calls)
		}
		if e == nil {
			// Intercepted acquisition never becomes positive crypto evidence.
			if _, e = certificateReplacement(example(t, "app.example.test"), p, public, []byte("inert root"), time.Now()); e == nil {
				t.Fatal("inert producer became credential proof")
			}
		}
	}
	ctx, cancel := context.WithCancel(context.Background())
	cancel()
	m := &acmeMemory{}
	if _, e := produceACME(ctx, m, p, []byte(modelInput)); e == nil || len(m.calls) != 0 {
		t.Fatal("canceled producer acted")
	}
}

func TestCleanACMERefusalRetainsCurrentGenerationWithoutCredentialRead(t *testing.T) {
	p, e := parseCertificatePolicy(policyJSON(t, "acme-http-01", "https://ca.example.test/directory"), []string{"app.example.test"})
	if e != nil {
		t.Fatal(e)
	}
	for _, fail := range []string{"", "persist-refusal"} {
		m := &acmeMemory{cleanRefusal: true, fail: fail}
		public, e := produceACME(context.Background(), m, p, []byte(modelInput))
		if public != nil || e == nil || m.quarantined != (fail != "") {
			t.Fatal(fail, e, m.calls)
		}
		if fail == "" && e != errACMERefused {
			t.Fatal("lost known refusal", e)
		}
		joined := strings.Join(m.calls, ",")
		if strings.Contains(joined, "read-material") || strings.Contains(joined, "persist-observation") {
			t.Fatal("negative acquisition became credential admission", m.calls)
		}
	}
}

func TestHTTP01UsesActualFrontendAddressAndOnlyRetainedPrivateOutput(t *testing.T) {
	p, e := parseCertificatePolicy(policyJSON(t, "acme-http-01", "https://ca.example.test/directory"), []string{"app.example.test"})
	if e != nil {
		t.Fatal(e)
	}
	f, e := p.acmeConfiguration([]byte(modelInput), 16)
	if e != nil || !strings.Contains(string(f.server), `listen on "192.0.2.10" port 80`) || !strings.Contains(string(f.server), `location "*" { block return 404 }`) || !strings.Contains(string(f.server), "no log\n no syslog") || !strings.Contains(string(f.client), "/16/chain.pem") {
		t.Fatal("not fixed challenge configuration", e)
	}
	for _, slot := range []int{0, 17, -1} {
		if _, e := p.acmeConfiguration([]byte(modelInput), slot); e == nil {
			t.Fatal("unbounded slot", slot)
		}
	}
	conflict := strings.Replace(modelInput, "192.0.2.10:443", "192.0.2.10:80", 1)
	if _, e := p.acmeConfiguration([]byte(conflict), 1); e == nil {
		t.Fatal("HTTP-01 overlapped public TLS")
	}
}

func TestRenewalScheduleUsesActualLifetimeAndStopsAtExpiry(t *testing.T) {
	start := time.Unix(1700000000, 0)
	for _, lifetime := range []time.Duration{90 * 24 * time.Hour, 9 * 24 * time.Hour} {
		leaf := &x509.Certificate{NotBefore: start, NotAfter: start.Add(lifetime)}
		remaining := lifetime / 3
		if lifetime <= 10*24*time.Hour {
			remaining = lifetime / 2
		}
		threshold := leaf.NotAfter.Add(-remaining)
		var w materialWindow
		if !w.include(leaf, start) {
			t.Fatal("leaf lifetime refused")
		}
		due, e := w.renew(threshold.Add(-time.Minute), true)
		next := w.nextCheck
		if e != nil || due || !next.Equal(threshold) {
			t.Fatal("lost threshold", e, next)
		}
		due, e = w.renew(threshold, true)
		next = w.nextCheck
		if e != nil || !due || next.After(threshold.Add(time.Hour)) {
			t.Fatal("busy retry or missed due", e)
		}
		if _, e := w.renew(leaf.NotAfter, true); e == nil {
			t.Fatal("expired lifetime admitted")
		}
	}
	ctx, cancel := context.WithCancel(context.Background())
	defer cancel()
	c := &controlState{phase: "owned-running", cancel: cancel}
	for i := 0; i < maxGenerations; i++ {
		if !c.scheduledRenewal(start) {
			t.Fatal("terminal refusal prevented later attempt", i)
		}
		end, ok := c.takeRenewal()
		if !ok || !end.Equal(start.Add(120*time.Second)) || c.scheduledRenewal(start.Add(time.Second)) {
			t.Fatal("renewed active deadline")
		}
		c.renewalResult("refused")
	}
	if c.scheduledRenewal(start) {
		t.Fatal("unbounded requests")
	}
	_, _ = c.reply("VWCTL1 STOP\n", 0, 0)
	if c.scheduledRenewal(start) || ctx.Err() == nil {
		t.Fatal("STOP reset by scheduler")
	}
}

func TestInitialAcquisitionCannotRenewItsAdmissionOrigin(t *testing.T) {
	origin := time.Unix(1700000000, 0)
	for _, now := range []time.Time{origin, origin.Add(3 * time.Second)} {
		end, e := initialAcquisitionEnd(origin, now)
		if e != nil || !end.Equal(origin.Add(120*time.Second)) {
			t.Fatal("renewed acquisition origin", end, e)
		}
	}
	for _, now := range []time.Time{origin.Add(-time.Second), origin.Add(4 * time.Second), origin.Add(time.Hour)} {
		if _, e := initialAcquisitionEnd(origin, now); e == nil {
			t.Fatal("late admission extended startup")
		}
	}
}
