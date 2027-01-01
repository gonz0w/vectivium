//go:build vectivium_standalone_source

package standalone

import (
	"context"
	"fmt"
	"strings"
	"testing"
)

type commissioningMemory struct {
	*memoryBackend
	enableKnown, readbackKnown bool
	enableAction               func()
}

func (m *commissioningMemory) selected() record { return m.r }
func (m *commissioningMemory) enable(ctx context.Context) (bool, error) {
	if ctx == nil {
		panic("lost context")
	}
	e := m.hit("enable")
	if m.enableAction != nil {
		m.enableAction()
	}
	return m.enableKnown, e
}
func (m *commissioningMemory) enabled(ctx context.Context) (bool, error) {
	if ctx == nil {
		panic("lost context")
	}
	return m.readbackKnown, m.hit("enabled-readback")
}
func commissionMemory(t *testing.T) *commissioningMemory {
	return &commissioningMemory{memoryBackend: memory(t), enableKnown: true, readbackKnown: true}
}

func TestCommissionActualStageThenEnableAndReadback(t *testing.T) {
	m := commissionMemory(t)
	for i := 0; i < 2; i++ {
		if e := commission(context.Background(), m); e != nil {
			t.Fatal(i, e, m.calls)
		}
		if m.r.phase != commissioned || m.r.current != "" || m.r.previous != "" || m.r.staged != m.next.id || m.quarantined {
			t.Fatal(m.r, m.calls)
		}
		if len(m.items) != 1 {
			t.Fatal("repeated commissioning rewrote/duplicated snapshot")
		}
	}
	joined := strings.Join(m.calls, "|")
	intent := fmt.Sprintf("append:%d|enable|enabled-readback|append:%d", enabling, commissioned)
	if strings.Count(joined, intent) != 2 || strings.Contains(joined, "serve:") {
		t.Fatal("order or activation", joined)
	}
	raw, e := encode(m.r)
	if e != nil {
		t.Fatal(e)
	}
	if got, e := decode(raw); e != nil || got != m.r {
		t.Fatal("commissioned layout", got, e)
	}
	if operate(context.Background(), Start, m) != nil || m.r.phase != stopped {
		t.Fatal("commissioned selection cannot enter actual existing startup", m.calls)
	}
}

func TestCommissionThenStartUsesSameCoordinatorAndContext(t *testing.T) {
	m := commissionMemory(t)
	ctx := context.Background()
	m.validateAction = func(got context.Context) {
		if got != ctx {
			t.Fatal("renewed validation context")
		}
	}
	m.serveAction = func(got context.Context) {
		if got != ctx {
			t.Fatal("replaced service context")
		}
	}
	if commissionThenStart(ctx, m) != nil || m.r.phase != stopped {
		t.Fatal(m.r, m.calls)
	}
	joined := strings.Join(m.calls, "|")
	readback := strings.Index(joined, "enabled-readback")
	serving := strings.Index(joined, "serve:")
	if readback < 0 || serving < readback || strings.Count(joined, "|load|") != 0 || m.calls[0] != "load" {
		t.Fatal("new loader or start before enable/readback", joined)
	}
	failed := commissionMemory(t)
	failed.fail = "enabled-readback"
	if commissionThenStart(ctx, failed) == nil || strings.Contains(strings.Join(failed.calls, "|"), "serve:") {
		t.Fatal("start after failed commissioning", failed.calls)
	}
}

func TestCombinedSetupReservesAllJournalCapacityBeforeEffects(t *testing.T) {
	for _, seq := range []uint64{maxJournal - 7, maxJournal - 6, maxJournal - 5, maxJournal - 4} {
		m := commissionMemory(t)
		m.items[m.next.id] = m.next
		m.r = record{seq: seq, phase: staged, staged: m.next.id}
		if commissionThenStart(context.Background(), m) == nil || strings.Join(m.calls, "|") != "load" {
			t.Fatal(seq, m.calls)
		}
	}
	m := commissionMemory(t)
	m.items[m.next.id] = m.next
	m.r = record{seq: maxJournal - 8, phase: staged, staged: m.next.id}
	if commissionThenStart(context.Background(), m) != nil || m.r.seq != maxJournal || m.r.phase != stopped {
		t.Fatal("exact complete capacity", m.r, m.calls)
	}
}

func TestCommissionStopsOnEveryUnknownOrFailedEffect(t *testing.T) {
	for _, failure := range []string{"input", "save", "validate", "intent", "enable", "readback", "outcome", "unknown-enable", "unknown-readback", "cancel-between"} {
		t.Run(failure, func(t *testing.T) {
			m := commissionMemory(t)
			ctx, cancel := context.WithCancel(context.Background())
			defer cancel()
			switch failure {
			case "input", "save":
				m.fail = failure
			case "validate":
				m.fail = "validate:" + m.next.id
			case "intent":
				m.fail = fmt.Sprintf("append:%d", enabling)
			case "enable":
				m.fail = "enable"
			case "readback":
				m.fail = "enabled-readback"
			case "outcome":
				m.fail = fmt.Sprintf("append:%d", commissioned)
			case "unknown-enable":
				m.enableKnown = false
			case "unknown-readback":
				m.readbackKnown = false
			case "cancel-between":
				m.enableAction = cancel
			}
			if commission(ctx, m) == nil {
				t.Fatal("accepted", m.calls)
			}
			joined := strings.Join(m.calls, "|")
			if strings.Contains(joined, "serve:") || strings.Contains(joined, "disable") || strings.Count(joined, "|enable|") > 1 {
				t.Fatal("activation/rollback/retry", joined)
			}
			if failure == "input" || failure == "save" || failure == "validate" || failure == "intent" {
				for _, c := range m.calls {
					if c == "enable" || c == "enabled-readback" {
						t.Fatal("effect before prerequisite", m.calls)
					}
				}
			} else if !m.quarantined || m.r.phase != enabling {
				t.Fatal("lost uncertainty", m.r, m.calls)
			}
			if failure == "enable" || failure == "unknown-enable" || failure == "cancel-between" {
				for _, c := range m.calls {
					if c == "enabled-readback" {
						t.Fatal("dependent readback after failed/unknown/canceled enable")
					}
				}
			}
		})
	}
}

func TestCommissionNoninitialAndInterruptedRefuseBeforeEffects(t *testing.T) {
	id := example(t, "app.example.test").id
	for _, r := range []record{{seq: 3, phase: enabling, staged: id}, {seq: 3, phase: starting, current: id}, {seq: 4, phase: stopped, current: id}, {seq: maxJournal - 4, phase: staged, staged: id}, {seq: 0, phase: idle}} {
		m := commissionMemory(t)
		m.r = r
		m.items[id] = m.next
		if commission(context.Background(), m) == nil || strings.Join(m.calls, "|") != "load" {
			t.Fatal(r, m.calls)
		}
	}
	ctx, cancel := context.WithCancel(context.Background())
	cancel()
	m := commissionMemory(t)
	if commission(ctx, m) == nil || len(m.calls) != 0 {
		t.Fatal(m.calls)
	}
}
