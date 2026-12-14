//go:build vectivium_standalone_source

package main

import (
	"context"
	"io"
	"os"

	"github.com/gonz0w/vectivium/internal/standalone"
)

func main() {
	if len(os.Args) == 3 && os.Args[1] == "resume-update" {
		if standalone.RunUpdatedSource(context.Background(), os.Args[2]) != nil {
			os.Exit(77)
		}
		return
	}
	if len(os.Args) != 2 {
		os.Exit(64)
	}
	switch os.Args[1] {
	case "install", "inspect", "stage", "commission", "prepare-appliance", "boot", "serve", "apply", "recover", "status", "health", "stop", "rotate-certificate", "update", "update-stopped", "renew", "renewal":
		out, err := standalone.RunServiceSource(context.Background(), os.Args[1])
		if err != nil {
			os.Exit(77)
		}
		if _, err = io.WriteString(os.Stdout, out); err != nil {
			os.Exit(74)
		}
	default:
		os.Exit(64)
	}
}
