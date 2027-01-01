//go:build vectivium_standalone_source

package standalone

import (
	"context"
	"encoding/json"
	"strings"
	"testing"
	"time"
)

func TestScheduleCannotChangeExplicitSelectionOrRenewItsOperation(t *testing.T) {
	raw, pinRaw, key := releaseInputs(t)
	var pin updatePin
	if json.Unmarshal(pinRaw, &pin) != nil {
		t.Fatal("fixture")
	}
	now := time.Unix(1700000000, 0)
	for _, after := range []int64{0, now.Unix(), now.Unix() + 60, -1, 1800000000} {
		pin.InstallAfter = after
		policy, _ := json.Marshal(pin)
		_, e := parseRelease(raw, policy, key, "amd64", 1, now)
		if (e == nil) != (after >= 0 && after < 1800000000) {
			t.Fatal("schedule/expiry", after, e)
		}
		if after > 0 && after < 1800000000 && releaseStillSelected(&releaseManifest{Sequence: 2, Expires: 1800000000}, pinRaw, policy, raw, key, now) {
			t.Fatal("changed timing silently replaced frozen policy")
		}
	}
	u := &scheduledUpdate{after: now.Add(time.Minute)}
	if u.take(now) || u.considered || !u.take(u.after) || !u.end.Equal(u.after.Add(120*time.Second)) {
		t.Fatal("wrong original clock", u)
	}
	end := u.end
	if u.take(now.Add(time.Hour)) || !u.end.Equal(end) {
		t.Fatal("second attempt/renewed operation")
	}
	if (*scheduledUpdate)(nil).take(now) {
		t.Fatal("absent schedule enabled")
	}
}

func TestScheduledRetirementCannotEraseStopOrActiveRenewal(t *testing.T) {
	for _, renewal := range []string{"queued", "preparing", "prepared", "applying", "failed"} {
		c := &controlState{phase: "owned-running", renewal: renewal}
		if c.admitScheduledUpdate(context.Background(), time.Now().Add(time.Second)) || c.stopping {
			t.Fatal("interfered with certificate maintenance", renewal)
		}
	}
	ctx, cancel := context.WithCancel(context.Background())
	defer cancel()
	c := &controlState{phase: "owned-running", cancel: cancel}
	end := time.Now().Add(time.Second)
	if !c.admitScheduledUpdate(ctx, end) || !c.deadline().Equal(end) || ctx.Err() != nil {
		t.Fatal("internal retirement canceled owner")
	}
	if _, e := c.reply("VWCTL1 STOP\n", 0, 0); e != nil || ctx.Err() == nil || !c.deadline().Equal(end) || c.startScheduledUpdate(ctx) {
		t.Fatal("lost accepted STOP", e)
	}
	if c.admitScheduledUpdate(context.Background(), time.Now().Add(time.Hour)) {
		t.Fatal("rearmed stopped schedule")
	}
	for _, phase := range []string{"owned-running", "failed", "stopped", "starting"} {
		x := &controlState{phase: phase, stopping: true, end: time.Now().Add(time.Second)}
		if x.startScheduledUpdate(context.Background()) {
			t.Fatal("wrong transition", phase)
		}
	}
	x := &controlState{phase: "retiring", stopping: true, end: time.Now().Add(-time.Second)}
	if x.startScheduledUpdate(context.Background()) {
		t.Fatal("expired retirement renewed")
	}
	x.end = time.Now().Add(time.Second)
	if !x.startScheduledUpdate(context.Background()) || x.stopping || !x.end.IsZero() || x.phase != "starting" {
		t.Fatal("known terminal transition refused")
	}
}

func TestSettledScheduleNeedsCompletedExactPolicyAndCurrentKey(t *testing.T) {
	raw, policy, key := releaseInputs(t)
	intent := []byte(digest(raw) + "\n")
	retained := []byte(digest(policy) + "\n")
	if !settledScheduledPin(policy, key, intent, retained) {
		t.Fatal("unchanged completed pin was not recognized")
	}
	for _, field := range []string{"floor", "key", "time", "manifest"} {
		var pin updatePin
		_ = json.Unmarshal(policy, &pin)
		switch field {
		case "floor":
			pin.MinimumSequence = 3
		case "key":
			pin.ReleaseKeySHA256 = digest([]byte("different"))
		case "time":
			pin.InstallAfter = 1900000000
		case "manifest":
			pin.ManifestSHA256 = digest([]byte("different"))
		}
		changed, _ := json.Marshal(pin)
		if settledScheduledPin(changed, key, intent, retained) {
			t.Fatal("manifest equality hid changed pin", field)
		}
	}
	if settledScheduledPin(policy, []byte("different"), intent, retained) || settledScheduledPin(policy, key, intent, []byte("partial")) {
		t.Fatal("changed key/incomplete retained policy admitted")
	}
}

type scheduleMemory struct {
	*updateResumeMemory
	known bool
}

func (m *scheduleMemory) serve(context.Context, *candidate) (bool, error) {
	if e := m.hit("original-retirement"); e != nil {
		return m.known, e
	}
	return m.known, errScheduledUpdate
}

func TestActualCoordinatorPersistsOriginalTerminalBeforeScheduledUpdate(t *testing.T) {
	for _, fault := range []string{"", "original-retirement", "append:5", "unknown-retirement", "package-install", "stop-during-drain"} {
		m := &scheduleMemory{updateResumeMemory: &updateResumeMemory{updateMemory: &updateMemory{memoryBackend: memory(t)}}, known: fault != "unknown-retirement"}
		m.r = record{seq: 1, phase: stopped, current: m.next.id}
		m.items[m.next.id] = m.next
		m.fail = fault
		ctx, cancel := context.WithCancel(context.Background())
		if fault == "stop-during-drain" {
			m.cancelOnRetire = cancel
		}
		e := operateLoaded(ctx, Start, m, m.r)
		if e == errScheduledUpdate {
			if m.r.phase != stopped {
				t.Fatal("scheduled update hid terminal journal", m.r)
			}
			e = updateResumeLoaded(ctx, m, m.r)
		}
		cancel()
		if (e == nil) != (fault == "") {
			t.Fatal(fault, e, m.calls)
		}
		calls := strings.Join(m.calls, ",")
		terminal, install := strings.Index(calls, "append:5"), strings.Index(calls, "package-install")
		if install >= 0 && (terminal < 0 || terminal >= install) {
			t.Fatal("package effects before original terminal", fault, calls)
		}
		if strings.Contains(calls, "claim") || strings.Count(calls, "new-authenticated-owner") > 1 || fault != "" && strings.Contains(calls, "new-authenticated-owner") {
			t.Fatal("retry/recovery/handoff after failure", fault, calls)
		}
	}
}

func TestScheduledStopReservesCompleteFreshOwnerJournalPath(t *testing.T) {
	m := memory(t)
	r := record{seq: maxJournal - 5, phase: starting, current: m.next.id}
	if !scheduledUpdateCapacity(r) {
		t.Fatal("exact full-path boundary refused")
	}
	for seq := maxJournal - 4; seq <= maxJournal; seq++ {
		r.seq = uint64(seq)
		if scheduledUpdateCapacity(r) {
			t.Fatal("stop admitted without fresh-owner journal room", seq)
		}
	}
	r.seq, r.phase = maxJournal-5, stopped
	if scheduledUpdateCapacity(r) {
		t.Fatal("non-running record treated as active owner")
	}
}
