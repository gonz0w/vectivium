//go:build vectivium_standalone_source

package main

import (
	"context"
	"io"
	"os"

	"github.com/gonz0w/vectivium/internal/standalone"
)

func recoveryVerb(args []string) string {
	if len(args) == 2 && args[0] == "recovery" {
		switch args[1] {
		case "status", "history", "rearm":
			return "recovery-" + args[1]
		}
	}
	return ""
}

func main() {
	if len(os.Args) == 3 && os.Args[1] == "resume-update" {
		if standalone.RunUpdatedSource(context.Background(), os.Args[2]) != nil {
			os.Exit(77)
		}
		return
	}
	verb := recoveryVerb(os.Args[1:])
	if verb == "" {
		if len(os.Args) != 2 {
			os.Exit(64)
		}
		switch os.Args[1] {
		case "install", "inspect", "stage", "commission", "prepare-appliance", "boot", "serve", "apply", "recover", "status", "health", "stop", "rotate-certificate", "update", "update-stopped", "renew", "renewal":
			verb = os.Args[1]
		default:
			os.Exit(64)
		}
	}
	out, err := standalone.RunServiceSource(context.Background(), verb)
	if err != nil {
		os.Exit(77)
	}
	if _, err = io.WriteString(os.Stdout, out); err != nil {
		os.Exit(74)
	}
}
