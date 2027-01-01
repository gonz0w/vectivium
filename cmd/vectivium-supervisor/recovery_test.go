//go:build vectivium_standalone_source

package main

import (
	"context"
	"testing"

	"github.com/gonz0w/vectivium/internal/standalone"
)

func TestRecoveryVerbsRemainClosed(t *testing.T) {
	for _, action := range []string{"status", "history", "rearm"} {
		verb := recoveryVerb([]string{"recovery", action})
		if verb != "recovery-"+action {
			t.Fatal(action)
		}
		if out, err := standalone.RunServiceSource(context.Background(), verb); out != "" || err != standalone.ErrUnavailable {
			t.Fatal("operational entry enabled", action)
		}
	}
	for _, args := range [][]string{nil, {"recovery"}, {"recovery-rearm"}, {"recover", "rearm"}, {"recovery", "force"}, {"recovery", "rearm", "123"}} {
		if recoveryVerb(args) != "" {
			t.Fatal("accepted", args)
		}
	}
}
