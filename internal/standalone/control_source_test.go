//go:build vectivium_standalone_source

package standalone

import (
	"bytes"
	"context"
	"io"
	"strings"
	"sync"
	"sync/atomic"
	"testing"
	"time"
)

type byteReader struct{ io.Reader }

func (r byteReader) Read(b []byte) (int, error) {
	if len(b) > 1 {
		b = b[:1]
	}
	return r.Reader.Read(b)
}

func TestControlAdmittedReplyKeepsOriginalBounds(t *testing.T) {
	ctx, cancel := context.WithCancel(context.Background())
	end := time.Now().Add(time.Second)
	ownerEnd := end
	w := controlWindow{ctx: ctx, end: end, retirement: func() time.Time { return ownerEnd }}
	cancel()
	if w.live() {
		t.Fatal("finish admitted new input")
	}
	reply := w.admittedReply()
	if !reply.live() || !reply.end.Equal(end) {
		t.Fatal("already admitted ACK lost or renewed its window")
	}
	ownerEnd = time.Now().Add(-time.Nanosecond)
	if reply.live() {
		t.Fatal("reply exceeded original owner retirement")
	}
	ownerEnd = time.Time{}
	reply.end = time.Now().Add(-time.Nanosecond)
	if reply.live() {
		t.Fatal("reply exceeded original request deadline")
	}
}

func TestControlFramingAndAuthority(t *testing.T) {
	for _, raw := range []string{"VWCTL1 STATUS\n", "VWCTL1 STOP\n"} {
		got, e := readControl(byteReader{strings.NewReader(raw)})
		if e != nil || got != raw {
			t.Fatalf("split valid command: %q %v", got, e)
		}
	}
	for _, raw := range []string{"", "VWCTL1 STOP", "VWCTL1 STOP\r\n", "VWCTL1 STOP\nX", "VWCTL1 STOP\nVWCTL1 STOP\n", strings.Repeat("X", 33), "VWCTL1 START\n", "VWCTL1 STOP 2\n"} {
		if _, e := readControl(bytes.NewBufferString(raw)); e == nil {
			t.Fatalf("accepted malformed %q", raw)
		}
	}
	var cancelled atomic.Int32
	c := &controlState{phase: "owned-running", cancel: func() { cancelled.Add(1) }}
	for _, peer := range [][2]uint32{{1, 0}, {0, 1}, {1000, 1000}} {
		if reply, e := c.reply("VWCTL1 STOP\n", peer[0], peer[1]); e == nil || reply != "" {
			t.Fatal("non-root acquired control")
		}
	}
	if cancelled.Load() != 0 {
		t.Fatal("unauthorized cancellation")
	}
	if _, e := c.reply("VWCTL1 STOP 1\n", 0, 0); e == nil {
		t.Fatal("PID argument accepted")
	}
	if got, e := c.reply("VWCTL1 STATUS\n", 0, 0); e != nil || got != "VWCTL1 owned-running\n" {
		t.Fatal(got, e)
	}
	var wg sync.WaitGroup
	for i := 0; i < 20; i++ {
		wg.Add(1)
		go func() {
			defer wg.Done()
			if got, e := c.reply("VWCTL1 STOP\n", 0, 0); e != nil || got != "VWCTL1 retirement-pending\n" {
				t.Error(got, e)
			}
		}()
	}
	wg.Wait()
	if cancelled.Load() != 1 {
		t.Fatal("STOP renewed cancellation", cancelled.Load())
	}
	c.set("owned-running")
	if got, _ := c.reply("VWCTL1 STATUS\n", 0, 0); got != "VWCTL1 retiring\n" {
		t.Fatal("late startup erased retirement", got)
	}
	c.set("uncertain")
	if got, _ := c.reply("VWCTL1 STATUS\n", 0, 0); got != "VWCTL1 uncertain\n" {
		t.Fatal(got)
	}
	if RunSource(context.Background(), Start) != ErrUnavailable {
		t.Fatal("operational refusal changed")
	}
	for _, verb := range []string{"install", "inspect", "stage", "commission", "prepare-appliance", "boot", "resume-update", "serve", "apply", "recover", "status", "health", "stop", "renew", "renewal", ""} {
		if out, e := RunServiceSource(context.Background(), verb); out != "" || e != ErrUnavailable {
			t.Fatal("service operational refusal changed", verb)
		}
	}
}
