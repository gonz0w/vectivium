//go:build openbsd && (amd64 || arm64) && vectivium_standalone_source

package standalone

import (
	"bytes"
	"context"
	"crypto/sha256"
	"encoding/hex"
	"fmt"
	"io"
	"runtime"
	"sort"
	"strconv"
	"strings"
	"time"

	"golang.org/x/sys/unix"
)

type nativeMaintenance struct {
	config, incoming, certificates, history *held
	attempts                                *held
	key, signature, manifest                *held
	packages                                []*held
	validated                               *releaseManifest
	attempt                                 *held
	policy                                  []byte
}

// Same actual protected-root/writer owner as ordinary standalone operations.
// A running/uncertain service refuses lock/inventory admission. The dedicated
// 120s maintenance window includes acquisition, authentication, package command
// and installed readback, and never extends startup/stop/client deadlines.
// Public source entry still refuses, including these new verbs.
func maintainStoppedNative(ctx context.Context, update bool) (out error) {
	if ctx == nil || ctx.Err() != nil {
		return ErrUnavailable
	}
	s, e := openNativeStoreUntil(ctx, false, time.Now().Add(120*time.Second), false)
	if e != nil {
		return ErrUnavailable
	}
	defer func() {
		if s.close() != nil {
			out = ErrUnavailable
		}
	}()
	return maintainWithStore(ctx, s, update)
}

func maintainWithStore(ctx context.Context, s *nativeStore, update bool) error {
	r, e := s.load()
	if e != nil || r.phase != stopped || r.staged != "" || !identifier(r.current) {
		return ErrUnavailable
	}
	if s.stoppedEndpointAbsent() != nil || s.openMaintenance() != nil {
		return ErrUnavailable
	}
	if update {
		return updateStoppedLoaded(ctx, s, r)
	}
	c, e := s.read(r.current)
	if e != nil {
		return ErrUnavailable
	}
	policy, e := s.readFile(s.maintenance.config, "certificate.json", 65536)
	if e != nil {
		return ErrUnavailable
	}
	p, e := parseCertificatePolicy(policy, c.names)
	if e != nil {
		return ErrUnavailable
	}
	// Explicit ACME configuration can be compiled, but no acquisition occurs
	// until the separately owned challenge/account lifetime is implemented.
	if p.Mode != "external" {
		return ErrUnavailable
	}
	public, e := s.externalCertificate()
	if e != nil {
		return ErrUnavailable
	}
	roots, e := s.readFile(s.maintenance.config, "frontend-roots.pem", 32768)
	if e != nil {
		return ErrUnavailable
	}
	staged, e := certificateReplacement(c, p, public, roots, time.Now())
	if e != nil {
		return ErrUnavailable
	}
	// Same input-free candidate transaction. A certificate cannot replace the
	// route/backend model or create a new process directly.
	return stageCandidate(ctx, s, r, staged)
}

func (s *nativeStore) stoppedEndpointAbsent() error {
	p := s.root
	for _, part := range []struct {
		name string
		mode uint32
	}{{"var", 0755}, {"run", 0755}, {"vectivium", 0700}, {"standalone", 0700}} {
		next, e := s.open(p, part.name, true, part.mode)
		if e != nil {
			return e
		}
		p = next
	}
	var st unix.Stat_t
	if !s.live() || unix.Fstatat(p.fd(), "control.sock", &st, unix.AT_SYMLINK_NOFOLLOW) != unix.ENOENT {
		return ErrUnavailable
	}
	return nil
}

// Optional explicit maintenance trust applies to ordinary startup/recovery too.
// Absence leaves the existing manually commissioned mode; a present invalid
// policy never falls back to ambient roots or prior material.
// Read current protected trust at each material admission. Existing helpers
// freeze its meaning: a changed/added/removed policy refuses, never hot reloads.
func (s *nativeStore) readCertificateTrust() (raw, roots []byte, out error) {
	if !s.live() {
		return nil, nil, ErrUnavailable
	}
	var opened []*held
	defer func() {
		for i := len(opened) - 1; i >= 0; i-- {
			if opened[i].close() != nil {
				s.quarantine()
				out = ErrUnavailable
			}
		}
	}()
	parent := s.root
	for _, part := range []struct {
		name string
		mode uint32
	}{{"etc", 0755}, {"vectivium", 0700}, {"standalone", 0700}} {
		next, e := s.open(parent, part.name, true, part.mode)
		if e != nil {
			return nil, nil, e
		}
		opened = append(opened, next)
		parent = next
	}
	var st unix.Stat_t
	if e := unix.Fstatat(parent.fd(), "maintenance", &st, unix.AT_SYMLINK_NOFOLLOW); e == unix.ENOENT {
		return nil, nil, nil
	} else if e != nil {
		return nil, nil, ErrUnavailable
	}
	config, e := s.open(parent, "maintenance", true, 0700)
	if e != nil {
		return nil, nil, e
	}
	opened = append(opened, config)
	if e := unix.Fstatat(config.fd(), "certificate.json", &st, unix.AT_SYMLINK_NOFOLLOW); e == unix.ENOENT {
		return nil, nil, nil
	} else if e != nil {
		return nil, nil, ErrUnavailable
	}
	raw, e = s.readFile(config, "certificate.json", 65536)
	if e != nil {
		return nil, nil, e
	}
	roots, e = s.readFile(config, "frontend-roots.pem", 32768)
	return raw, roots, e
}
func (s *nativeStore) checkCertificatePolicy(c *candidate) error {
	if c == nil || !s.live() {
		return ErrUnavailable
	}
	raw, roots, e := s.readCertificateTrust()
	if e != nil {
		return e
	}
	if s.certificateChecked && (!bytes.Equal(raw, s.certificatePolicyBytes) || !bytes.Equal(roots, s.certificateRoots)) {
		return ErrUnavailable
	}
	if len(raw) == 0 {
		s.certificateChecked = true
		return nil
	}
	policy, e := parseCertificatePolicy(raw, c.names)
	if e != nil {
		return e
	}
	verified, e := certificateReplacement(c, policy, c.files["public.pem"], roots, time.Now())
	if e != nil || !sameCandidate(c, verified) {
		return ErrUnavailable
	}
	s.certificatePolicy, s.certificatePolicyBytes, s.certificateRoots = policy, bytes.Clone(raw), bytes.Clone(roots)
	s.certificateChecked = true
	return nil
}

func (s *nativeStore) openMaintenance() error {
	if !s.live() {
		return ErrUnavailable
	}
	if s.maintenance != nil {
		return nil
	}
	etc, e := s.open(s.root, "etc", true, 0755)
	if e != nil {
		return e
	}
	p := etc
	for _, n := range []string{"vectivium", "standalone", "maintenance"} {
		p, e = s.open(p, n, true, 0700)
		if e != nil {
			return e
		}
	}
	m := &nativeMaintenance{config: p}
	p = s.root
	for _, n := range []string{"var", "db", "vectivium", "maintenance"} {
		mode := uint32(0755)
		if n == "vectivium" || n == "maintenance" {
			mode = 0700
		}
		p, e = s.open(p, n, true, mode)
		if e != nil {
			return e
		}
	}
	incoming, e := s.open(p, "incoming", true, 0700)
	if e != nil {
		return e
	}
	names, e := s.names(incoming, 3)
	sort.Strings(names)
	if e != nil && e != io.EOF || fmt.Sprint(names) != "[certificates updates]" {
		return ErrUnavailable
	}
	m.incoming, e = s.open(incoming, "updates", true, 0700)
	if e != nil {
		return e
	}
	m.certificates, e = s.open(incoming, "certificates", true, 0700)
	if e != nil {
		return e
	}
	m.history, e = s.open(p, "history", true, 0700)
	if e != nil {
		return e
	}
	m.attempts, e = s.open(p, "certificate-attempts", true, 0700)
	if e == nil {
		s.maintenance = m
	}
	return e
}

func (s *nativeStore) heldBytes(parent *held, name string, want []byte) (*held, error) {
	f, e := s.open(parent, name, false, 0600)
	if e != nil {
		return nil, e
	}
	st, e := s.stat(f)
	if e != nil || st.Size != int64(len(want)) {
		return nil, ErrUnavailable
	}
	raw := make([]byte, len(want))
	n, e := f.file.ReadAt(raw, 0)
	if e != nil || n != len(raw) || !bytes.Equal(raw, want) || !s.name(parent, f, name, st) {
		return nil, ErrUnavailable
	}
	return f, nil
}
func (s *nativeStore) hashHeld(f *held) (string, error) {
	st, e := s.stat(f)
	if e != nil || st.Size < 1 {
		return "", ErrUnavailable
	}
	h := sha256.New()
	buffer := make([]byte, 65536)
	for offset := int64(0); offset < st.Size; {
		if !s.live() {
			return "", ErrUnavailable
		}
		want := int64(len(buffer))
		if st.Size-offset < want {
			want = st.Size - offset
		}
		n, e := f.file.ReadAt(buffer[:want], offset)
		if n != int(want) || e != nil {
			return "", ErrUnavailable
		}
		h.Write(buffer[:n])
		offset += int64(n)
	}
	after, e := s.stat(f)
	if e != nil || !sameStat(st, after) {
		return "", ErrUnavailable
	}
	return hex.EncodeToString(h.Sum(nil)), nil
}

func (s *nativeStore) release(ctx context.Context) (*releaseManifest, error) {
	m := s.maintenance
	if m == nil {
		return nil, ErrUnavailable
	}
	if m.validated != nil {
		// Only the actual scheduled owner may reuse its pre-birth authenticated
		// handles, after the original HAProxy terminal record and consuming wait.
		o, u := s.process, s.scheduled
		if u == nil || !u.stop || o == nil || !o.updateStop || !o.reaped || !o.sealed || o.uncertain || o.queue.fd() >= 0 || s.latest.phase != stopped || !s.releaseCurrent(m.validated) {
			return nil, ErrUnavailable
		}
		return m.validated, nil
	}
	previous, e := s.maintenanceHistory(m.history, true)
	if e != nil {
		return nil, e
	}
	pin, e := s.readFile(m.config, "update.json", 65536)
	if e != nil {
		return nil, e
	}
	raw, e := s.readFile(m.incoming, "manifest.json", 65536)
	if e != nil {
		return nil, e
	}
	key, e := s.readFile(m.config, "release.pub", 8192)
	if e != nil {
		return nil, e
	}
	sig, e := s.readFile(m.incoming, "manifest.sig", 16384)
	if e != nil {
		return nil, e
	}
	release, e := parseRelease(raw, pin, key, runtime.GOARCH, previous, time.Now())
	if e != nil {
		return nil, e
	}
	m.policy = bytes.Clone(pin)
	m.key, e = s.heldBytes(m.config, "release.pub", key)
	if e != nil {
		return nil, e
	}
	m.signature, e = s.heldBytes(m.incoming, "manifest.sig", sig)
	if e != nil {
		return nil, e
	}
	m.manifest, e = s.heldBytes(m.incoming, "manifest.json", raw)
	if e != nil {
		return nil, e
	}
	known, e := s.runOwned(ctx, nil, ownedReleaseVerify)
	if !known || e != nil || ctx.Err() != nil {
		s.quarantine()
		return nil, ErrUnavailable
	}
	allowed := map[string]bool{"manifest.json": true, "manifest.sig": true}
	for _, p := range release.Packages {
		allowed[p.Name] = true
		f, e := s.open(m.incoming, p.Name, false, 0600)
		if e != nil {
			return nil, e
		}
		got, e := s.hashHeld(f)
		st, se := s.stat(f)
		if e != nil || se != nil || got != p.SHA256 || !s.name(m.incoming, f, p.Name, st) {
			return nil, ErrUnavailable
		}
		m.packages = append(m.packages, f)
	}
	entries, e := s.names(m.incoming, 19)
	if e != nil && e != io.EOF || len(entries) != len(allowed) {
		return nil, ErrUnavailable
	}
	for _, n := range entries {
		if !allowed[n] {
			return nil, ErrUnavailable
		}
	}
	m.validated = release
	return release, nil
}
func (s *nativeStore) updateIntent(r *releaseManifest) error {
	m := s.maintenance
	if m == nil || r != m.validated || m.attempt != nil || !s.releaseCurrent(r) {
		return ErrUnavailable
	}
	d, e := s.mkdir(m.history, fmt.Sprintf("%020d", r.Sequence))
	if e != nil {
		return e
	}
	m.attempt = d
	// Bind actual authenticated manifest bytes, not a caller's version claim.
	raw := make([]byte, 65536)
	st, e := s.stat(m.manifest)
	if e != nil || st.Size > int64(len(raw)) {
		return ErrUnavailable
	}
	n, e := m.manifest.file.ReadAt(raw[:st.Size], 0)
	if e != nil || n != int(st.Size) {
		return ErrUnavailable
	}
	if _, e = s.writeNew(d, "intent", []byte(digest(raw[:st.Size])+"\n")); e != nil {
		return e
	}
	// Preserve the exact already-authenticated release material before package
	// effects. A future new helper can reauthenticate; a completion digest alone
	// cannot reconstruct it after incoming delivery changes.
	if _, e = s.writeNew(d, "manifest.json", raw[:st.Size]); e != nil {
		return e
	}
	for _, entry := range []struct {
		name  string
		file  *held
		limit int
	}{{"manifest.sig", m.signature, 16384}, {"release.pub", m.key, 8192}} {
		value, e := s.copyHeld(entry.file, entry.limit)
		if e != nil {
			return e
		}
		if _, e = s.writeNew(d, entry.name, value); e != nil {
			return e
		}
	}
	_, e = s.writeNew(d, "pin.sha256", []byte(digest(m.policy)+"\n"))
	return e
}
func (s *nativeStore) copyHeld(f *held, limit int) ([]byte, error) {
	st, e := s.stat(f)
	if e != nil || st.Size < 1 || st.Size > int64(limit) {
		return nil, ErrUnavailable
	}
	raw := make([]byte, int(st.Size))
	n, e := f.file.ReadAt(raw, 0)
	after, se := s.stat(f)
	if e != nil || n != len(raw) || se != nil || !sameStat(st, after) {
		return nil, ErrUnavailable
	}
	return raw, nil
}
func (s *nativeStore) installRelease(ctx context.Context, r *releaseManifest) (bool, error) {
	if s.maintenance == nil || r != s.maintenance.validated || s.maintenance.attempt == nil || !s.releaseCurrent(r) {
		return true, ErrUnavailable
	}
	// Rehash the continuously held exact package files immediately before birth.
	for i, p := range r.Packages {
		got, e := s.hashHeld(s.maintenance.packages[i])
		st, se := s.stat(s.maintenance.packages[i])
		if e != nil || se != nil || got != p.SHA256 || !s.name(s.maintenance.incoming, s.maintenance.packages[i], p.Name, st) {
			return true, ErrUnavailable
		}
	}
	if !s.releaseCurrent(r) {
		return true, ErrUnavailable
	}
	return s.runOwned(ctx, nil, ownedPackageUpdate)
}

func (s *nativeStore) releaseCurrent(r *releaseManifest) bool {
	if s.maintenance == nil || r != s.maintenance.validated || time.Now().Unix() >= r.Expires || !s.live() {
		return false
	}
	policy, e := s.readFile(s.maintenance.config, "update.json", 65536)
	if e != nil {
		return false
	}
	st, e := s.stat(s.maintenance.manifest)
	if e != nil || st.Size < 1 || st.Size > 65536 {
		return false
	}
	raw := make([]byte, int(st.Size))
	n, e := s.maintenance.manifest.file.ReadAt(raw, 0)
	key, e2 := s.readFile(s.maintenance.config, "release.pub", 8192)
	return e == nil && e2 == nil && n == len(raw) && releaseStillSelected(r, s.maintenance.policy, policy, raw, key, time.Now())
}
func (s *nativeStore) installedRelease(ctx context.Context, r *releaseManifest) (bool, error) {
	if s.maintenance == nil || r != s.maintenance.validated || ctx.Err() != nil {
		return true, ErrUnavailable
	}
	parent := s.root
	for _, name := range []string{"var", "db", "pkg"} {
		next, e := s.open(parent, name, true, 0755)
		if e != nil {
			return true, e
		}
		parent = next
	}
	for _, p := range r.Packages {
		name := strings.TrimSuffix(p.Name, ".tgz")
		d, e := s.open(parent, name, true, 0755)
		if e != nil {
			return true, e
		}
		f, e := s.open(d, "+CONTENTS", false, 0644)
		if e != nil {
			return true, e
		}
		st, e := s.stat(f)
		if e != nil || st.Size < 1 || st.Size > 262144 {
			return true, ErrUnavailable
		}
		raw := make([]byte, int(st.Size))
		n, e := f.file.ReadAt(raw, 0)
		if e != nil || n != len(raw) || !s.name(d, f, "+CONTENTS", st) || bytes.Count(raw, []byte("@name ")) != 1 || !bytes.Contains(append([]byte{'\n'}, raw...), []byte("\n@name "+name+"\n")) {
			return true, ErrUnavailable
		}
		if f.close() != nil || d.close() != nil {
			s.quarantine()
			return false, ErrUnavailable
		}
	}
	for _, asset := range r.Files {
		definition := installedAssets[asset.Name]
		parts := strings.Split(definition.Path, "/")
		parent := s.root
		for _, name := range parts[:len(parts)-1] {
			next, e := s.open(parent, name, true, 0755)
			if e != nil {
				return true, e
			}
			parent = next
		}
		f, e := s.open(parent, parts[len(parts)-1], false, definition.Mode)
		if e != nil {
			return true, e
		}
		got, e := s.hashHeld(f)
		if e != nil || got != asset.SHA256 {
			return true, ErrUnavailable
		}
		if f.close() != nil {
			s.quarantine()
			return false, ErrUnavailable
		}
	}
	return true, nil
}
func (s *nativeStore) updateComplete(r *releaseManifest) error {
	if s.maintenance == nil || r != s.maintenance.validated || !s.live() {
		return ErrUnavailable
	}
	raw, e := s.readFile(s.maintenance.attempt, "intent", 65)
	if e != nil {
		return e
	}
	_, e = s.writeNew(s.maintenance.attempt, "complete", raw)
	return e
}

func (s *nativeStore) maintenanceHistory(history *held, reserve bool) (uint64, error) {
	names, e := s.names(history, 17)
	if e != nil && e != io.EOF || len(names) > 16 || reserve && len(names) >= 16 {
		return 0, ErrUnavailable
	}
	sort.Strings(names)
	var previous uint64
	for _, name := range names {
		sequence, e := strconv.ParseUint(name, 10, 64)
		if e != nil || sequence == 0 || name != fmt.Sprintf("%020d", sequence) || sequence <= previous {
			return 0, ErrUnavailable
		}
		d, e := s.open(history, name, true, 0700)
		if e != nil {
			return 0, e
		}
		intent, e := s.readFile(d, "intent", 65)
		if e != nil || len(intent) != 65 || intent[64] != '\n' || !identifier(string(intent[:64])) {
			return 0, ErrUnavailable
		}
		complete, e := s.readFile(d, "complete", 65)
		if e != nil || !bytes.Equal(intent, complete) {
			return 0, ErrUnavailable
		}
		manifest, e := s.readFile(d, "manifest.json", 65536)
		if e != nil || digest(manifest) != string(intent[:64]) {
			return 0, ErrUnavailable
		}
		pin, e := s.readFile(d, "pin.sha256", 65)
		if e != nil || len(pin) != 65 || pin[64] != '\n' || !identifier(string(pin[:64])) {
			return 0, ErrUnavailable
		}
		if _, e = s.readFile(d, "manifest.sig", 16384); e != nil {
			return 0, e
		}
		if _, e = s.readFile(d, "release.pub", 8192); e != nil {
			return 0, e
		}
		entries, e := d.file.Readdirnames(7)
		if e != nil && e != io.EOF || len(entries) != 6 {
			return 0, ErrUnavailable
		}
		sort.Strings(entries)
		if fmt.Sprint(entries) != "[complete intent manifest.json manifest.sig pin.sha256 release.pub]" {
			return 0, ErrUnavailable
		}
		if d.close() != nil {
			s.quarantine()
			return 0, ErrUnavailable
		}
		previous = sequence
	}
	return previous, nil
}

// Ordinary start/stage/recovery admission shares the persisted update barrier.
// Incomplete/uncertain package intent blocks it, even after a helper restart.
func (s *nativeStore) maintenanceSettled() error {
	if _, e := s.firstBootSelection(); e != nil {
		return e
	}
	p := s.root
	for _, name := range []string{"var", "db", "vectivium"} {
		mode := uint32(0755)
		if name == "vectivium" {
			mode = 0700
		}
		next, e := s.open(p, name, true, mode)
		if e != nil {
			return e
		}
		p = next
	}
	var st unix.Stat_t
	if e := unix.Fstatat(p.fd(), "maintenance", &st, unix.AT_SYMLINK_NOFOLLOW); e == unix.ENOENT {
		return nil
	} else if e != nil {
		return ErrUnavailable
	}
	m, e := s.open(p, "maintenance", true, 0700)
	if e != nil {
		return e
	}
	attempts, e := s.open(m, "certificate-attempts", true, 0700)
	if e != nil {
		return e
	}
	if _, e = s.acmeHistory(attempts); e != nil {
		return e
	}
	if attempts.close() != nil {
		s.quarantine()
		return ErrUnavailable
	}
	history, e := s.open(m, "history", true, 0700)
	if e != nil {
		return e
	}
	_, e = s.maintenanceHistory(history, false)
	if e != nil {
		return e
	}
	if history.close() != nil {
		s.quarantine()
		return ErrUnavailable
	}
	return nil
}

func (s *nativeStore) replacement(ctx context.Context, current *candidate) (*candidate, error) {
	if ctx == nil || ctx.Err() != nil || !s.live() || current == nil || s.openMaintenance() != nil {
		return nil, ErrUnavailable
	}
	// Current protected bytes must still equal this helper's startup trust.
	raw, roots, e := s.readCertificateTrust()
	if e != nil || !s.certificateChecked || !bytes.Equal(raw, s.certificatePolicyBytes) || !bytes.Equal(roots, s.certificateRoots) {
		return nil, ErrUnavailable
	}
	p, e := parseCertificatePolicy(s.certificatePolicyBytes, current.names)
	if e != nil {
		return nil, ErrUnavailable
	}
	var public []byte
	if p.Mode == "acme-http-01" {
		public, e = produceACME(ctx, s, p, current.files["model.json"])
	} else {
		public, e = s.externalCertificate()
	}
	if e != nil {
		return nil, e
	}
	return certificateReplacement(current, p, public, s.certificateRoots, time.Now())
}

func (s *nativeStore) externalCertificate() ([]byte, error) {
	names, e := s.names(s.maintenance.certificates, 2)
	if e != nil && e != io.EOF || fmt.Sprint(names) != "[public.pem]" {
		return nil, ErrUnavailable
	}
	return s.readFile(s.maintenance.certificates, "public.pem", 81920)
}

func (s *nativeStore) checkRenewal(c *candidate) error {
	if !s.live() || s.certificatePolicy == nil {
		return ErrUnavailable
	}
	_, err := s.inspectMaterial(c)
	return err
}

// Called only from the original service-child loop, never the control goroutine.
// The continuously owned writer saves and reads back before stop is admitted.
func (s *nativeStore) prepareOwnedRenewal(ctx context.Context, current *candidate, o *nativeChild) {
	if s.control == nil || o.preparation || !o.origin.IsZero() || o.reaped || o.sealed {
		return
	}
	end, requested := s.control.takeRenewal()
	if !requested {
		return
	}
	s.end = s.material.limit(end)
	if ctx.Err() != nil || !s.live() || !renewalCapacity(s.latest) || s.latest.current != current.id {
		s.control.renewalResult("refused")
		return
	}
	c, e := prepareRenewal(ctx, s, current)
	if e != nil {
		s.control.renewalResult("refused")
		if s.uncertain {
			s.control.renewalResult("failed")
			o.uncertain = true
			o.beginStop(time.Now(), time.Time{})
		}
		return
	}
	if ctx.Err() != nil || !s.live() {
		s.control.renewalResult("refused")
		return
	}
	// Preparation may take time. Observe the original child before admitting
	// intentional retirement; cache a consumed exit event for the normal wait.
	exited, pollErr := o.poll()
	if pollErr != nil {
		o.uncertain = true
		o.beginStop(time.Now(), time.Time{})
		s.control.renewalResult("failed")
		return
	}
	if exited {
		s.control.renewalResult("refused")
		return
	}
	s.renewal = c
	o.renewalStop = true
	s.control.renewalResult("prepared")
	o.beginStop(time.Now(), time.Time{})
}
func (s *nativeStore) completeRenewal(ctx context.Context, r record) error {
	if s.renewal == nil {
		return nil
	}
	c := s.renewal
	s.renewal = nil // sole consumption, no later fallback/retry
	if ctx.Err() != nil || !s.live() || s.process == nil || !s.process.reaped || !s.process.sealed || s.process.uncertain || s.process.queue == nil || s.process.queue.fd() >= 0 || s.control == nil || !s.control.renewalStart() {
		return ErrUnavailable
	}
	s.end = time.Now().Add(4 * time.Second)
	e := applyRenewal(ctx, s, r, c)
	if e != nil {
		s.control.renewalResult("failed")
	} else {
		s.control.renewalResult("applied")
	}
	return e
}

func (s *nativeStore) reserveReplacement(c *candidate) error {
	if c == nil || !s.live() {
		return ErrUnavailable
	}
	var st unix.Stat_t
	e := unix.Fstatat(s.generations.fd(), c.id, &st, unix.AT_SYMLINK_NOFOLLOW)
	if e == nil {
		prior, e := s.read(c.id)
		if e != nil || !sameCandidate(prior, c) {
			return ErrUnavailable
		}
		return nil
	}
	if e != unix.ENOENT {
		return ErrUnavailable
	}
	if s.generationRoom(c, maintenanceReserve) != nil {
		return ErrUnavailable
	}
	names, e := s.names(s.generations, maxGenerations+1)
	if e != nil && e != io.EOF || len(names) >= maxGenerations {
		return ErrUnavailable
	}
	return nil
}

func (s *nativeStore) generationRoom(next *candidate, reserve int64) error {
	names, e := s.names(s.generations, maxGenerations+1)
	if e != nil && e != io.EOF || len(names) > maxGenerations {
		return ErrUnavailable
	}
	used := reserve
	for _, id := range names {
		c, e := s.read(id)
		if e != nil {
			return e
		}
		for _, raw := range c.files {
			used += int64(len(raw))
		}
	}
	if next != nil {
		for _, raw := range next.files {
			used += int64(len(raw))
		}
	}
	if used > int64(maxGenerations*maxSnapshot) {
		return ErrUnavailable
	}
	return nil
}
