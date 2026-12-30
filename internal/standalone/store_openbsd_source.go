//go:build openbsd && vectivium_standalone_source

package standalone

import (
	"bytes"
	"context"
	"fmt"
	"io"
	"os"
	"sort"
	"sync"
	"time"

	"golang.org/x/sys/unix"
)

type held struct {
	file   *os.File
	closed bool
}

func (f *held) fd() int {
	if f == nil || f.file == nil || f.closed {
		return -1
	}
	return int(f.file.Fd())
}
func (f *held) close() error {
	if f.fd() < 0 {
		return ErrUnavailable
	}
	f.closed = true
	return f.file.Close()
}

type nativeStore struct {
	ctx                                               context.Context
	terminal                                          bool
	end                                               time.Time
	files                                             []*held
	root, state, lock, journal, generations, inputDir *held
	incidents                                         *held
	recovery                                          incidentLog
	latest                                            record
	uncertain                                         bool
	process                                           *nativeChild
	control                                           *controlState
	endpoint                                          *nativeControl
	audit                                             *auditLog
	maintenance                                       *nativeMaintenance
	renewal                                           *candidate
	certificatePolicy                                 *certificatePolicy
	certificateChecked                                bool
	certificatePolicyBytes, certificateRoots          []byte
	renewalCheck                                      time.Time
	activeExpiry                                      time.Time
	acme                                              *nativeACME
	initialACME                                       bool
	acmeOrigin                                        time.Time
	updatedExpected                                   string
	handoff                                           *nativeChild
	handoffDone                                       bool
	updateControlFinish                               context.CancelFunc
	updateControlJoined                               chan bool
	scheduleChecked                                   bool
	scheduled                                         *scheduledUpdate
}

var nativeConstruction struct {
	sync.Mutex
	attempted bool
	owner     *nativeStore
}

// runNativeSource is uncalled. RunSource cannot reach root/file/process effects.
func runNativeSource(ctx context.Context, action Action) (out error) {
	if ctx == nil || ctx.Err() != nil || action < Install || action > Recover {
		return ErrUnavailable
	}
	s, err := openNativeStore(ctx, action == Install)
	if err != nil {
		return ErrUnavailable
	}
	defer func() {
		if s.close() != nil {
			out = ErrUnavailable
		}
	}()
	return operate(ctx, action, s)
}
func (s *nativeStore) live() bool {
	return !s.uncertain && s.ctx != nil && (s.ctx.Err() == nil || s.terminal) && time.Now().Before(s.end)
}
func (s *nativeStore) quarantine() { s.uncertain = true }
func (s *nativeStore) hold(fd int, name string) (*held, error) {
	f := &held{file: os.NewFile(uintptr(fd), name)}
	s.files = append(s.files, f)
	flags, e := unix.FcntlInt(uintptr(fd), unix.F_GETFD, 0)
	if fd < 3 || f.file == nil || e != nil || flags&unix.FD_CLOEXEC == 0 {
		s.quarantine()
		return f, ErrUnavailable
	}
	return f, nil
}
func (s *nativeStore) stat(f *held) (unix.Stat_t, error) {
	var st unix.Stat_t
	if !s.live() || f.fd() < 0 {
		return st, ErrUnavailable
	}
	err := unix.Fstat(f.fd(), &st)
	return st, err
}
func protection(st unix.Stat_t, dir bool, perm uint32) bool {
	kind := uint32(unix.S_IFREG)
	if dir {
		kind = unix.S_IFDIR
	}
	return st.Ino != 0 && st.Uid == 0 && st.Gid == 0 && st.Mode == kind|perm && (dir || st.Nlink == 1) && st.Size >= 0
}
func (s *nativeStore) name(parent, f *held, name string, before unix.Stat_t) bool {
	if !s.live() {
		return false
	}
	var named unix.Stat_t
	after, e := s.stat(f)
	return e == nil && unix.Fstatat(parent.fd(), name, &named, unix.AT_SYMLINK_NOFOLLOW) == nil && sameStat(before, after) && sameStat(before, named)
}
func sameStat(a, b unix.Stat_t) bool {
	return a.Dev == b.Dev && a.Ino == b.Ino && a.Mode == b.Mode && a.Uid == b.Uid && a.Gid == b.Gid && a.Nlink == b.Nlink && a.Size == b.Size && a.Mtim == b.Mtim && a.Ctim == b.Ctim
}
func (s *nativeStore) local(f *held, writing bool) bool {
	var fs unix.Statfs_t
	return s.live() && unix.Fstatfs(f.fd(), &fs) == nil && string(bytes.TrimRight(fs.F_fstypename[:], "\x00")) == "ffs" && (!writing || fs.F_flags&unix.MNT_RDONLY == 0)
}
func (s *nativeStore) open(parent *held, name string, dir bool, perm uint32) (*held, error) {
	if !s.live() || parent.fd() < 0 {
		return nil, ErrUnavailable
	}
	var before unix.Stat_t
	if unix.Fstatat(parent.fd(), name, &before, unix.AT_SYMLINK_NOFOLLOW) != nil || !protection(before, dir, perm) {
		return nil, ErrUnavailable
	}
	flags := unix.O_RDONLY | unix.O_NOFOLLOW | unix.O_CLOEXEC | unix.O_NONBLOCK
	if dir {
		flags |= unix.O_DIRECTORY
	}
	fd, e := unix.Openat(parent.fd(), name, flags, 0)
	if e != nil {
		return nil, ErrUnavailable
	}
	f, e := s.hold(fd, name)
	if e != nil {
		return f, e
	}
	if !s.local(f, false) || !s.name(parent, f, name, before) {
		return f, ErrUnavailable
	}
	return f, nil
}
func (s *nativeStore) mkdir(parent *held, name string) (*held, error) {
	if !s.local(parent, true) || unix.Mkdirat(parent.fd(), name, 0700) != nil {
		return nil, ErrUnavailable
	}
	if unix.Fsync(parent.fd()) != nil {
		s.quarantine()
		return nil, ErrUnavailable
	}
	return s.open(parent, name, true, 0700)
}
func openNativeStore(ctx context.Context, install bool) (s *nativeStore, err error) {
	return openNativeStoreUntil(ctx, install, time.Now().Add(4*time.Second), false)
}

func openNativeStoreUntil(ctx context.Context, install bool, end time.Time, waitLock bool) (s *nativeStore, err error) {
	nativeConstruction.Lock()
	defer nativeConstruction.Unlock()
	if nativeConstruction.attempted {
		return nil, ErrUnavailable
	}
	nativeConstruction.attempted = true
	s = &nativeStore{ctx: ctx, end: end}
	nativeConstruction.owner = s
	complete := false
	defer func() {
		if !complete {
			s.close()
			err = ErrUnavailable
		}
	}()
	if ctx == nil || ctx.Err() != nil || os.Getuid() != 0 || os.Geteuid() != 0 || os.Getgid() != 0 || os.Getegid() != 0 {
		return s, ErrUnavailable
	}
	for fd := 0; fd < 3; fd++ {
		if _, e := unix.FcntlInt(uintptr(fd), unix.F_GETFD, 0); e != nil {
			return s, ErrUnavailable
		}
	}
	fd, e := unix.Open("/", unix.O_RDONLY|unix.O_DIRECTORY|unix.O_NOFOLLOW|unix.O_CLOEXEC, 0)
	if e != nil {
		return s, e
	}
	s.root, e = s.hold(fd, "/")
	if e != nil {
		return s, e
	}
	st, e := s.stat(s.root)
	if e != nil || !protection(st, true, 0755) || !s.local(s.root, false) {
		return s, ErrUnavailable
	}
	etc, e := s.open(s.root, "etc", true, 0755)
	if e != nil {
		return s, e
	}
	protected := func(parent *held, name string) (*held, error) {
		if install {
			return s.directory(parent, name)
		}
		return s.open(parent, name, true, 0700)
	}
	etc, e = protected(etc, "vectivium")
	if e != nil {
		return s, e
	}
	etc, e = protected(etc, "standalone")
	if e != nil {
		return s, e
	}
	s.inputDir, e = protected(etc, "input")
	if e != nil {
		return s, e
	}
	if install {
		if _, e = s.directory(etc, "maintenance"); e != nil {
			return s, e
		}
	}
	parent := s.root
	for _, v := range []struct {
		name string
		perm uint32
	}{{"var", 0755}, {"db", 0755}, {"vectivium", 0700}} {
		if install && v.name == "vectivium" {
			parent, e = protected(parent, v.name)
		} else {
			parent, e = s.open(parent, v.name, true, v.perm)
		}
		if e != nil {
			return s, e
		}
	}
	if install {
		maintenance, e := s.directory(parent, "maintenance")
		if e != nil {
			return s, e
		}
		incoming, e := s.directory(maintenance, "incoming")
		if e != nil {
			return s, e
		}
		for _, name := range []string{"certificates", "updates"} {
			if _, e = s.directory(incoming, name); e != nil {
				return s, e
			}
		}
		if _, e = s.directory(maintenance, "history"); e != nil {
			return s, e
		}
		if _, e = s.directory(maintenance, "certificate-attempts"); e != nil {
			return s, e
		}
		s.state, e = s.mkdir(parent, "standalone")
		if e != nil {
			return s, e
		}
		if _, e = s.writeNew(s.state, "writer.lock", nil); e != nil {
			return s, e
		}
		s.journal, e = s.mkdir(s.state, "journal")
		if e != nil {
			return s, e
		}
		s.generations, e = s.mkdir(s.state, "generations")
		if e != nil {
			return s, e
		}
		s.incidents, e = s.mkdir(s.state, "incidents")
		if e != nil {
			return s, e
		}
	} else {
		s.state, e = s.open(parent, "standalone", true, 0700)
		if e != nil {
			return s, e
		}
		s.journal, e = s.open(s.state, "journal", true, 0700)
		if e != nil {
			return s, e
		}
		s.generations, e = s.open(s.state, "generations", true, 0700)
		if e != nil {
			return s, e
		}
		s.incidents, e = s.open(s.state, "incidents", true, 0700)
		if e != nil {
			return s, e
		}
	}
	s.lock, e = s.open(s.state, "writer.lock", false, 0600)
	if e != nil {
		return s, e
	}
	st, e = s.stat(s.lock)
	if e != nil || st.Size != 0 {
		return s, ErrUnavailable
	}
	for {
		e = unix.Flock(s.lock.fd(), unix.LOCK_EX|unix.LOCK_NB)
		if e == nil {
			break
		}
		if !waitLock || e != unix.EWOULDBLOCK && e != unix.EAGAIN || !s.live() {
			return s, ErrUnavailable
		}
		time.Sleep(time.Millisecond)
	}
	if !s.name(s.state, s.lock, "writer.lock", st) {
		return s, ErrUnavailable
	}
	if install {
		r := record{seq: 1, phase: idle}
		raw, _ := encode(r)
		if _, e = s.writeNew(s.journal, fmt.Sprintf("%016x", r.seq), raw); e != nil {
			return s, e
		}
	}
	complete = true
	return s, nil
}
func (s *nativeStore) readFile(parent *held, name string, limit int) ([]byte, error) {
	return s.readMode(parent, name, limit, 0600)
}
func (s *nativeStore) readMode(parent *held, name string, limit int, mode uint32) ([]byte, error) {
	f, e := s.open(parent, name, false, mode)
	if e != nil {
		return nil, e
	}
	st, e := s.stat(f)
	if e != nil || st.Size < 1 || st.Size > int64(limit) {
		return nil, ErrUnavailable
	}
	raw := make([]byte, int(st.Size))
	n, re := f.file.ReadAt(raw, 0)
	var tail [1]byte
	tn, te := f.file.ReadAt(tail[:], st.Size)
	good := n == len(raw) && re == nil && tn == 0 && te == io.EOF && s.name(parent, f, name, st)
	if f.close() != nil {
		s.quarantine()
		return nil, ErrUnavailable
	}
	if !good {
		return nil, ErrUnavailable
	}
	return raw, nil
}

// A fresh directory stream is required for repeated same-owner inventory.
// Reusing an earlier EOF offset is not evidence of an empty namespace.
func (s *nativeStore) names(directory *held, limit int) ([]string, error) {
	return s.namesMode(directory, limit, 0700)
}
func (s *nativeStore) namesMode(directory *held, limit int, mode uint32) ([]string, error) {
	d, e := s.open(directory, ".", true, mode)
	if e != nil {
		return nil, e
	}
	names, e := d.file.Readdirnames(limit)
	if d.close() != nil {
		s.quarantine()
		return nil, ErrUnavailable
	}
	return names, e
}
func (s *nativeStore) writeNew(parent *held, name string, raw []byte) (*held, error) {
	if !s.local(parent, true) || len(raw) > maxSnapshot {
		return nil, ErrUnavailable
	}
	fd, e := unix.Openat(parent.fd(), name, unix.O_RDWR|unix.O_CREAT|unix.O_EXCL|unix.O_NOFOLLOW|unix.O_CLOEXEC|unix.O_NONBLOCK, 0600)
	if e != nil {
		return nil, ErrUnavailable
	}
	f, e := s.hold(fd, name)
	if e != nil {
		return f, e
	}
	st, e := s.stat(f)
	if e != nil || !protection(st, false, 0600) || st.Size != 0 || !s.local(f, true) || !s.name(parent, f, name, st) {
		s.quarantine()
		return f, ErrUnavailable
	}
	err := writeImmutable(f.file, raw, func() error {
		after, e := s.stat(f)
		if e != nil || after.Dev != st.Dev || after.Ino != st.Ino || !protection(after, false, 0600) || after.Size != int64(len(raw)) || !s.name(parent, f, name, after) {
			return ErrUnavailable
		}
		return nil
	}, func() error {
		if !s.live() {
			return ErrUnavailable
		}
		return unix.Fsync(parent.fd())
	})
	f.closed = true // writeImmutable consumed its one Close, even on uncertainty
	if err != nil {
		s.quarantine()
		return f, ErrUnavailable
	}
	return f, nil
}
func (s *nativeStore) load() (record, error) {
	if s.maintenanceSettled() != nil {
		return record{}, ErrUnavailable
	}
	stateNames, se := s.names(s.state, 5)
	if se != nil && se != io.EOF || len(stateNames) != 4 {
		return record{}, ErrUnavailable
	}
	sort.Strings(stateNames)
	if fmt.Sprint(stateNames) != "[generations incidents journal writer.lock]" {
		return record{}, ErrUnavailable
	}
	gen, e := s.names(s.generations, maxGenerations+1)
	if e != nil && e != io.EOF || len(gen) > maxGenerations {
		return record{}, ErrUnavailable
	}
	for _, id := range gen {
		if !identifier(id) {
			return record{}, ErrUnavailable
		}
		if _, e = s.read(id); e != nil {
			return record{}, e
		}
	}
	present := make(map[string]bool, len(gen))
	for _, id := range gen {
		present[id] = true
	}
	var history incidentLog
	incidents, e := s.names(s.incidents, maxGenerations+1)
	if e != nil && e != io.EOF || len(incidents) > maxGenerations {
		return record{}, ErrUnavailable
	}
	sort.Strings(incidents)
	for _, id := range incidents {
		if !identifier(id) || !present[id] {
			return record{}, ErrUnavailable
		}
		raw, e := s.readFile(s.incidents, id, 70)
		if e != nil || history.legacy(id, raw) != nil {
			return record{}, ErrUnavailable
		}
	}
	names, e := s.names(s.journal, maxJournal+1)
	if e != nil && e != io.EOF || len(names) < 1 || len(names) > maxJournal {
		return record{}, ErrUnavailable
	}
	sort.Strings(names)
	var prior record
	for i, name := range names {
		if name != fmt.Sprintf("%016x", i+1) {
			return record{}, ErrUnavailable
		}
		raw, e := s.readFile(s.journal, name, recordSize)
		if e != nil {
			return record{}, e
		}
		r, e := history.replay(prior, raw)
		if e != nil || r.seq != uint64(i+1) || (r.current != "" && !present[r.current]) {
			return record{}, ErrUnavailable
		}
		prior = r
	}
	for _, id := range []string{prior.current, prior.previous, prior.staged} {
		if id != "" && !present[id] {
			return record{}, ErrUnavailable
		}
	}
	s.recovery = history
	s.latest = prior
	return prior, nil
}
func (s *nativeStore) append(r record) error {
	if s.ctx != nil && s.ctx.Err() != nil {
		// A known original wait or known pre-birth validation rejection may
		// finish its durable outcome after cancellation. Never new admission.
		if s.uncertain || s.process != nil && !s.process.reaped || !(s.latest.phase == validating && r.phase == rejected || s.latest.phase == starting && (r.phase == stopped || r.phase == failed)) {
			return ErrUnavailable
		}
		s.terminal = true
		defer func() { s.terminal = false }()
	}
	if !s.live() || !transition(s.latest, r) {
		return ErrUnavailable
	}
	raw, e := encode(r)
	if e != nil {
		return e
	}
	if _, e = s.writeNew(s.journal, fmt.Sprintf("%016x", r.seq), raw); e != nil {
		return e
	}
	s.latest = r
	if r.phase == commissioned && s.audit != nil {
		_ = s.audit.emit(auditCommissioned)
	}
	return nil
}
func (s *nativeStore) input() (*candidate, error) {
	model, e := s.readFile(s.inputDir, "model.json", 65536)
	if e != nil {
		return nil, e
	}
	p, e := planForInput(model)
	if e != nil {
		return nil, e
	}
	material := make(map[string][]byte, len(p))
	inputNames, e := s.names(s.inputDir, 35)
	want := len(p) + 1
	if s.initialACME {
		want--
	}
	if e != nil && e != io.EOF || len(inputNames) != want {
		return nil, ErrUnavailable
	}
	allowed := map[string]bool{"model.json": true}
	for _, name := range p {
		allowed[name] = true
	}
	for _, name := range inputNames {
		if !allowed[name] || s.initialACME && name == "public.pem" {
			return nil, ErrUnavailable
		}
	}
	for _, name := range p {
		if s.initialACME && name == "public.pem" {
			continue
		}
		limit := 32768
		if name == "public.pem" {
			limit = 81920
		}
		material[name], e = s.readFile(s.inputDir, name, limit)
		if e != nil {
			return nil, e
		}
	}
	if s.initialACME {
		end, e := initialAcquisitionEnd(s.acmeOrigin, time.Now())
		if e != nil || !s.live() {
			return nil, ErrUnavailable
		}
		s.end = end // only the actual input/producer path may enter acquisition
		material["public.pem"], e = produceACME(s.ctx, s, s.certificatePolicy, model)
		if e != nil {
			return nil, e
		}
		s.initialACME = false
		// Acquisition is terminal before this distinct ordinary startup clock.
		// Crypto, immutable staging, validation, enable/readback and birth share it.
		s.end = time.Now().Add(4 * time.Second)
	}
	return prepare(model, material)
}
func (s *nativeStore) save(c *candidate) error {
	if c == nil || !identifier(c.id) || !s.live() {
		return ErrUnavailable
	}
	var existing unix.Stat_t
	err := unix.Fstatat(s.generations.fd(), c.id, &existing, unix.AT_SYMLINK_NOFOLLOW)
	if err == nil {
		// Re-read every protected file and its exact closure before reuse.
		// Never rewrite/repair an existing directory or trust its name as proof.
		prior, e := s.read(c.id)
		if e != nil || !sameCandidate(prior, c) {
			return ErrUnavailable
		}
		return nil
	}
	if err != unix.ENOENT {
		return ErrUnavailable
	}
	if s.generationRoom(c, maintenanceReserve) != nil {
		return ErrUnavailable
	}
	// A fresh directory stream avoids trusting an earlier inventory offset.
	d, e := s.open(s.state, "generations", true, 0700)
	if e != nil {
		return e
	}
	names, e := d.file.Readdirnames(maxGenerations + 1)
	if e != nil && e != io.EOF || len(names) >= maxGenerations {
		return ErrUnavailable
	}
	gen, e := s.mkdir(s.generations, c.id)
	if e != nil {
		return e
	}
	keys := make([]string, 0, len(c.files))
	for k := range c.files {
		keys = append(keys, k)
	}
	sort.Strings(keys)
	for _, name := range keys {
		if _, e = s.writeNew(gen, name, c.files[name]); e != nil {
			return e
		}
	}
	if !s.live() || unix.Fsync(gen.fd()) != nil || unix.Fsync(s.generations.fd()) != nil {
		s.quarantine()
		return ErrUnavailable
	}
	if gen.close() != nil || d.close() != nil {
		s.quarantine()
		return ErrUnavailable
	}
	return nil
}
func (s *nativeStore) read(id string) (*candidate, error) {
	if !identifier(id) {
		return nil, ErrUnavailable
	}
	gen, e := s.open(s.generations, id, true, 0700)
	if e != nil {
		return nil, e
	}
	model, e := s.readFile(gen, "model.json", 65536)
	if e != nil {
		return nil, e
	}
	names, e := planForInput(model)
	if e != nil {
		return nil, e
	}
	material := make(map[string][]byte, len(names))
	for _, name := range names {
		limit := 32768
		if name == "public.pem" {
			limit = 81920
		}
		material[name], e = s.readFile(gen, name, limit)
		if e != nil {
			return nil, e
		}
	}
	c, e := prepare(model, material)
	if e != nil || c.id != id {
		return nil, ErrUnavailable
	}
	cfg, e := s.readFile(gen, "frontend.cfg", 1048576)
	if e != nil || !bytes.Equal(cfg, c.files["frontend.cfg"]) {
		return nil, ErrUnavailable
	}
	entries, e := gen.file.Readdirnames(36)
	if e != nil && e != io.EOF || len(entries) != len(c.files) {
		return nil, ErrUnavailable
	}
	for _, name := range entries {
		if _, ok := c.files[name]; !ok {
			return nil, ErrUnavailable
		}
	}
	if gen.close() != nil {
		s.quarantine()
		return nil, ErrUnavailable
	}
	return c, nil
}
func (s *nativeStore) config(c *candidate) (*held, error) {
	verified, e := s.read(c.id)
	if e != nil || verified.id != c.id {
		return nil, ErrUnavailable
	}
	gen, e := s.open(s.generations, c.id, true, 0700)
	if e != nil {
		return nil, e
	}
	f, e := s.open(gen, "frontend.cfg", false, 0600)
	if e != nil {
		return nil, e
	}
	st, e := s.stat(f)
	want := c.files["frontend.cfg"]
	if e != nil || st.Size != int64(len(want)) {
		return nil, ErrUnavailable
	}
	got := make([]byte, len(want))
	n, re := f.file.ReadAt(got, 0)
	var tail [1]byte
	tn, te := f.file.ReadAt(tail[:], int64(len(got)))
	if re != nil || n != len(got) || tn != 0 || te != io.EOF || !bytes.Equal(got, want) || !s.name(gen, f, "frontend.cfg", st) {
		return nil, ErrUnavailable
	}
	return f, nil
}
func (s *nativeStore) close() error {
	if s.uncertain || s.process != nil && !s.process.reaped || s.acme != nil && !s.acme.terminal() || s.handoff != nil && !s.handoffDone && !s.handoff.reaped {
		return ErrUnavailable
	}
	for i := len(s.files) - 1; i >= 0; i-- {
		f := s.files[i]
		if f.closed {
			continue
		}
		if !time.Now().Before(s.end) {
			s.quarantine()
			return ErrUnavailable
		}
		if f.close() != nil {
			s.quarantine()
			return ErrUnavailable
		}
	}
	return nil
}
