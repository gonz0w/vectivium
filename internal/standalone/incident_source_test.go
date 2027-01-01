//go:build vectivium_standalone_source

package standalone

import (
	"bytes"
	"strings"
	"testing"
)

func TestIncidentReplayRequiresExactTerminalBinding(t *testing.T) {
	id := strings.Repeat("a", 64)
	r := record{seq: 7, phase: failed, current: id, previous: strings.Repeat("b", 64)}
	var log incidentLog
	raw, err := log.event(r, recoveryClaimed)
	if err != nil || len(raw) != recordSize {
		t.Fatal(err)
	}
	for _, i := range []int{0, 8, 16, 17, 81, 145, 208} {
		bad := bytes.Clone(raw)
		bad[i] ^= 1
		if _, err := log.replay(r, bad); err == nil {
			t.Fatal("accepted corruption", i)
		}
	}
	for _, bad := range [][]byte{raw[:208], append(bytes.Clone(raw), 0)} {
		if _, err := log.replay(r, bad); err == nil {
			t.Fatal("accepted wrong length")
		}
	}
	other := r
	other.current, other.previous = r.previous, r.current
	if _, err := log.replay(other, raw); err == nil {
		t.Fatal("generation substitution")
	}
	if _, err := log.event(r, recoveryRearmed); err == nil {
		t.Fatal("unspent rearm")
	}
	next, err := log.replay(r, raw)
	if err != nil || !log.spent[id] || next.seq != 8 || next.phase != failed || next.previous != r.previous {
		t.Fatal(next, err)
	}
	if _, err := log.replay(next, raw); err == nil {
		t.Fatal("replayed claim")
	}
	if _, err := log.event(next, recoveryClaimed); err == nil {
		t.Fatal("double claim")
	}
	rearm, err := log.event(next, recoveryRearmed)
	if err != nil {
		t.Fatal(err)
	}
	var restart incidentLog
	for _, row := range [][]byte{raw, rearm} {
		r, err = restart.replay(r, row)
		if err != nil {
			t.Fatal(err)
		}
	}
	if restart.spent[id] || r.seq != 9 || r.phase != failed || r.current != id {
		t.Fatal("wrong restart state", r)
	}
	if _, err := restart.event(r, recoveryClaimed); err == nil {
		t.Fatal("reused original failure")
	}
	if _, err := restart.event(r, recoveryRearmed); err == nil {
		t.Fatal("stacked allowance")
	}
}

func TestIncidentLegacyAndGenerationIsolation(t *testing.T) {
	id, other := strings.Repeat("1", 64), strings.Repeat("2", 64)
	var log incidentLog
	if log.legacy(id, []byte("VWR1\n"+other+"\n")) == nil {
		t.Fatal("wrong marker")
	}
	for _, v := range []string{id, other} {
		if log.legacy(v, []byte("VWR1\n"+v+"\n")) != nil {
			t.Fatal("legacy refused")
		}
	}
	r := record{seq: 12, phase: stopped, current: id, previous: other}
	if _, err := log.event(r, recoveryClaimed); err == nil {
		t.Fatal("claim after clean stop")
	}
	raw, err := log.event(r, recoveryRearmed)
	if err != nil {
		t.Fatal(err)
	}
	r, err = log.replay(r, raw)
	if err != nil || log.spent[id] || !log.spent[other] || r.phase != stopped {
		t.Fatal("changed another generation", err)
	}
	if _, err := log.event(r, recoveryClaimed); err == nil {
		t.Fatal("claim before a failure")
	}
	if _, err := log.event(r, recoveryRearmed); err == nil {
		t.Fatal("repeat rearm")
	}
	for _, p := range []phase{validating, staged, starting, failed} {
		next := r
		next.seq++
		next.phase = p
		if p == validating || p == staged {
			next.staged = id
		} else {
			next.staged = ""
		}
		data, err := encode(next)
		if err != nil {
			t.Fatal(err)
		}
		r, err = log.replay(r, data)
		if err != nil {
			t.Fatal(p, err)
		}
	}
	claim, err := log.event(r, recoveryClaimed)
	if err != nil {
		t.Fatal(err)
	}
	r, err = log.replay(r, claim)
	if err != nil || !log.spent[id] || !log.spent[other] {
		t.Fatal("not spent", err)
	}
	history := log.history()
	if !strings.Contains(history, "legacy") || !strings.Contains(history, "rearmed") || !strings.Contains(history, "failed") || !strings.Contains(history, "claimed") {
		t.Fatal(history)
	}
	if !strings.Contains(log.status(r), "exhausted") {
		t.Fatal("missing spent status")
	}
}

func TestIncidentReplayAcrossInterruptedRearm(t *testing.T) {
	id := strings.Repeat("c", 64)
	var rows [][]byte
	for i, r := range []record{
		{phase: idle},
		{phase: validating, staged: id},
		{phase: staged, staged: id},
		{phase: starting, current: id},
		{phase: failed, current: id},
	} {
		r.seq = uint64(i + 1)
		raw, err := encode(r)
		if err != nil {
			t.Fatal(err)
		}
		rows = append(rows, raw)
	}
	reload := func(rows [][]byte) (incidentLog, record, error) {
		var l incidentLog
		var r record
		for _, raw := range rows {
			var err error
			r, err = l.replay(r, raw)
			if err != nil {
				return l, r, err
			}
		}
		return l, r, nil
	}
	log, r, err := reload(rows)
	if err != nil {
		t.Fatal(err)
	}
	claim, err := log.event(r, recoveryClaimed)
	if err != nil {
		t.Fatal(err)
	}
	rows = append(rows, claim)
	log, r, err = reload(rows)
	if err != nil || !log.spent[id] {
		t.Fatal("interrupted replacement refunded claim")
	}
	rearm, err := log.event(r, recoveryRearmed)
	if err != nil {
		t.Fatal(err)
	}
	for _, bad := range [][]byte{rearm[:len(rearm)-1], append(bytes.Clone(rearm), 0), claim} {
		if _, _, err := reload(append(rows, bad)); err == nil {
			t.Fatal("accepted incomplete or replayed event")
		}
	}
	log, r, err = reload(append(rows, rearm))
	if err != nil || log.spent[id] || r.phase != failed || r.seq != 7 {
		t.Fatal("rearm changed terminal outcome", r, err)
	}
	m := memory(t)
	m.r = r
	if _, err := loadBoot(m, nil); err == nil {
		t.Fatal("rearm authorized boot after failure")
	}
	if log.history() != "5 "+id+" failed\n6 "+id+" claimed\n7 "+id+" rearmed\n" {
		t.Fatal(log.history())
	}
}
