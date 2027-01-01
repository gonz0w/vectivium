//go:build vectivium_standalone_source

package standalone

import (
	"crypto/x509"
	"testing"
	"time"
)

// Only dates are supplied. No keys, signed chains, files or issuer are used.
func TestMaterialWindowUsesIntersectionWithoutMovingLeafThreshold(t *testing.T) {
	now := time.Unix(1800000000, 0)
	leaf := &x509.Certificate{NotBefore: now.Add(-60 * 24 * time.Hour), NotAfter: now.Add(30 * 24 * time.Hour)}
	for _, manual := range []bool{true, false} {
		var w materialWindow
		if w.current(now) {
			t.Fatal("empty admission")
		}
		if !w.include(leaf, now) {
			t.Fatal("leaf")
		}
		lower, upper := now.Add(-time.Minute), now.Add(10*time.Second)
		for _, bounds := range [][2]time.Time{
			{lower, now.Add(time.Hour)},
			{now.Add(-time.Hour), upper},
			{now.Add(-2 * time.Hour), now.Add(2 * time.Hour)},
		} {
			if !w.include(&x509.Certificate{NotBefore: bounds[0], NotAfter: bounds[1]}, now) {
				t.Fatal("valid additional material")
			}
		}
		if !w.current(lower) || w.current(lower.Add(-time.Nanosecond)) || !w.current(upper.Add(-time.Nanosecond)) || w.current(upper) {
			t.Fatal("incorrect validity boundary", w)
		}
		if due, err := w.renew(now, !manual); err != nil || due == manual {
			t.Fatal("automation choice or leaf threshold lost", due, err)
		}
		if due, err := w.renew(now.Add(time.Second), !manual); due || err != nil {
			t.Fatal("busy retry", err)
		}
		if due, err := w.renew(upper, !manual); err == nil || due {
			t.Fatal("earlier expiry ignored until next renewal")
		}
		if due, err := w.renew(lower.Add(-time.Second), !manual); err == nil || due {
			t.Fatal("clock rollback ignored")
		}
	}
}

func TestMaterialWindowRejectsInvalidDatesAndCapsPreparation(t *testing.T) {
	now := time.Unix(1800000000, 0)
	for _, cert := range []*x509.Certificate{nil, {}, {NotBefore: now, NotAfter: now}, {NotBefore: now.Add(time.Second), NotAfter: now.Add(time.Hour)}, {NotBefore: now.Add(-time.Hour), NotAfter: now}} {
		var w materialWindow
		if w.include(cert, now) {
			t.Fatal("invalid dates admitted")
		}
	}
	var w materialWindow
	end := now.Add(45 * time.Second)
	if !w.include(&x509.Certificate{NotBefore: now.Add(-time.Hour), NotAfter: end}, now) {
		t.Fatal("valid interval")
	}
	if !w.limit(now.Add(120*time.Second)).Equal(end) || !w.limit(now.Add(time.Second)).Equal(now.Add(time.Second)) {
		t.Fatal("preparation exceeded earliest deadline")
	}
}
