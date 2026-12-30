//go:build vectivium_standalone_source

package standalone

import (
	"bytes"
	"context"
	"crypto/sha256"
	"crypto/tls"
	"crypto/x509"
	"encoding/hex"
	"encoding/json"
	"encoding/pem"
	"io"
	"net/url"
	"regexp"
	"sort"
	"strings"
	"time"
	"unicode/utf8"
)

// Fixed private maintenance configuration, admitted by the actual root store.
// No API accepts a CA default, arbitrary command, path, PID or completion token.
type certificatePolicy struct {
	Version         int      `json:"version"`
	Mode            string   `json:"mode"`
	Domains         []string `json:"domains"`
	RootsSHA256     string   `json:"roots_sha256"`
	IssuerDirectory string   `json:"issuer_directory"`
	RevokedSHA256   []string `json:"revoked_sha256,omitempty"`
}
type updatePin struct {
	Version          int    `json:"version"`
	ManifestSHA256   string `json:"manifest_sha256"`
	ReleaseKeySHA256 string `json:"release_key_sha256"`
	MinimumSequence  uint64 `json:"minimum_sequence"`
	InstallAfter     int64  `json:"install_after,omitempty"`
}
type releasePackage struct {
	Name   string `json:"name"`
	SHA256 string `json:"sha256"`
}
type releaseManifest struct {
	Version      int                `json:"version"`
	Sequence     uint64             `json:"sequence"`
	Expires      int64              `json:"expires"`
	Architecture string             `json:"architecture"`
	StateSchema  int                `json:"state_schema"`
	Packages     []releasePackage   `json:"packages"`
	Files        []releaseInstalled `json:"files"`
}
type releaseInstalled struct {
	Name   string `json:"name"`
	SHA256 string `json:"sha256"`
}

var installedAssets = map[string]struct {
	Path string
	Mode uint32
}{
	"cli":        {"usr/local/sbin/vectivium", 0555},
	"supervisor": {"usr/local/libexec/vectivium-supervisor", 0500},
	"rc":         {"etc/rc.d/vectivium", 0555},
	"profile":    {"usr/local/share/vectivium/appliance-profile.json", 0444},
	"haproxy":    {"usr/local/sbin/haproxy", 0555},
}

var localPackage = regexp.MustCompile(`^[a-zA-Z0-9][a-zA-Z0-9+_.-]*\.tgz$`)
var domainName = regexp.MustCompile(`^[a-z0-9]([a-z0-9.-]*[a-z0-9])?$`)

func digest(raw []byte) string { v := sha256.Sum256(raw); return hex.EncodeToString(v[:]) }

// Called only after cryptographic startup admission. This computes scheduling,
// never certificate validity or authority. Keep the base client's renewal
// threshold and inspect again at most an hour later (or at expiry if earlier).
func renewalSchedule(leaf *x509.Certificate, now time.Time) (due bool, next time.Time, err error) {
	if leaf == nil || !leaf.NotAfter.After(leaf.NotBefore) || now.Before(leaf.NotBefore) || !now.Before(leaf.NotAfter) {
		return false, time.Time{}, ErrUnavailable
	}
	lifetime := leaf.NotAfter.Sub(leaf.NotBefore)
	remaining := lifetime / 3
	if lifetime <= 10*24*time.Hour {
		remaining = lifetime / 2
	}
	threshold := leaf.NotAfter.Add(-remaining)
	next = now.Add(time.Hour)
	if threshold.After(now) && threshold.Before(next) {
		next = threshold
	}
	if leaf.NotAfter.Before(next) {
		next = leaf.NotAfter
	}
	return !now.Before(threshold), next, nil
}

// The three small closed schemas reject duplicate/case-aliased keys and nulls;
// unlike encoding/json's struct decoder alone they cannot hide a second policy.
func maintenanceJSON(raw []byte, target any) error {
	if len(raw) == 0 || len(raw) > 65536 || !utf8.Valid(raw) {
		return ErrUnavailable
	}
	d := json.NewDecoder(bytes.NewReader(raw))
	d.UseNumber()
	var value func(int) error
	value = func(depth int) error {
		if depth > 8 {
			return ErrUnavailable
		}
		t, e := d.Token()
		if e != nil || t == nil {
			return ErrUnavailable
		}
		x, ok := t.(json.Delim)
		if !ok {
			return nil
		}
		if x != '{' && x != '[' {
			return ErrUnavailable
		}
		seen := map[string]bool{}
		for d.More() {
			if x == '{' {
				k, e := d.Token()
				key, ok := k.(string)
				if e != nil || !ok || key == "" || seen[key] {
					return ErrUnavailable
				}
				for i, c := range []byte(key) {
					if !(c >= 'a' && c <= 'z' || c == '_' || i > 0 && c >= '0' && c <= '9') {
						return ErrUnavailable
					}
				}
				seen[key] = true
			}
			if value(depth+1) != nil {
				return ErrUnavailable
			}
		}
		_, e = d.Token()
		return e
	}
	if value(0) != nil {
		return ErrUnavailable
	}
	if _, e := d.Token(); e != io.EOF {
		return ErrUnavailable
	}
	d = json.NewDecoder(bytes.NewReader(raw))
	d.DisallowUnknownFields()
	if d.Decode(target) != nil {
		return ErrUnavailable
	}
	return nil
}

func parseCertificatePolicy(raw []byte, names []string) (*certificatePolicy, error) {
	var p certificatePolicy
	if maintenanceJSON(raw, &p) != nil || p.Version != 1 || !identifier(p.RootsSHA256) || len(p.Domains) == 0 || len(p.Domains) > 64 {
		return nil, ErrUnavailable
	}
	want := append([]string(nil), names...)
	sort.Strings(want)
	got := append([]string(nil), p.Domains...)
	sort.Strings(got)
	if len(got) != len(want) {
		return nil, ErrUnavailable
	}
	for i, n := range got {
		base := n
		if strings.HasPrefix(base, "*.") && p.Mode == "external" {
			base = strings.TrimPrefix(base, "*.")
		}
		if n != want[i] || len(n) > 253 || !domainName.MatchString(base) || strings.Contains(base, "..") || i > 0 && n == got[i-1] {
			return nil, ErrUnavailable
		}
		for _, label := range strings.Split(base, ".") {
			if len(label) == 0 || len(label) > 63 || label[0] == '-' || label[len(label)-1] == '-' {
				return nil, ErrUnavailable
			}
		}
	}
	if len(p.RevokedSHA256) > 64 {
		return nil, ErrUnavailable
	}
	for _, revoked := range p.RevokedSHA256 {
		if !identifier(revoked) {
			return nil, ErrUnavailable
		}
	}
	switch p.Mode {
	case "external":
		if p.IssuerDirectory != "" {
			return nil, ErrUnavailable
		}
	case "acme-http-01":
		u, e := url.Parse(p.IssuerDirectory)
		if e != nil || u.Scheme != "https" || u.Hostname() == "" || u.User != nil || u.RawQuery != "" || u.Fragment != "" || len(p.IssuerDirectory) > 1024 || strings.ContainsAny(p.IssuerDirectory, "\"\\\r\n\t ") {
			return nil, ErrUnavailable
		}
		for _, c := range []byte(p.IssuerDirectory) {
			if c < 33 || c > 126 {
				return nil, ErrUnavailable
			}
		}
	default:
		return nil, ErrUnavailable
	}
	p.Domains = got
	return &p, nil
}

// Generates the real base-client configuration; no enrollment/key-generation
// operation is run here. Dedicated HTTP-01 owner and private account admission
// remain required before the optional acquisition action may be enabled.
// Configuration is generated together with the fixed, retained attempt path in
// acme_source.go. There is no shared output file to overwrite or .1 to reclaim.

// Rebuild only the public material of the actual immutable current snapshot.
// Root trust is explicit, not the last certificate in the supplied chain.
func certificateReplacement(c *candidate, p *certificatePolicy, public, roots []byte, now time.Time) (*candidate, error) {
	if c == nil || p == nil || len(p.Domains) == 0 || len(p.Domains) != len(c.names) || digest(roots) != p.RootsSHA256 || len(public) > 81920 || len(roots) > 32768 || !materialShape(public, true) || !materialShape(roots, false) {
		return nil, ErrUnavailable
	}
	pair, e := tls.X509KeyPair(public, public)
	if e != nil || len(pair.Certificate) == 0 || len(pair.Certificate) > 8 {
		return nil, ErrUnavailable
	}
	leaf, e := x509.ParseCertificate(pair.Certificate[0])
	if e != nil || leaf.IsCA {
		return nil, ErrUnavailable
	}
	for _, revoked := range p.RevokedSHA256 {
		if revoked == digest(pair.Certificate[0]) {
			return nil, ErrUnavailable
		}
	}
	pool := x509.NewCertPool()
	for rest := roots; len(bytes.TrimSpace(rest)) != 0; {
		block, tail := pem.Decode(bytes.TrimSpace(rest))
		if block == nil || block.Type != "CERTIFICATE" {
			return nil, ErrUnavailable
		}
		ca, e := x509.ParseCertificate(block.Bytes)
		if e != nil || !ca.IsCA || ca.KeyUsage&x509.KeyUsageCertSign == 0 || now.Before(ca.NotBefore) || !now.Before(ca.NotAfter) {
			return nil, ErrUnavailable
		}
		pool.AddCert(ca)
		rest = tail
	}
	intermediates := x509.NewCertPool()
	prior := leaf
	for _, der := range pair.Certificate[1:] {
		cert, e := x509.ParseCertificate(der)
		if e != nil || now.Before(cert.NotBefore) || !now.Before(cert.NotAfter) || prior.CheckSignatureFrom(cert) != nil {
			return nil, ErrUnavailable
		}
		intermediates.AddCert(cert)
		prior = cert
	}
	for _, name := range p.Domains {
		if strings.HasPrefix(name, "*.") {
			present := false
			for _, san := range leaf.DNSNames {
				present = present || san == name
			}
			if !present {
				return nil, ErrUnavailable
			}
			name = "vectivium-scope-check." + strings.TrimPrefix(name, "*.")
		}
		if _, e = leaf.Verify(x509.VerifyOptions{DNSName: name, Roots: pool, Intermediates: intermediates, CurrentTime: now, KeyUsages: []x509.ExtKeyUsage{x509.ExtKeyUsageServerAuth}}); e != nil {
			return nil, ErrUnavailable
		}
	}
	material := map[string][]byte{}
	for name, raw := range c.files {
		if name != "model.json" && name != "frontend.cfg" {
			material[name] = raw
		}
	}
	material["public.pem"] = public
	return prepare(c.files["model.json"], material)
}

func parseUpdatePin(raw []byte) (*updatePin, error) {
	var pin updatePin
	if maintenanceJSON(raw, &pin) != nil || pin.Version != 1 || pin.MinimumSequence == 0 || !identifier(pin.ManifestSHA256) || !identifier(pin.ReleaseKeySHA256) || pin.InstallAfter < 0 {
		return nil, ErrUnavailable
	}
	return &pin, nil
}

func parseRelease(raw, pinRaw, key []byte, architecture string, previous uint64, now time.Time) (*releaseManifest, error) {
	pin, err := parseUpdatePin(pinRaw)
	var release releaseManifest
	if err != nil || digest(raw) != pin.ManifestSHA256 || digest(key) != pin.ReleaseKeySHA256 {
		return nil, ErrUnavailable
	}
	if maintenanceJSON(raw, &release) != nil || release.Version != 1 || release.StateSchema != 1 || release.Sequence == 0 || release.Sequence < pin.MinimumSequence || release.Sequence <= previous || release.Expires <= now.Unix() || pin.InstallAfter >= release.Expires || release.Architecture != architecture || len(release.Packages) == 0 || len(release.Packages) > 16 {
		return nil, ErrUnavailable
	}
	seen := map[string]bool{}
	product := false
	for _, p := range release.Packages {
		if !localPackage.MatchString(p.Name) || strings.Contains(p.Name, "..") || !identifier(p.SHA256) || seen[p.Name] {
			return nil, ErrUnavailable
		}
		seen[p.Name] = true
		product = product || strings.HasPrefix(p.Name, "vectivium-")
	}
	if !product || len(release.Files) != len(installedAssets) {
		return nil, ErrUnavailable
	}
	seen = map[string]bool{}
	for _, f := range release.Files {
		if _, ok := installedAssets[f.Name]; !ok || seen[f.Name] || !identifier(f.SHA256) {
			return nil, ErrUnavailable
		}
		seen[f.Name] = true
	}
	return &release, nil
}

// Used again at the last package-birth admission. Preparation never turns
// expiry or the operator's pinned policy into a renewable freshness lease.
func releaseStillSelected(r *releaseManifest, frozen, current, raw, key []byte, now time.Time) bool {
	if r == nil || now.Unix() >= r.Expires || !bytes.Equal(frozen, current) {
		return false
	}
	pin, err := parseUpdatePin(current)
	return err == nil && r.Sequence >= pin.MinimumSequence && pin.InstallAfter < r.Expires && digest(raw) == pin.ManifestSHA256 && digest(key) == pin.ReleaseKeySHA256
}

// Private store contract. Native methods use held protected material and fixed
// base-tool arguments; tests intercept these exact transaction boundaries.
type updateBackend interface {
	backend
	release(context.Context) (*releaseManifest, error)
	updateIntent(*releaseManifest) error
	installRelease(context.Context, *releaseManifest) (bool, error)
	installedRelease(context.Context, *releaseManifest) (bool, error)
	updateComplete(*releaseManifest) error
}

type updateResumeBackend interface {
	updateBackend
	retireUpdateControl(context.Context) error
	handoffUpdatedOwner(context.Context) error
}

// Fix the child-admission origin before any handoff preparation. Four seconds
// of retirement remain inside the original operation even if preparation stalls.
func updateHandoffDeadline(operationEnd, now time.Time) (time.Time, error) {
	if operationEnd.IsZero() || !now.Add(8*time.Second).Before(operationEnd) {
		return time.Time{}, ErrUnavailable
	}
	return now.Add(4 * time.Second), nil
}

func parseUpdatedSelection(raw, policy, key, retainedPin []byte, expected, architecture string, sequence uint64, now time.Time) (*releaseManifest, error) {
	if !identifier(expected) || digest(raw) != expected || sequence == 0 || string(retainedPin) != digest(policy)+"\n" {
		return nil, ErrUnavailable
	}
	r, e := parseRelease(raw, policy, key, architecture, sequence-1, now)
	if e != nil || r.Sequence != sequence {
		return nil, ErrUnavailable
	}
	return r, nil
}

// Drain old STOP admission before the sole new-helper attempt. The continuously
// owned context spans update, endpoint retirement and acknowledged handoff.
func updateResumeLoaded(ctx context.Context, b updateResumeBackend, r record) error {
	updateErr := updateStoppedLoaded(ctx, b, r)
	retireErr := b.retireUpdateControl(ctx)
	if updateErr != nil || retireErr != nil || ctx == nil || ctx.Err() != nil {
		return ErrUnavailable
	}
	return b.handoffUpdatedOwner(ctx)
}

func updateStopped(ctx context.Context, b updateBackend) error {
	if ctx == nil || ctx.Err() != nil {
		return ErrUnavailable
	}
	r, e := b.load()
	if e != nil {
		return ErrUnavailable
	}
	return updateStoppedLoaded(ctx, b, r)
}
func updateStoppedLoaded(ctx context.Context, b updateBackend, r record) error {
	if ctx == nil || ctx.Err() != nil || !validRecord(r) || r.phase != stopped || r.staged != "" || !identifier(r.current) {
		return ErrUnavailable
	}
	// Even a stopped-only install must leave room for the next owner to
	// record validation, staging, startup and a terminal outcome.
	if r.seq > maxJournal-startRecords {
		return ErrUnavailable
	}
	release, e := b.release(ctx)
	if e != nil || release == nil || ctx.Err() != nil {
		return ErrUnavailable
	}
	if b.updateIntent(release) != nil {
		b.quarantine()
		return ErrUnavailable
	}
	known, e := b.installRelease(ctx, release)
	if !known || e != nil || ctx.Err() != nil {
		b.quarantine()
		return ErrUnavailable
	}
	known, e = b.installedRelease(ctx, release)
	if !known || e != nil || ctx.Err() != nil || b.updateComplete(release) != nil {
		b.quarantine()
		return ErrUnavailable
	}
	return nil
}

func stageCandidate(ctx context.Context, b backend, r record, c *candidate) error {
	if ctx == nil || ctx.Err() != nil || !validRecord(r) || r.phase != stopped || r.staged != "" || c == nil || !identifier(c.id) || r.seq >= maxJournal-2 {
		return ErrUnavailable
	}
	if b.save(c) != nil {
		b.quarantine()
		return ErrUnavailable
	}
	intent := r
	intent.seq++
	intent.phase = validating
	intent.staged = c.id
	if !transition(r, intent) || b.append(intent) != nil {
		b.quarantine()
		return ErrUnavailable
	}
	known, e := b.validate(ctx, c)
	if !known {
		b.quarantine()
		return ErrUnavailable
	}
	out := intent
	out.seq++
	out.phase = staged
	if e != nil || ctx.Err() != nil {
		out.phase = rejected
		out.staged = ""
	}
	if !transition(intent, out) || b.append(out) != nil {
		b.quarantine()
		return ErrUnavailable
	}
	if e != nil || ctx.Err() != nil {
		return ErrUnavailable
	}
	return nil
}

// These private boundaries are implemented by the continuously held native
// service store. A pending command, certificate filename or hash is not a writer.
type renewalPreparation interface {
	replacement(context.Context, *candidate) (*candidate, error)
	reserveReplacement(*candidate) error
	save(*candidate) error
	read(string) (*candidate, error)
	quarantine()
}

func prepareRenewal(ctx context.Context, b renewalPreparation, current *candidate) (*candidate, error) {
	if ctx == nil || ctx.Err() != nil || current == nil {
		return nil, ErrUnavailable
	}
	c, e := b.replacement(ctx, current)
	if e != nil || c == nil || c.id == current.id || ctx.Err() != nil {
		return nil, ErrUnavailable
	}
	// Reservation may scan every retained generation. Recheck STOP before saving.
	if b.reserveReplacement(c) != nil || ctx.Err() != nil {
		return nil, ErrUnavailable
	}
	if b.save(c) != nil {
		b.quarantine()
		return nil, ErrUnavailable
	}
	held, e := b.read(c.id)
	if e != nil || !sameCandidate(c, held) {
		b.quarantine()
		return nil, ErrUnavailable
	}
	if ctx.Err() != nil {
		return nil, ErrUnavailable
	}
	return held, nil
}

// The caller must first consume its original child and persist terminal state.
// No original service stop, alternate generation or fallback is performed here.
func applyRenewal(ctx context.Context, b backend, r record, prepared *candidate) error {
	if ctx == nil || ctx.Err() != nil || prepared == nil || r.phase != stopped || r.seq > maxJournal-6 {
		return ErrUnavailable
	}
	held, e := b.read(prepared.id)
	if e != nil || !sameCandidate(prepared, held) {
		b.quarantine()
		return ErrUnavailable
	}
	if stageCandidate(ctx, b, r, held) != nil {
		return ErrUnavailable
	}
	stagedRecord := r
	stagedRecord.seq += 2
	stagedRecord.phase = staged
	stagedRecord.staged = held.id
	return operateLoaded(ctx, Apply, b, stagedRecord)
}

type renewalBackend interface {
	completeRenewal(context.Context, record) error
}

func renewalCapacity(r record) bool {
	// old terminal(1), stage(2), Apply validation/outcome/start/terminal(4)
	return validRecord(r) && r.phase == starting && r.seq <= maxJournal-7
}
