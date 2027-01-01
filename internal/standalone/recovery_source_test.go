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
	m.r.seq++ // The durable claim consumes one journal record.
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
	if strings.Count(strings.Join(m.calls, ","), "claim:") != 1 {
		t.Fatal("failed replacement requested another incident claim", m.calls)
	}
	// Simulate a new helper reading the same durable incident storage, not an
	// invented clean incident. Explicit start may run; its failure cannot rearm.
	m.calls = nil
	if operate(context.Background(), Start, m) == nil || m.serves != 3 {
		t.Fatal("incident allowance renewed")
	}
}

func TestRecoveryReservesClaimAndFourJournalRecordsBeforeReplacement(t *testing.T) {
	for remaining := uint64(0); remaining <= 5; remaining++ {
		m := recoveryFixture(t, 1)
		// The first service attempt consumes validation, staged, starting and
		// terminal records. Its claim and replacement need five more records.
		m.r.seq = maxJournal - 4 - remaining
		m.calls = nil
		err := operate(context.Background(), Start, m)
		claims := strings.Count(strings.Join(m.calls, ","), "claim:")
		if remaining < 5 {
			if err == nil || m.serves != 1 || claims != 0 || len(m.spent) != 0 || m.r.seq != maxJournal-remaining {
				t.Fatal("insufficient journal room spent recovery", remaining, err, m.r, m.calls)
			}
		} else if err != nil || m.serves != 2 || claims != 1 || len(m.spent) != 1 || m.r.seq != maxJournal || m.r.phase != stopped {
			t.Fatal("exact journal room refused recovery", err, m.r, m.calls)
		}
	}
}

type rearmMemory struct {
	*recoveryMemory
	checkAction func()
	badRead     bool
}

func (m *rearmMemory) recoverySpent(id string) bool { return m.spent[id] }

func (m *rearmMemory) read(id string) (*candidate, error) {
	c, err := m.memoryBackend.read(id)
	if m.badRead {
		return nil, ErrUnavailable
	}
	return c, err
}

func (m *rearmMemory) checkRearm(*candidate) error {
	err := m.hit("rearm-check")
	if m.checkAction != nil {
		m.checkAction()
	}
	return err
}

func (m *rearmMemory) appendIncident(event phase) error {
	if event != recoveryRearmed {
		return ErrUnavailable
	}
	if err := m.hit("rearm-append"); err != nil {
		return err
	}
	m.r.seq++
	m.spent[m.r.current] = false
	return nil
}

func rearmFixture(t *testing.T) *rearmMemory {
	t.Helper()
	m := &rearmMemory{recoveryMemory: recoveryFixture(t, 100)}
	if operate(context.Background(), Start, m) == nil || m.serves != 2 || !m.spent[m.r.current] {
		t.Fatal("missing exhausted incident", m.calls)
	}
	m.calls = nil
	return m
}

func TestExplicitRearmPreservesHistoryAndAllowsOneLaterRecovery(t *testing.T) {
	m := rearmFixture(t)
	before, id := m.r.seq, m.r.current
	if err := rearmRecovery(context.Background(), m, m.r); err != nil || m.serves != 2 || m.spent[id] || m.r.seq != before+1 || m.r.current != id {
		t.Fatal("rearm must append without starting or selecting material", err, m.r, m.calls)
	}
	if got := strings.Join(m.calls, ","); got != "read:"+id+",rearm-check,rearm-append" {
		t.Fatal("rearm validation must precede durable history", got)
	}
	m.calls = nil
	if rearmRecovery(context.Background(), m, m.r) == nil || len(m.calls) != 0 || m.r.seq != before+1 {
		t.Fatal("repeated rearm renewed an unused allowance", m.calls)
	}
	if operate(context.Background(), Start, m) == nil || m.serves != 4 || !m.spent[id] || m.r.current != id || strings.Count(strings.Join(m.calls, ","), "claim:") != 1 {
		t.Fatal("new incident did not allow exactly one replacement", m.r, m.calls)
	}
	// A new helper reads the same history. Neither restart nor failure rearms it.
	m.calls = nil
	if operate(context.Background(), Start, m) == nil || m.serves != 5 || !m.spent[id] {
		t.Fatal("helper restart renewed exhausted incident", m.calls)
	}
}

func TestExplicitRearmRequiresTerminalStateSpentIncidentAndCapacity(t *testing.T) {
	for _, kind := range []string{"nil", "cancelled", "running", "validating", "staged", "invalid", "unspent", "capacity", "failed", "stopped"} {
		m := rearmFixture(t)
		ctx, cancel := context.WithCancel(context.Background())
		switch kind {
		case "nil":
			ctx = nil
		case "cancelled":
			cancel()
		case "running":
			m.r.phase = starting
		case "validating":
			m.r.phase, m.r.staged = validating, m.r.current
		case "staged":
			m.r.staged = m.r.current
		case "invalid":
			m.r.seq = 0
		case "unspent":
			m.spent[m.r.current] = false
		case "capacity":
			m.r.seq = maxJournal - 9
		case "failed", "stopped":
			m.r.seq = maxJournal - 10
			if kind == "stopped" {
				m.r.phase = stopped
			}
		}
		before := m.r
		err := rearmRecovery(ctx, m, m.r)
		cancel()
		if kind == "failed" || kind == "stopped" {
			if err != nil || m.r.seq != maxJournal-9 || m.spent[m.r.current] || m.serves != 2 {
				t.Fatal("exact rearm and complete future lifecycle capacity refused", kind, err, m.calls)
			}
		} else if err == nil || len(m.calls) != 0 || m.r != before || m.quarantined || m.serves != 2 {
			t.Fatal("rearm acted without stopped admission", kind, m.calls)
		}
	}
}

func TestExplicitRearmRefusesReadMaterialCancellationAndUncertainWrite(t *testing.T) {
	for _, kind := range []string{"read", "material", "cancelled-check", "append"} {
		m := rearmFixture(t)
		ctx, cancel := context.WithCancel(context.Background())
		switch kind {
		case "read":
			m.badRead = true
		case "material":
			m.fail = "rearm-check"
		case "cancelled-check":
			m.checkAction = cancel
		case "append":
			m.fail = "rearm-append"
		}
		before := m.r
		if rearmRecovery(ctx, m, m.r) == nil || m.r != before || !m.spent[m.r.current] || m.serves != 2 {
			t.Fatal("failed rearm restored recovery or started service", kind, m.calls)
		}
		cancel()
		if m.quarantined != (kind == "append") {
			t.Fatal("lost clean refusal and uncertain write distinction", kind, m.calls)
		}
		if kind != "append" && strings.Contains(strings.Join(m.calls, ","), "rearm-append") {
			t.Fatal("failed preparation wrote incident history", kind, m.calls)
		}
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
	if !c.recoveryReady(ctx) {
		t.Fatal("known terminal should permit a durable claim")
	}
	if reply, _ := c.reply("VWCTL1 STATUS\n", 0, 0); reply != "VWCTL1 failed\n" {
		t.Fatal("read-only recovery check changed status", reply)
	}
	if !c.recoveryPending(ctx) {
		t.Fatal("known terminal should enter pending startup")
	}
	if reply, _ := c.reply("VWCTL1 STATUS\n", 0, 0); reply != "VWCTL1 starting\n" {
		t.Fatal(reply)
	}
	if _, e := c.reply("VWCTL1 STOP\n", 0, 0); e != nil {
		t.Fatal(e)
	}
	c.childTerminal(true)
	if ctx.Err() == nil || c.recoveryReady(ctx) || c.recoveryPending(ctx) {
		t.Fatal("accepted stop was erased")
	}
	if reply, _ := c.reply("VWCTL1 STATUS\n", 0, 0); reply != "VWCTL1 retiring\n" {
		t.Fatal(reply)
	}
}

func TestRecoveryControlRefusesCancellationAndUnavailableState(t *testing.T) {
	for _, kind := range []string{"nil", "cancelled", "explicit-stop", "stopping", "starting", "stopped", "uncertain"} {
		ctx, cancel := context.WithCancel(context.Background())
		c := &controlState{phase: "failed", cancel: cancel}
		switch kind {
		case "nil":
			ctx = nil
		case "cancelled":
			cancel()
		case "explicit-stop":
			c.explicitStop = true
		case "stopping":
			c.stopping = true
		default:
			c.phase = kind
		}
		before := c.phase
		if c.recoveryReady(ctx) || c.recoveryPending(ctx) || c.phase != before {
			t.Fatal("refused recovery changed control state", kind, c.phase)
		}
		cancel()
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

func TestRecoveryStatusChecksEligibilityWithoutSpendingIt(t *testing.T) {
	m := rearmFixture(t)
	before := m.r
	if !canRearm(context.Background(), m, m.r) || m.r != before || !m.spent[m.r.current] ||
		strings.Contains(strings.Join(m.calls, ","), "rearm-append") {
		t.Fatal("inspection changed incident", m.calls)
	}
	m.fail = "rearm-check"
	if canRearm(context.Background(), m, m.r) || rearmRecovery(context.Background(), m, m.r) == nil ||
		m.r != before || !m.spent[m.r.current] {
		t.Fatal("stale eligibility", m.calls)
	}
}
