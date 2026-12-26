//go:build vectivium_standalone_source

package standalone

import (
	"context"
	"strings"
	"testing"
)

// The real coordinator above, with only its private native IO intercepted.
// No PID, root, disk, TLS credential, listener or service is created.
type recoveryMemory struct {
	*memoryBackend
	spent     map[string]bool
	claimFail bool
	serves    int
	failures  int
}

func (m *recoveryMemory) claimRecovery(ctx context.Context, id string) error {
	m.calls = append(m.calls, "claim:"+id)
	if ctx.Err() != nil || m.claimFail || m.r.phase != failed || m.r.current != id || m.spent[id] {
		return ErrUnavailable
	}
	m.spent[id] = true
	return nil
}
func (m *recoveryMemory) serve(ctx context.Context, c *candidate) (bool, error) {
	m.serves++
	m.calls = append(m.calls, "owned-serve:"+c.id)
	if m.serveAction != nil {
		m.serveAction(ctx)
	}
	if m.serves <= m.failures {
		return m.servingKnown, ErrUnavailable
	}
	return m.servingKnown, nil
}
func recoveryFixture(t *testing.T, failures int) *recoveryMemory {
	m := &recoveryMemory{memoryBackend: memory(t), spent: map[string]bool{}, failures: failures}
	if operate(context.Background(), Stage, m) != nil {
		t.Fatal("stage")
	}
	return m
}
func TestOneRecoveryUsesSameCurrentGeneration(t *testing.T) {
	m := recoveryFixture(t, 1)
	if operate(context.Background(), Start, m) != nil || m.serves != 2 || !m.spent[m.r.current] || m.r.phase != stopped {
		t.Fatal("one verified same-generation replacement missing", m.calls)
	}
	claim := -1
	for i, call := range m.calls {
		if strings.HasPrefix(call, "claim:") {
			claim = i
			break
		}
	}
	if claim < 1 || m.calls[claim-1] != "append:7" || !strings.HasPrefix(m.calls[claim+1], "read:") {
		t.Fatal("failed outcome and durable claim must precede fresh material read", m.calls)
	}
}
func TestReplacementFailureAndHelperRestartNeverRearm(t *testing.T) {
	m := recoveryFixture(t, 100)
	if operate(context.Background(), Start, m) == nil || m.serves != 2 {
		t.Fatal("unbounded retries")
	}
	// Simulate a new helper reading the same durable incident storage, not an
	// invented clean incident. Explicit start may run; its failure cannot rearm.
	m.calls = nil
	if operate(context.Background(), Start, m) == nil || m.serves != 3 {
		t.Fatal("incident allowance renewed")
	}
}
func TestRecoveryRefusesUncertainCancelledAndUndurableFailure(t *testing.T) {
	for _, kind := range []string{"unknown", "stop", "claim", "terminal"} {
		m := recoveryFixture(t, 100)
		ctx, cancel := context.WithCancel(context.Background())
		switch kind {
		case "unknown":
			m.servingKnown = false
		case "stop":
			m.serveAction = func(context.Context) { cancel() }
		case "claim":
			m.claimFail = true
		case "terminal":
			m.fail = "append:7"
		}
		if operate(ctx, Start, m) == nil || m.serves != 1 {
			t.Fatal(kind, "unsafe retry", m.calls)
		}
		cancel()
	}
}

func TestRecoveryStatusNeverReportsDeadChildRunningOrErasesStop(t *testing.T) {
	ctx, cancel := context.WithCancel(context.Background())
	defer cancel()
	c := &controlState{phase: "owned-running", cancel: cancel}
	c.childTerminal(true)
	if reply, _ := c.reply("VWCTL1 STATUS\n", 0, 0); reply != "VWCTL1 failed\n" {
		t.Fatal(reply)
	}
	if !c.recoveryPending() {
		t.Fatal("known terminal should enter pending startup")
	}
	if reply, _ := c.reply("VWCTL1 STATUS\n", 0, 0); reply != "VWCTL1 starting\n" {
		t.Fatal(reply)
	}
	if _, e := c.reply("VWCTL1 STOP\n", 0, 0); e != nil {
		t.Fatal(e)
	}
	c.childTerminal(true)
	if ctx.Err() == nil || c.recoveryPending() {
		t.Fatal("accepted stop was erased")
	}
	if reply, _ := c.reply("VWCTL1 STATUS\n", 0, 0); reply != "VWCTL1 retiring\n" {
		t.Fatal(reply)
	}
}

type withdrawnMemory struct{ *recoveryMemory }

func (m *withdrawnMemory) serve(context.Context, *candidate) (bool, error) {
	m.serves++
	return m.servingKnown, errPolicyWithdrawal
}
func TestExpiredMaterialWithdrawalNeverSpendsRecoveryOrRevalidates(t *testing.T) {
	for _, known := range []bool{true, false} {
		m := &withdrawnMemory{recoveryFixture(t, 0)}
		m.servingKnown = known
		m.calls = nil
		if operate(context.Background(), Start, m) == nil || m.serves != 1 || len(m.spent) != 0 {
			t.Fatal("withdrawal restarted", m.calls)
		}
		if known && (m.r.phase != stopped || m.quarantined) {
			t.Fatal("known withdrawal became incident", m.r)
		}
		if !known && !m.quarantined {
			t.Fatal("unknown withdrawal called clean")
		}
		for _, call := range m.calls {
			if strings.HasPrefix(call, "claim:") {
				t.Fatal("spent recovery on expiry")
			}
		}
	}
}
