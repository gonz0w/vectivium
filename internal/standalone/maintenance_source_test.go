//go:build vectivium_standalone_source

package standalone

import (
	"context"
	"encoding/json"
	"strings"
	"testing"
	"time"
)

func policyJSON(t *testing.T, mode, issuer string) []byte {
	t.Helper()
	raw, e := json.Marshal(certificatePolicy{Version: 1, Mode: mode, Domains: []string{"app.example.test"}, RootsSHA256: digest([]byte("inert root")), IssuerDirectory: issuer})
	if e != nil {
		t.Fatal(e)
	}
	return raw
}
func TestCertificatePolicyExplicitIssuerAndFixedClientConfiguration(t *testing.T) {
	names := []string{"app.example.test"}
	external, e := parseCertificatePolicy(policyJSON(t, "external", ""), names)
	if e != nil {
		t.Fatal(e)
	}
	if _, e = external.acmeConfiguration([]byte(modelInput), 1); e == nil {
		t.Fatal("external enrolled")
	}
	p, e := parseCertificatePolicy(policyJSON(t, "acme-http-01", "https://ca.example.test/directory"), names)
	if e != nil {
		t.Fatal(e)
	}
	files, e := p.acmeConfiguration([]byte(modelInput), 1)
	if e != nil {
		t.Fatal(e)
	}
	raw := files.client
	if !strings.Contains(string(raw), `api url "https://ca.example.test/directory"`) || !strings.Contains(string(raw), `account key "/etc/vectivium/standalone/maintenance/account.pem"`) || strings.Contains(string(raw), "lets") {
		t.Fatal("implicit issuer or path")
	}
	if !strings.Contains(string(raw), `challengedir "/var/db/vectivium/maintenance/certificate-attempts/01/public/challenges"`) || strings.Contains(string(raw), `challengedir "/var/www/acme"`) {
		t.Fatal("shared implicit challenge directory")
	}
	for _, issuer := range []string{"", "http://ca.example.test/", "https://user@ca.example.test/", "https://ca.example.test/?alternate=yes", "https://ca.example.test/\n}\ninclude \"x\""} {
		if _, e := parseCertificatePolicy(policyJSON(t, "acme-http-01", issuer), names); e == nil {
			t.Fatal("issuer injection")
		}
	}
	if _, e := parseCertificatePolicy(policyJSON(t, "external", "https://ca.example.test/"), names); e == nil {
		t.Fatal("external issuer")
	}
	if _, e := parseCertificatePolicy(policyJSON(t, "external", ""), []string{"other.example.test"}); e == nil {
		t.Fatal("wrong certificate scope")
	}
	if _, e := certificateReplacement(example(t, "app.example.test"), external, materials()["public.pem"], []byte("inert root"), time.Unix(1700000000, 0)); e == nil {
		t.Fatal("inert envelopes became credential proof")
	}
}
func releaseInputs(t *testing.T) ([]byte, []byte, []byte) {
	t.Helper()
	r := releaseManifest{Version: 1, Sequence: 2, Expires: 1800000000, Architecture: "amd64", StateSchema: 1, Packages: []releasePackage{{Name: "vectivium-1.0.tgz", SHA256: strings.Repeat("a", 64)}}}
	for name := range installedAssets {
		r.Files = append(r.Files, releaseInstalled{Name: name, SHA256: strings.Repeat("b", 64)})
	}
	raw, e := json.Marshal(r)
	if e != nil {
		t.Fatal(e)
	}
	key := []byte("inert explicit public-key bytes, not an authentication proof")
	pin, e := json.Marshal(updatePin{Version: 1, ManifestSHA256: digest(raw), ReleaseKeySHA256: digest(key), MinimumSequence: 2})
	if e != nil {
		t.Fatal(e)
	}
	return raw, pin, key
}
func TestReleaseExactPinFloorExpiryArchitectureAndAssetClosure(t *testing.T) {
	raw, pin, key := releaseInputs(t)
	now := time.Unix(1700000000, 0)
	if _, e := parseRelease(raw, pin, key, "amd64", 1, now); e != nil {
		t.Fatal(e)
	}
	r, e := parseRelease(raw, pin, key, "amd64", 1, now)
	if e != nil || !releaseStillSelected(r, pin, pin, raw, key, now) {
		t.Fatal("fresh admitted release")
	}
	if releaseStillSelected(r, pin, pin, raw, key, time.Unix(r.Expires, 0)) || releaseStillSelected(r, pin, append(append([]byte(nil), pin...), ' '), raw, key, now) || releaseStillSelected(r, pin, pin, raw, []byte("changed"), now) {
		t.Fatal("policy/expiry changed before effect")
	}
	for _, test := range []struct {
		raw, pin, key []byte
		arch          string
		prior         uint64
		now           time.Time
	}{
		{append(append([]byte(nil), raw...), ' '), pin, key, "amd64", 1, now},
		{raw, pin, []byte("different key"), "amd64", 1, now},
		{raw, pin, key, "arm64", 1, now}, {raw, pin, key, "amd64", 2, now},
		{raw, pin, key, "amd64", 1, time.Unix(1800000000, 0)},
	} {
		if _, e := parseRelease(test.raw, test.pin, test.key, test.arch, test.prior, test.now); e == nil {
			t.Fatal("changed/stale release admitted")
		}
	}
	for _, bad := range []string{`{"version":1,"version":1}`, `{"Version":1}`, `{"version":1,"verſion":1}`, `{"version":1,"ver\u017fion":1}`, `{"minimum_sequence":1,"minimum_ſequence":2}`, `{"version":null}`, `{"version":1} {}`, `{"unknown":1}`} {
		var p updatePin
		if maintenanceJSON([]byte(bad), &p) == nil {
			t.Fatal("ambiguous policy")
		}
	}
}

type updateMemory struct {
	*memoryBackend
	unknownInstall, unknownReadback bool
}

func (m *updateMemory) release(context.Context) (*releaseManifest, error) {
	if e := m.hit("release-auth"); e != nil {
		return nil, e
	}
	return &releaseManifest{Sequence: 2}, nil
}
func (m *updateMemory) updateIntent(*releaseManifest) error { return m.hit("update-intent") }
func (m *updateMemory) installRelease(context.Context, *releaseManifest) (bool, error) {
	return !m.unknownInstall, m.hit("package-install")
}
func (m *updateMemory) installedRelease(context.Context, *releaseManifest) (bool, error) {
	return !m.unknownReadback, m.hit("installed-readback")
}
func (m *updateMemory) updateComplete(*releaseManifest) error { return m.hit("update-complete") }
func TestPinnedUpdateActualCoordinatorStopsOnEveryBoundary(t *testing.T) {
	for _, fault := range []string{"", "release-auth", "update-intent", "package-install", "installed-readback", "update-complete", "unknown-install", "unknown-readback"} {
		m := &updateMemory{memoryBackend: memory(t)}
		m.r = record{seq: 5, phase: stopped, current: m.next.id}
		m.fail = fault
		m.unknownInstall = fault == "unknown-install"
		m.unknownReadback = fault == "unknown-readback"
		e := updateStopped(context.Background(), m)
		if (e == nil) != (fault == "") {
			t.Fatal(fault, e)
		}
		want := []string{"load", "release-auth", "update-intent", "package-install", "installed-readback", "update-complete"}
		if fault != "" {
			stop := fault
			if fault == "unknown-install" {
				stop = "package-install"
			}
			if fault == "unknown-readback" {
				stop = "installed-readback"
			}
			for i, call := range want {
				if call == stop {
					want = want[:i+1]
					break
				}
			}
			if fault != "release-auth" {
				want = append(want, "quarantine")
			}
		}
		if strings.Join(m.calls, ",") != strings.Join(want, ",") {
			t.Fatal(fault, m.calls)
		}
		if fault != "" && fault != "release-auth" && !m.quarantined {
			t.Fatal("lost uncertainty", fault)
		}
	}
}
func TestCertificateStageUsesExistingJournalAndNoServiceBirth(t *testing.T) {
	m := memory(t)
	old := m.next
	m.items[old.id] = old
	m.r = record{seq: 5, phase: stopped, current: old.id}
	c := example(t, "next.example.test")
	if stageCandidate(context.Background(), m, m.r, c) != nil || m.r.current != old.id || m.r.staged != c.id || strings.Contains(strings.Join(m.calls, ","), "serve") {
		t.Fatal("certificate stage selected/live-started", m.calls)
	}
	for _, fault := range []string{"save", "append:3", "validate:" + c.id} {
		x := memory(t)
		x.r = record{seq: 5, phase: stopped, current: x.next.id}
		x.fail = fault
		if stageCandidate(context.Background(), x, x.r, c) == nil {
			t.Fatal("stage fault ignored", fault)
		}
	}
}

func TestStoppedUpdateLeavesRoomForLaterStart(t *testing.T) {
	for _, free := range []uint64{3, 4} {
		m := &updateMemory{memoryBackend: memory(t)}
		m.r = record{seq: maxJournal - free, phase: stopped, current: m.next.id}
		err := updateStopped(context.Background(), m)
		if free == 3 && (err == nil || m.quarantined || strings.Join(m.calls, ",") != "load") {
			t.Fatal("updated a generation that cannot restart", m.calls)
		}
		if free == 4 && (err != nil || m.calls[len(m.calls)-1] != "update-complete") {
			t.Fatal("exact-fit stopped update refused", err, m.calls)
		}
	}
}
