//go:build vectivium_standalone_source

package standalone

import (
	"context"
	"strings"
	"testing"
	"time"
)

type updateResumeMemory struct {
	*updateMemory
	cancelOnRetire context.CancelFunc
}

func (m *updateResumeMemory) retireUpdateControl(context.Context) error {
	e := m.hit("drain-old-control")
	if m.cancelOnRetire != nil {
		m.cancelOnRetire() // actual admitted STOP lifetime, not a new context
	}
	return e
}
func (m *updateResumeMemory) handoffUpdatedOwner(context.Context) error {
	return m.hit("new-authenticated-owner")
}

func TestUpdateCompletionAndOldControlDrainPrecedeSoleNewOwnerAttempt(t *testing.T) {
	for _, fail := range []string{"", "release-auth", "update-intent", "package-install", "installed-readback", "update-complete", "drain-old-control", "new-authenticated-owner", "stop-during-drain"} {
		m := &updateResumeMemory{updateMemory: &updateMemory{memoryBackend: memory(t)}}
		m.r = record{seq: 5, phase: stopped, current: m.next.id}
		ctx, cancel := context.WithCancel(context.Background())
		if fail == "stop-during-drain" {
			m.cancelOnRetire = cancel
		} else {
			m.fail = fail
		}
		e := updateResumeLoaded(ctx, m, m.r)
		cancel()
		if (e == nil) != (fail == "") {
			t.Fatal(fail, e, m.calls)
		}
		joined := strings.Join(m.calls, ",")
		if strings.Count(joined, "drain-old-control") != 1 || strings.Count(joined, "new-authenticated-owner") > 1 {
			t.Fatal("missing drain or repeated birth", fail, m.calls)
		}
		if fail != "" && fail != "new-authenticated-owner" && strings.Contains(joined, "new-authenticated-owner") {
			t.Fatal("handoff after failure/STOP", fail, m.calls)
		}
		if fail == "" && !strings.HasSuffix(joined, "update-complete,drain-old-control,new-authenticated-owner") {
			t.Fatal("handoff order", m.calls)
		}
	}
}

func TestUpdatedOwnerMetadataCannotSubstituteOldOrChangedRelease(t *testing.T) {
	raw, pin, key := releaseInputs(t)
	now := time.Unix(1700000000, 0)
	retained := []byte(digest(pin) + "\n")
	if _, e := parseUpdatedSelection(raw, pin, key, retained, digest(raw), "amd64", 2, now); e != nil {
		t.Fatal(e)
	}
	// Metadata success is not signify/installed-image authentication. These
	// inputs are inert; native authentication remains a separate mandatory call.
	for _, change := range []string{"expected", "pin", "key", "sequence", "architecture", "expiry"} {
		want, selected, releaseKey := digest(raw), pin, key
		seq, arch, at := uint64(2), "amd64", now
		switch change {
		case "expected":
			want = strings.Repeat("0", 64)
		case "pin":
			selected = append(append([]byte(nil), pin...), ' ')
		case "key":
			releaseKey = []byte("changed")
		case "sequence":
			seq = 3
		case "architecture":
			arch = "arm64"
		case "expiry":
			at = time.Unix(1800000000, 0)
		}
		if _, e := parseUpdatedSelection(raw, selected, releaseKey, retained, want, arch, seq, at); e == nil {
			t.Fatal("accepted changed selection", change)
		}
	}
	if RunUpdatedSource(context.Background(), digest(raw)) != ErrUnavailable {
		t.Fatal("updated source entry became operational")
	}
}

func TestHandoffPreparationCannotRenewOriginalWindowOrSpendRetirement(t *testing.T) {
	now := time.Now()
	operationEnd := now.Add(120 * time.Second)
	end, e := updateHandoffDeadline(operationEnd, now)
	if e != nil || !end.Equal(now.Add(4*time.Second)) || !end.Add(4*time.Second).Before(operationEnd) {
		t.Fatal(end, e)
	}
	for _, remaining := range []time.Duration{0, time.Second, 8 * time.Second} {
		if _, e := updateHandoffDeadline(now.Add(remaining), now); e == nil {
			t.Fatal("missing retirement reserve", remaining)
		}
	}
	// The actual Start and ACK admission use this same frozen deadline, rather
	// than asking for another window after descriptor/control preparation.
	if birthCurrent(context.Background(), time.Now().Add(-time.Millisecond), 0) {
		t.Fatal("late prepared handoff admitted")
	}
}

func TestUpdateResumeReservesFreshOwnerJournalBeforePackageWork(t *testing.T) {
	for _, free := range []uint64{0, 3, 4} {
		m := &updateResumeMemory{updateMemory: &updateMemory{memoryBackend: memory(t)}}
		m.r = record{seq: maxJournal - free, phase: stopped, current: m.next.id}
		err := updateResumeLoaded(context.Background(), m, m.r)
		if free == 4 {
			if err != nil || !strings.HasSuffix(strings.Join(m.calls, ","), "drain-old-control,new-authenticated-owner") {
				t.Fatal("exact fit should admit handoff", err, m.calls)
			}
		} else if err == nil || m.quarantined || strings.Join(m.calls, ",") != "drain-old-control" {
			t.Fatal("insufficient journal must only drain control", free, m.calls)
		}
	}
}
