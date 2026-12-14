//go:build vectivium_standalone_source

package standalone

import (
	"context"
	"strings"
	"testing"
)

type firstBootMemory struct{ *commissioningMemory }

func TestBootRefusesIncompleteOrFailedSetup(t *testing.T) {
	m := commissionMemory(t)
	id := m.next.id
	binding := []byte("VWBOOT1\n" + strings.Repeat("a", 64) + "\n")
	for _, tc := range []struct {
		name      string
		r         record
		selection []byte
	}{
		{"no selection", record{seq: 1, phase: idle}, nil},
		{"invalid binding", record{seq: 1, phase: idle}, binding[:72]},
		{"stage only", record{seq: 3, phase: staged, staged: id}, nil},
		{"deferred stage interrupted", record{seq: 3, phase: staged, staged: id}, binding},
		{"pending change", record{seq: 11, phase: staged, current: id, staged: id}, nil},
		{"enable interrupted", record{seq: 4, phase: enabling, staged: id}, nil},
		{"validation interrupted", record{seq: 6, phase: validating, staged: id}, nil},
		{"start interrupted", record{seq: 8, phase: starting, current: id}, nil},
		{"failed child", record{seq: 9, phase: failed, current: id}, nil},
		{"rejected", record{seq: 11, phase: rejected, current: id}, nil},
		{"missing current", record{seq: 9, phase: stopped}, nil},
	} {
		t.Run(tc.name, func(t *testing.T) {
			m.r, m.calls = tc.r, nil
			if _, err := loadBoot(m, tc.selection); err != ErrUnavailable || strings.Join(m.calls, ",") != "load" {
				t.Fatalf("boot must refuse before startup, got %v, calls %v", err, m.calls)
			}
		})
	}
}

func TestBootRevalidatesCommissionedGenerationAndRestarts(t *testing.T) {
	ctx := context.Background()
	m := commissionMemory(t)
	if err := commission(ctx, m); err != nil {
		t.Fatal(err)
	}
	id := m.r.staged
	// Boot must use the immutable selection, even if input has since changed.
	m.next = example(t, "other.example.test")
	for _, from := range []phase{commissioned, stopped} {
		m.calls = nil
		r, err := loadBoot(m, nil)
		if err != nil || r.phase != from || operateLoaded(ctx, Start, m, r) != nil {
			t.Fatal(from, err, m.calls)
		}
		if m.r.phase != stopped || m.r.current != id || m.r.previous != "" {
			t.Fatal("unexpected selection", m.r)
		}
		var effects []string
		for _, call := range m.calls {
			if !strings.HasPrefix(call, "append:") {
				effects = append(effects, call)
			}
		}
		if strings.Join(effects, "|") != "load|read:"+id+"|validate:"+id+"|serve:"+id {
			t.Fatal("expected one inventory and revalidation before serving", m.calls)
		}
	}
	m.fail = "load"
	if _, err := loadBoot(m, nil); err == nil {
		t.Fatal("accepted failed inventory")
	}
}

func TestBootDeferredSetupKeepsOriginalInventory(t *testing.T) {
	m := &firstBootMemory{commissionMemory(t)}
	selection, err := m.firstBootInputs()
	if err != nil {
		t.Fatal(err)
	}
	r, err := loadBoot(m, selection)
	if err != nil || r.phase != idle {
		t.Fatal(r, err)
	}
	// Native binding comparison and acquisition remain separate gates.
	m.fail = "load"
	if commissionThenStartLoaded(context.Background(), m, r) != nil || m.r.phase != stopped {
		t.Fatal(m.r, m.calls)
	}
}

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
