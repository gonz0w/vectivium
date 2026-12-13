//go:build vectivium_standalone_source

package standalone

import (
	"strconv"
	"strings"
)

const engineUser = "_haproxy"

type engineIdentity struct {
	uid, primary, group uint32
}

// The HAProxy package owns this account. Require a unique local assignment,
// no other members or supplementary groups, and agreement with the IDs libc
// resolves for the names HAProxy will use. Never repair an existing account.
func engineAllowed(passwd, groups string, entries int, resolve func() engineIdentity) bool {
	if entries != 0 || strings.ContainsAny(passwd+groups, "\x00\r") {
		return false
	}
	foundUser, foundGroup := false, false
	for line := range strings.SplitSeq(passwd, "\n") {
		if line == "" || strings.HasPrefix(line, "#") {
			continue
		}
		f := strings.Split(line, ":")
		if len(f) != 7 || strings.HasPrefix(f[0], "+") || strings.HasPrefix(f[0], "-") {
			return false
		}
		uid, eu := strconv.ParseUint(f[2], 10, 32)
		gid, eg := strconv.ParseUint(f[3], 10, 32)
		if eu != nil || eg != nil {
			return false
		}
		if f[0] == engineUser || uid == 604 || gid == 604 {
			if foundUser || f[0] != engineUser || uid != 604 || gid != 604 ||
				f[5] != "/var/haproxy" || f[6] != "/sbin/nologin" {
				return false
			}
			foundUser = true
		}
	}
	for line := range strings.SplitSeq(groups, "\n") {
		if line == "" || strings.HasPrefix(line, "#") {
			continue
		}
		f := strings.Split(line, ":")
		if len(f) != 4 || strings.HasPrefix(f[0], "+") || strings.HasPrefix(f[0], "-") {
			return false
		}
		gid, err := strconv.ParseUint(f[2], 10, 32)
		if err != nil {
			return false
		}
		if f[0] == engineUser || gid == 604 {
			if foundGroup || f[0] != engineUser || gid != 604 || f[3] != "" {
				return false
			}
			foundGroup = true
		}
		for member := range strings.SplitSeq(f[3], ",") {
			if strings.TrimSpace(member) == engineUser {
				return false
			}
		}
	}
	// Refuse nonlocal entries and ambiguity before invoking libc.
	return foundUser && foundGroup && resolve() == (engineIdentity{604, 604, 604})
}
