//go:build vectivium_standalone_source

package standalone

import (
	"strings"
	"testing"
)

func TestEngineConfinement(t *testing.T) {
	c := example(t, "app.example.test")
	config := string(c.files["frontend.cfg"])
	global, _, ok := strings.Cut(config, "\n\n")
	if !ok || global != "global\n    nbthread 1\n    ssl-load-extra-files none\n    zero-warning\n    user _haproxy\n    group _haproxy\n    chroot /var/haproxy" {
		t.Fatalf("missing fixed engine confinement: %q", global)
	}
	for _, change := range []string{"    user _haproxy\n", "    group _haproxy\n", "    chroot /var/haproxy\n", "    zero-warning\n"} {
		old := example(t, "app.example.test")
		old.files["frontend.cfg"] = []byte(strings.Replace(config, change, "", 1))
		b := memory(t)
		b.items[c.id] = old
		if b.save(c) == nil || b.items[c.id] != old {
			t.Fatal("reused or replaced incompatible retained config", change)
		}
	}
}

func TestEngineAdmission(t *testing.T) {
	const account = "_haproxy:*:604:604:HAProxy Daemon:/var/haproxy:/sbin/nologin\n"
	const group = "_haproxy:*:604:\n"
	const other = "wheel:*:0:root\n"
	good := engineIdentity{604, 604, 604}
	if !engineAllowed("root:*:0:0:root:/root:/bin/ksh\n"+account, other+group, 0, func() engineIdentity { return good }) {
		t.Fatal("valid isolated package account refused")
	}
	for _, tc := range []struct {
		user, groups string
		ids          engineIdentity
		entries      int
	}{
		{"", group, good, 0}, {account, "", good, 0},
		{account + account, group, good, 0},
		{account + "+::::::\n", group, good, 0},
		{account, group + "+:::\n", good, 0},
		{account, group + "alias:*:0604:\n", good, 0},
		{account + "other:*:604:1::/:/bin/sh\n", group, good, 0},
		{account + "other:*:8:604::/:/bin/sh\n", group, good, 0},
		{strings.Replace(account, ":604:", ":0:", 1), group, good, 0},
		{strings.Replace(account, "604:604", "604:0", 1), group, good, 0},
		{strings.Replace(account, "/var/haproxy", "/", 1), group, good, 0},
		{strings.Replace(account, "/sbin/nologin", "/bin/sh", 1), group, good, 0},
		{account, group + "alias:*:604:\n", good, 0},
		{account, group + "wheel:*:0:_haproxy\n", good, 0},
		{account, "_haproxy:*:604:other\n", good, 0},
		{account, "_haproxy:*:0:\n", good, 0},
		{account, group, engineIdentity{0, 604, 604}, 0},
		{account, group, engineIdentity{604, 0, 604}, 0},
		{account, group, engineIdentity{604, 604, 0}, 0},
		{account, group, good, 1},
	} {
		if engineAllowed(tc.user, tc.groups, tc.entries, func() engineIdentity { return tc.ids }) {
			t.Errorf("accepted conflicting profile %+v", tc)
		}
	}
}
