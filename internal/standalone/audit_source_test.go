//go:build vectivium_standalone_source

package standalone

import (
	"bytes"
	"strings"
	"testing"
	"time"
)

type memoryAudit struct {
	rows            [][]byte
	fail, closeFail bool
	closes          int
}

type deadlineAudit struct {
	control          *controlState
	entered, proceed chan struct{}
}

func (m *deadlineAudit) send([]byte) error {
	close(m.entered)
	<-m.proceed
	_ = m.control.deadline() // actual native send path's audit→control order
	return nil
}
func (m *deadlineAudit) close() error { return nil }

func TestHealthCannotHoldControlWhileWaitingForAudit(t *testing.T) {
	c := &controlState{phase: "owned-running", cancel: func() {}}
	sink := &deadlineAudit{control: c, entered: make(chan struct{}), proceed: make(chan struct{})}
	c.audit = &auditLog{sink: sink}
	emitted, health := make(chan error, 1), make(chan error, 1)
	go func() { emitted <- c.audit.emit(auditRunning) }()
	<-sink.entered // audit lock is held; native send is about to consult deadline
	go func() { _, e := c.reply("VWCTL1 HEALTH\n", 0, 0); health <- e }()
	// Model a brief native send delay while HEALTH contends for the audit lock.
	timer := time.AfterFunc(10*time.Millisecond, func() { close(sink.proceed) })
	defer timer.Stop()
	for _, done := range []chan error{emitted, health} {
		select {
		case e := <-done:
			if e != nil {
				t.Fatal(e)
			}
		case <-time.After(time.Second):
			t.Fatal("audit/HEALTH lock inversion")
		}
	}
}

func (m *memoryAudit) send(raw []byte) error {
	m.rows = append(m.rows, bytes.Clone(raw))
	if m.fail {
		return ErrUnavailable
	}
	return nil
}
func (m *memoryAudit) close() error {
	m.closes++
	if m.closeFail {
		return ErrUnavailable
	}
	return nil
}

func TestClosedAuditPayloadAndHealth(t *testing.T) {
	sink := &memoryAudit{}
	a := &auditLog{sink: sink}
	if a.health() != "unavailable" {
		t.Fatal(a.health())
	}
	for _, e := range []auditEvent{auditStarting, auditRunning, auditRetiring, auditStopped, auditFailed, auditCommissioning, auditCommissioned} {
		if a.emit(e) != nil {
			t.Fatal(e)
		}
	}
	if a.health() != "accepted" {
		t.Fatal(a.health())
	}
	for _, row := range sink.rows {
		if len(row) > 64 || !bytes.HasPrefix(row, []byte("<30>vectivium: event=")) || bytes.ContainsAny(row, "\r\n\x00") {
			t.Fatal(string(row))
		}
	}
	c := &controlState{phase: "owned-running", audit: a, cancel: func() { t.Fatal("health canceled service") }}
	request, e := readControl(strings.NewReader("VWCTL1 HEALTH\n"))
	if e != nil {
		t.Fatal(e)
	}
	got, e := c.reply(request, 0, 0)
	if e != nil || !validHealthReply(got) || len(got) > 64 || !strings.Contains(got, "audit-accepted traffic-unqualified") {
		t.Fatal(got, e)
	}
	if _, e = c.reply(request, 1, 0); e == nil {
		t.Fatal("health leaked across root boundary")
	}
	sink.fail = true
	if a.emit(auditFailed) == nil || a.health() != "degraded" {
		t.Fatal("loss hidden")
	}
	sink.fail = false
	if a.emit(auditRunning) != nil || a.health() != "degraded" {
		t.Fatal("later acceptance erased prior loss")
	}
	if validHealthReply("VWCTL1 owned-running audit-accepted traffic-ready\n") || validHealthReply(got+"extra") {
		t.Fatal("invented readiness accepted")
	}
}

func TestAuditBudgetAndCloseUncertainty(t *testing.T) {
	sink := &memoryAudit{closeFail: true}
	a := &auditLog{sink: sink}
	for i := 0; i < 32; i++ {
		if a.emit(auditStarting) != nil {
			t.Fatal(i)
		}
	}
	if a.emit(auditStarting) == nil || len(sink.rows) != 32 || a.health() != "degraded" {
		t.Fatal("unbounded audit")
	}
	if a.close() == nil || a.close() == nil || sink.closes != 1 {
		t.Fatal("retried uncertain close", sink.closes)
	}
	if a.emit(auditStopped) == nil || len(sink.rows) != 32 {
		t.Fatal("write after close")
	}
	missing := &auditLog{}
	if missing.emit(auditFailed) == nil || missing.health() != "unavailable" {
		t.Fatal("missing sink reported healthy")
	}
	if _, e := auditRecord(auditEvent(255)); e == nil {
		t.Fatal("open event namespace")
	}
}
