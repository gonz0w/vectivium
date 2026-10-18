package main

import (
	"fmt"
	"github.com/gonz0w/vectivium/internal/plan"
	"io"
	"os"
)

func run(args []string, in io.Reader, out, errOut io.Writer) int {
	if len(args) != 1 || (args[0] != "check" && args[0] != "render") {
		fmt.Fprintln(errOut, "usage: vectivium check|render < model.json")
		return 2
	}
	candidate, err := plan.Compile(in)
	if err != nil {
		fmt.Fprintln(errOut, "model rejected:", err)
		return 1
	}
	if args[0] == "check" {
		candidate = []byte("model valid; native validation pending\n")
	}
	if _, err := out.Write(candidate); err != nil {
		fmt.Fprintln(errOut, "output failed:", err)
		return 1
	}
	return 0
}
func main() { os.Exit(run(os.Args[1:], os.Stdin, os.Stdout, os.Stderr)) }
