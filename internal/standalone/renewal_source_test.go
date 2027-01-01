//go:build vectivium_standalone_source

package standalone

import (
	"context"
	"encoding/pem"
	"strings"
	"testing"
	"time"
)

// Inert envelopes intercept crypto admission; these are not valid certificates,
// signing keys, native storage or proof of a successful credential operation.
type renewalMemory struct {
	*memoryBackend
	replacementCandidate, prepared      *candidate
	prepareErr, badRead, prepareOnServe bool
	readAction                          func()
	checkAction                         func(*candidate)
}

func renewalFixture(t *testing.T) *renewalMemory {
	m := &renewalMemory{memoryBackend: memory(t)}
	changed := materials()
	changed["public.pem"] = append(pem.EncodeToMemory(&pem.Block{Type: "CERTIFICATE", Bytes: []byte{3}}), pem.EncodeToMemory(&pem.Block{Type: "PRIVATE KEY", Bytes: []byte{4}})...)
	var e error
	m.replacementCandidate, e = prepare([]byte(modelInput), changed)
	if e != nil {
		t.Fatal(e)
	}
	m.items[m.next.id] = m.next
	return m
}
func (m *renewalMemory) replacement(context.Context, *candidate) (*candidate, error) {
	if e := m.hit("replacement"); e != nil || m.prepareErr {
		return nil, ErrUnavailable
	}
	return m.replacementCandidate, nil
}
func (m *renewalMemory) reserveReplacement(c *candidate) error {
	if e := m.hit("reserve-generation"); e != nil {
		return e
	}
	if prior := m.items[c.id]; prior != nil {
		if !sameCandidate(prior, c) {
			return ErrUnavailable
		}
		return nil
	}
	if len(m.items) >= maxGenerations {
		return ErrUnavailable
	}
	return nil
}
func (m *renewalMemory) read(id string) (*candidate, error) {
	c, e := m.memoryBackend.read(id)
	if m.badRead && id == m.replacementCandidate.id {
		return m.next, nil
	}
	if m.readAction != nil && id == m.replacementCandidate.id {
		m.readAction()
	}
	return c, e
}
func (m *renewalMemory) checkRenewal(c *candidate) error {
	if m.checkAction != nil {
		m.checkAction(c)
	}
	return m.hit("check-renewal")
}
func (m *renewalMemory) serve(ctx context.Context, c *candidate) (bool, error) {
	if m.prepareOnServe && c.id == m.next.id {
		if !renewalCapacity(m.r) {
			return true, ErrUnavailable
		}
		prepared, e := prepareRenewal(ctx, m, c)
		if e != nil {
			return true, e
		}
		m.prepared = prepared
		if e = m.hit("intentional-retirement"); e != nil {
			return false, e
		}
	}
	return m.memoryBackend.serve(ctx, c)
}
func (m *renewalMemory) completeRenewal(ctx context.Context, r record) error {
	if m.prepared == nil {
		return nil
	}
	if r != m.r || r.phase != stopped {
		return ErrUnavailable
	}
	c := m.prepared
	m.prepared = nil
	if e := m.hit("after-terminal-journal"); e != nil {
		return e
	}
	return applyRenewal(ctx, m, r, c)
}
func TestRenewalPreparationIsDurableBeforeRetirementAndSelection(t *testing.T) {
	m := renewalFixture(t)
	old := m.next
	prepared, e := prepareRenewal(context.Background(), m, old)
	if e != nil || !sameCandidate(prepared, m.replacementCandidate) {
		t.Fatal(e)
	}
	calls := strings.Join(m.calls, ",")
	if strings.Contains(calls, "serve:") || strings.Contains(calls, "append:") || strings.Contains(calls, "validate:") || !strings.HasSuffix(calls, "save,create:"+prepared.id+",read:"+prepared.id+",check-renewal") {
		t.Fatal("not durable-only preparation", calls)
	}
	for _, fault := range []string{"replacement", "save", "readback"} {
		x := renewalFixture(t)
		x.fail = fault
		x.badRead = fault == "readback"
		if _, e := prepareRenewal(context.Background(), x, x.next); e == nil {
			t.Fatal("ignored", fault)
		}
		if x.quarantined != (fault != "replacement") {
			t.Fatal("lost clean/unknown distinction", fault, x.calls)
		}
		if strings.Contains(strings.Join(x.calls, ","), "serve:") {
			t.Fatal("preparation stopped/started child", fault)
		}
	}
}

func TestRenewalRechecksHeldMaterialBeforeReturningPreparedCandidate(t *testing.T) {
	for _, fault := range []string{"", "check-renewal", "cancel-before-check", "cancel-during-check"} {
		m := renewalFixture(t)
		before := m.r
		ctx, cancel := context.WithCancel(context.Background())
		checked := false
		m.checkAction = func(c *candidate) {
			checked = true
			if c != m.items[m.replacementCandidate.id] || !sameCandidate(c, m.replacementCandidate) {
				t.Fatal("final check did not receive the held replacement")
			}
			if fault == "cancel-during-check" {
				cancel()
			}
		}
		if fault == "cancel-before-check" {
			m.readAction = cancel
		} else {
			m.fail = fault
		}
		got, err := prepareRenewal(ctx, m, m.next)
		cancel()
		if (err == nil) != (fault == "") || (got != nil) != (fault == "") || checked != (fault != "cancel-before-check") || m.quarantined || m.r != before || len(m.items) != 2 {
			t.Fatal("final validation changed selection or lost refusal", fault, err, m.calls)
		}
		want := "replacement,reserve-generation,save,create:" + m.replacementCandidate.id + ",read:" + m.replacementCandidate.id
		if fault != "cancel-before-check" {
			want += ",check-renewal"
		}
		if strings.Join(m.calls, ",") != want {
			t.Fatal("final validation must follow durable readback without service effects", fault, m.calls)
		}
	}
}
func TestRenewalActualLifecycleReservesAndPersistsOldTerminalBeforeApply(t *testing.T) {
	m := renewalFixture(t)
	m.prepareOnServe = true
	// A running generation is represented by the existing starting record.
	initial := record{seq: 7, phase: starting, current: m.next.id}
	if !renewalCapacity(initial) || renewalCapacity(record{seq: maxJournal - 6, phase: starting, current: m.next.id}) {
		t.Fatal("complete journal path not reserved")
	}
	m.r = record{seq: 3, phase: stopped, current: m.next.id}
	if e := operateLoaded(context.Background(), Start, m, m.r); e != nil {
		t.Fatal(e, m.calls)
	}
	if m.r.current != m.replacementCandidate.id || m.r.previous != m.next.id || m.r.phase != stopped {
		t.Fatal("wrong selected generation", m.r)
	}
	calls := strings.Join(m.calls, ",")
	save := strings.Index(calls, "create:"+m.replacementCandidate.id)
	retire := strings.Index(calls, "intentional-retirement")
	terminal := strings.Index(calls, "append:5")
	handoff := strings.Index(calls, "after-terminal-journal")
	if save < 0 || !(save < retire && retire < terminal && terminal < handoff) || strings.Contains(calls, "claim") {
		t.Fatal("out-of-order renewal", calls)
	}
	for _, fault := range []string{"intentional-retirement", "append:5", "after-terminal-journal", "validate:" + m.replacementCandidate.id} {
		x := renewalFixture(t)
		x.prepareOnServe = true
		x.fail = fault
		x.r = record{seq: 3, phase: stopped, current: x.next.id}
		if e := operateLoaded(context.Background(), Start, x, x.r); e == nil {
			t.Fatal("ignored", fault)
		}
		if strings.Contains(strings.Join(x.calls, ","), "serve:"+x.replacementCandidate.id) {
			t.Fatal("birth after failure", fault, x.calls)
		}
	}
}
func TestRenewalControlCannotEraseStopOrRenewDeadlines(t *testing.T) {
	ctx, cancel := context.WithCancel(context.Background())
	defer cancel()
	c := &controlState{phase: "owned-running", cancel: cancel}
	for _, raw := range []string{"VWCTL1 RENEW\n", "VWCTL1 RENEWAL\n"} {
		if got, e := readControl(strings.NewReader(raw)); e != nil || got != raw {
			t.Fatal("framing", e)
		}
	}
	if _, e := c.reply("VWCTL1 RENEW\n", 1, 0); e == nil {
		t.Fatal("unprivileged renewal")
	}
	if got, e := c.reply("VWCTL1 RENEW\n", 0, 0); e != nil || got != "VWCTL1 renewal-pending\n" || ctx.Err() != nil {
		t.Fatal("renew request stopped service", e)
	}
	end, ok := c.takeRenewal()
	if !ok || end.IsZero() || time.Until(end) > 120*time.Second {
		t.Fatal("lost original clock")
	}
	if _, ok := c.takeRenewal(); ok {
		t.Fatal("duplicated preparation")
	}
	if _, e := c.reply("VWCTL1 RENEW\n", 0, 0); e == nil || !c.renewalEnd.Equal(end) {
		t.Fatal("renewed preparation lease")
	}
	c.renewalResult("prepared")
	retired := time.Now().Add(time.Second)
	c.retiring(retired)
	if !c.renewalStart() || ctx.Err() != nil {
		t.Fatal("renewal canceled its original context")
	}
	c.set("owned-running")
	if got, e := c.reply("VWCTL1 RENEWAL\n", 0, 0); e != nil || got != "VWCTL1 renewal-applied\n" {
		t.Fatal(got, e)
	}
	for _, phase := range []string{"queued", "preparing", "prepared"} {
		xctx, xcancel := context.WithCancel(context.Background())
		x := &controlState{phase: "owned-running", cancel: xcancel, renewal: phase}
		_, _ = x.reply("VWCTL1 STOP\n", 0, 0)
		x.renewalResult("prepared")
		if x.renewalStart() || xctx.Err() == nil || !x.explicitStop || x.phase != "retiring" {
			t.Fatal("STOP reset", phase)
		}
		xcancel()
	}
	x := renewalFixture(t)
	x.r = record{seq: 5, phase: stopped, current: x.next.id}
	canceled, stop := context.WithCancel(context.Background())
	stop()
	if applyRenewal(canceled, x, x.r, x.replacementCandidate) == nil || len(x.calls) != 0 {
		t.Fatal("canceled handoff acted")
	}
}

func TestRenewalFullStoreRefusesBeforeSaveButCanReuseExactRetainedCandidate(t *testing.T) {
	m := renewalFixture(t)
	for i := 0; len(m.items) < maxGenerations; i++ {
		c := example(t, strings.Repeat("x", i+1)+".example.test")
		m.items[c.id] = c
	}
	if _, e := prepareRenewal(context.Background(), m, m.next); e == nil || m.quarantined {
		t.Fatal("known capacity became uncertainty")
	}
	if strings.Contains(strings.Join(m.calls, ","), "save") {
		t.Fatal("save attempted in full store")
	}
	for id := range m.items {
		if id != m.next.id {
			delete(m.items, id)
			break
		}
	}
	m.items[m.replacementCandidate.id] = m.replacementCandidate
	m.calls = nil
	if _, e := prepareRenewal(context.Background(), m, m.next); e != nil {
		t.Fatal("exact retained replacement not reusable", e)
	}
}

func TestExplicitStopDuringInternalRenewalRetirementCancelsWithoutExtending(t *testing.T) {
	ctx, cancel := context.WithCancel(context.Background())
	defer cancel()
	c := &controlState{phase: "owned-running", cancel: cancel, renewal: "prepared"}
	original := time.Now().Add(2 * time.Second)
	c.retiring(original)
	if _, e := c.reply("VWCTL1 STOP\n", 0, 0); e != nil || ctx.Err() == nil || !c.deadline().Equal(original) || c.renewalStart() {
		t.Fatal("STOP lost to renewal retirement", e)
	}
}

func TestControlStopAndBirthHaveOneAcceptanceOrder(t *testing.T) {
	ctx, cancel := context.WithCancel(context.Background())
	defer cancel()
	stopped := &controlState{phase: "starting", cancel: cancel}
	_, _ = stopped.reply("VWCTL1 STOP\n", 0, 0)
	if stopped.admitBirth(ctx) {
		stopped.finishBirth()
		t.Fatal("STOP won but birth admitted")
	}
	ctx2, cancel2 := context.WithCancel(context.Background())
	defer cancel2()
	starting := &controlState{phase: "starting", cancel: cancel2}
	if !starting.admitBirth(ctx2) {
		t.Fatal("birth could not admit")
	}
	attempted := make(chan struct{})
	accepted := make(chan struct{})
	go func() { close(attempted); _, _ = starting.reply("VWCTL1 STOP\n", 0, 0); close(accepted) }()
	<-attempted
	select {
	case <-accepted:
		t.Fatal("STOP accepted inside Start critical section")
	default:
	}
	if ctx2.Err() != nil {
		t.Fatal("STOP canceled before Start completed")
	}
	starting.finishBirth()
	select {
	case <-accepted:
	case <-time.After(time.Second):
		t.Fatal("STOP remained blocked after Start")
	}
	if ctx2.Err() == nil || !starting.explicitStop || starting.admitBirth(ctx2) {
		t.Fatal("STOP not final after admitted Start")
	}
}

func TestFinalBirthUsesCapturedCommandEndAndExpiryAfterAdmission(t *testing.T) {
	ctx := context.Background()
	future := time.Now().Add(time.Minute)
	if !birthCurrent(ctx, future, 0) || birthCurrent(ctx, time.Now().Add(-time.Second), 0) || birthCurrent(ctx, future, time.Now().Unix()-1) || birthCurrent(ctx, time.Time{}, 0) {
		t.Fatal("final birth clock ignored")
	}
	c := &controlState{phase: "starting", cancel: func() {}}
	c.Lock()
	admitted := make(chan bool, 1)
	go func() {
		if !c.admitBirth(ctx) {
			admitted <- false
			return
		}
		defer c.finishBirth()
		admitted <- birthCurrent(ctx, time.Now().Add(-time.Second), 0)
	}()
	c.Unlock()
	if <-admitted {
		t.Fatal("expired command admitted after control wait")
	}
}

type cancelOnReservation struct {
	*renewalMemory
	cancel context.CancelFunc
}

func (m *cancelOnReservation) reserveReplacement(c *candidate) error {
	err := m.renewalMemory.reserveReplacement(c)
	m.cancel()
	return err
}

func TestRenewalCancellationDuringReservationPreventsSave(t *testing.T) {
	ctx, cancel := context.WithCancel(context.Background())
	defer cancel()
	m := &cancelOnReservation{renewalFixture(t), cancel}
	if got, err := prepareRenewal(ctx, m, m.next); err == nil || got != nil ||
		m.quarantined || len(m.items) != 1 || strings.Join(m.calls, ",") != "replacement,reserve-generation" {
		t.Fatal("canceled reservation must leave the current generation alone", m.calls)
	}
}
