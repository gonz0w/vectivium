//go:build vectivium_standalone_source

package standalone

import (
	"context"
	"os"
	"os/exec"
	"path/filepath"
	"strings"
	"testing"
	"time"
)

// Exercise the dispatch with intercepted rc.subr, identity and helper calls.
// This never invokes rcctl, a service, a real supervisor or a signal.
func TestServiceDispatch(t *testing.T) {
	raw, err := os.ReadFile("../../packaging/openbsd/vectivium.rc")
	if err != nil {
		t.Fatal(err)
	}
	const base = ". /etc/rc.d/rc.subr"
	const stub = `
while getopts "dfq" opt; do
	case "$opt" in d) _RC_DEBUG=-d;; f) _RC_FORCE=-f;; q) _RC_QUIET=-q;; *) exit 1;; esac
done
shift $((OPTIND-1))
daemon_flags=${FLAGS:-}
pkg_scripts=${SERVICES:-vectivium}
mockid() { echo "${USERID:-0}"; }
sleep() { wait; }
rc_cmd() {
	[ "$1" = check ] && [ "$rc_usercheck" = NO ] || { echo "unsafe dispatch" >> "$LOG"; exit 1; }
	rc_check
}
helper() {
	if [ "$STATUS" = delayed ] && [ "$1" = status ]; then
		[ -s "$LOG" ] || return 1
		echo "VWCTL1 owned-running"
		return 0
	fi
	echo "$1" >> "$LOG"
	case "$1" in
		stop) return "${STOP:-0}" ;;
		status) echo "VWCTL1 ${STATUS:-owned-running}"; return "${RESULT:-0}" ;;
		*) return 1 ;;
	esac
}
daemon=helper
`
	if strings.Count(string(raw), base) != 1 {
		t.Fatal("missing interception point")
	}
	script := strings.NewReplacer(base, stub, "/usr/bin/id", "mockid", "/etc/rc.d/vectivium", "mockstart").Replace(string(raw))
	dir := t.TempDir()
	if err := os.WriteFile(filepath.Join(dir, "mockstart"), []byte("#!/bin/sh\necho \"start-script $*\" >> \"$LOG\"\n"), 0700); err != nil {
		t.Fatal(err)
	}
	for _, tc := range []struct {
		action, env, calls string
		ok                 bool
	}{
		{"stop", "STATUS=retiring", "stop", true},
		{"stop", "STOP=77", "stop", false},
		{"stop", "FUNCS_ONLY=1", "", false},
		{"stop", "SERVICES=haproxy", "stop", true},
		{"restart", "STOP=1", "stop", false},
		{"-f -q restart", "", "stop\nstart-script -f -q start", true},
		{"start", "FLAGS=NO", "", false},
		{"start", "SERVICES=other", "", false},
		{"-f start", "SERVICES=other", "status", true},
		{"start", "", "status", true},
		{"start", "STATUS=delayed", "boot", true},
		{"setup", "STATUS=delayed", "commission", true},
		{"start", "SERVICES=haproxy vectivium", "", false},
		{"setup", "SERVICES=haproxy", "", false},
		{"check", "", "status", true},
		{"check", "RESULT=1", "status", false},
		{"check", "STATUS=retiring", "status", false},
		{"stop", "USERID=604", "", false},
		{"restart", "USERID=604", "", false},
		{"check", "USERID=604", "", false},
		{"reload", "", "", false},
		{"stop extra", "", "", false},
	} {
		t.Run(tc.action+"/"+tc.env, func(t *testing.T) {
			log := filepath.Join(t.TempDir(), "calls")
			ctx, cancel := context.WithTimeout(context.Background(), 2*time.Second)
			defer cancel()
			cmd := exec.CommandContext(ctx, "/bin/ksh", append([]string{"-c", script, "vectivium"}, strings.Fields(tc.action)...)...)
			cmd.Env = []string{"PATH=" + dir, "LOG=" + log}
			if tc.env != "" {
				cmd.Env = append(cmd.Env, tc.env)
			}
			output, err := cmd.CombinedOutput()
			calls, readErr := os.ReadFile(log)
			if ctx.Err() != nil || (err == nil) != tc.ok || (readErr != nil && !os.IsNotExist(readErr)) || strings.TrimSpace(string(calls)) != tc.calls {
				t.Fatalf("calls %q, result %v, output %q", calls, err, output)
			}
		})
	}
}
