//go:build vectivium_standalone_source

package standalone

import (
	"context"
	"strings"
	"testing"
)

type firstBootMemory struct{ *commissioningMemory }

func (m *firstBootMemory) firstBootInputs() ([]byte, error) {
	return []byte("VWBOOT1\n" + strings.Repeat("a", 64) + "\n"), m.hit("first-boot-inputs")
}
func (m *firstBootMemory) firstBootIntent(raw []byte) error {
	if !validFirstBootBinding(raw) {
		return ErrUnavailable
	}
	return m.hit("first-boot-intent")
}
func (m *firstBootMemory) firstBootComplete(raw []byte) error {
	if !validFirstBootBinding(raw) {
		return ErrUnavailable
	}
	return m.hit("first-boot-ready")
}

func TestDeferredFirstBootRecordsInputThenEnableWithoutProducingCredentials(t *testing.T) {
	m := &firstBootMemory{commissionMemory(t)}
	if prepareFirstBoot(context.Background(), m) != nil || m.quarantined {
		t.Fatal(m.calls)
	}
	if got := strings.Join(m.calls, ","); got != "load,first-boot-inputs,first-boot-intent,enable,enabled-readback,first-boot-ready" {
		t.Fatal(got)
	}
	if m.r.phase != idle || len(m.items) != 0 {
		t.Fatal("deferred preparation fabricated a generation", m.r)
	}
}

func TestDeferredFirstBootEveryFailureStopsAndRetainsEnableUncertainty(t *testing.T) {
	for _, failure := range []string{"load", "first-boot-inputs", "first-boot-intent", "enable", "enabled-readback", "first-boot-ready", "unknown-enable", "cancel-enable"} {
		m := &firstBootMemory{commissionMemory(t)}
		ctx, cancel := context.WithCancel(context.Background())
		switch failure {
		case "unknown-enable":
			m.enableKnown = false
		case "cancel-enable":
			m.enableAction = cancel
		default:
			m.fail = failure
		}
		e := prepareFirstBoot(ctx, m)
		cancel()
		if e == nil || m.quarantined != (failure != "load" && failure != "first-boot-inputs") {
			t.Fatal(failure, e, m.calls)
		}
		if strings.Contains(strings.Join(m.calls, ","), "serve") || strings.Contains(strings.Join(m.calls, ","), "save") {
			t.Fatal("deferred setup ran product birth/staging", m.calls)
		}
	}
	m := &firstBootMemory{commissionMemory(t)}
	m.r = record{seq: 3, phase: rejected}
	if prepareFirstBoot(context.Background(), m) == nil || strings.Join(m.calls, ",") != "load" {
		t.Fatal("reused nonfresh history", m.calls)
	}
}
