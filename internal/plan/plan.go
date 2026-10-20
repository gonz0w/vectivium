// Package plan compiles an unprivileged offline preview, never admitted configuration.
package plan

import (
	"bytes"
	"encoding/json"
	"fmt"
	"io"
	"net/netip"
	"path"
	"regexp"
	"sort"
	"strconv"
	"strings"
	"unicode/utf8"
)

const maxBytes = 65536

type model struct {
	Version  int      `json:"version"`
	Listener listener `json:"listener"`
	Routes   []route  `json:"routes"`
	Pools    []pool   `json:"pools"`
}
type listener struct {
	Address     string `json:"address"`
	Certificate string `json:"certificate"`
}
type route struct {
	Host       string `json:"host"`
	Pool       string `json:"pool"`
	Inspection string `json:"inspection"`
}
type pool struct {
	Name    string     `json:"name"`
	Servers []string   `json:"servers"`
	TLS     backendTLS `json:"tls"`
}
type backendTLS struct {
	ServerName string `json:"server_name"`
	CAFile     string `json:"ca_file"`
}

var identifier = regexp.MustCompile(`^[a-z][a-z0-9_]{0,31}$`)
var fileRef = regexp.MustCompile(`^/[A-Za-z0-9_./-]+$`)
var fieldName = regexp.MustCompile(`^[a-z][a-z0-9_]*$`)

// Compile accepts only the preview schema. It does not access referenced files or
// assert that the exact target HAProxy package will admit or safely serve it.
func Compile(r io.Reader) ([]byte, error) {
	data, err := io.ReadAll(io.LimitReader(r, maxBytes+1))
	if err != nil {
		return nil, fmt.Errorf("read model: %w", err)
	}
	if len(data) > maxBytes {
		return nil, fmt.Errorf("model exceeds %d bytes", maxBytes)
	}
	if !utf8.Valid(data) {
		return nil, fmt.Errorf("model is not UTF-8")
	}
	pre := json.NewDecoder(bytes.NewReader(data))
	pre.UseNumber()
	if err := tokens(pre, 0); err != nil {
		return nil, err
	}
	if _, err := pre.Token(); err != io.EOF {
		return nil, fmt.Errorf("trailing JSON or malformed input")
	}
	var m model
	d := json.NewDecoder(bytes.NewReader(data))
	d.DisallowUnknownFields()
	if err := d.Decode(&m); err != nil {
		return nil, fmt.Errorf("model schema: %w", err)
	}
	if err := validate(&m); err != nil {
		return nil, err
	}
	return render(m), nil
}

// Token preflight rejects ambiguities that encoding/json's struct decoder accepts.
func tokens(d *json.Decoder, depth int) error {
	if depth > 8 {
		return fmt.Errorf("JSON nesting exceeds depth 8")
	}
	t, err := d.Token()
	if err != nil {
		return fmt.Errorf("JSON token: %w", err)
	}
	if t == nil {
		return fmt.Errorf("explicit null is unsupported")
	}
	delim, ok := t.(json.Delim)
	if !ok {
		return nil
	}
	switch delim {
	case '{':
		seen := map[string]bool{}
		for d.More() {
			k, err := d.Token()
			if err != nil {
				return err
			}
			key, ok := k.(string)
			if !ok || !fieldName.MatchString(key) || seen[key] {
				return fmt.Errorf("duplicate or invalid JSON key")
			}
			seen[key] = true
			if err := tokens(d, depth+1); err != nil {
				return err
			}
		}
	case '[':
		for d.More() {
			if err := tokens(d, depth+1); err != nil {
				return err
			}
		}
	default:
		return fmt.Errorf("unexpected JSON delimiter")
	}
	_, err = d.Token()
	return err
}

func dns(s string) bool {
	if len(s) == 0 || len(s) > 253 {
		return false
	}
	for _, label := range strings.Split(s, ".") {
		if len(label) == 0 || len(label) > 63 || label[0] == '-' || label[len(label)-1] == '-' {
			return false
		}
		for _, c := range label {
			if !(c >= 'a' && c <= 'z' || c >= '0' && c <= '9' || c == '-') {
				return false
			}
		}
	}
	return true
}

func ascii(s string) bool {
	for i := 0; i < len(s); i++ {
		if s[i] > 127 {
			return false
		}
	}
	return true
}

func safeFile(s string) bool {
	return len(s) > 1 && len(s) <= 512 && fileRef.MatchString(s) && path.Clean(s) == s
}

func endpoint(s string, backend bool) (netip.AddrPort, error) {
	a, err := netip.ParseAddrPort(s)
	if err != nil || a.Port() == 0 || a.Addr().Zone() != "" || a.Addr().Is4In6() {
		return netip.AddrPort{}, fmt.Errorf("endpoint requires unscoped numeric IP and nonzero port")
	}
	if a.Addr().IsMulticast() || backend && a.Addr().IsUnspecified() {
		return netip.AddrPort{}, fmt.Errorf("unsafe endpoint address")
	}
	return a, nil
}

func validate(m *model) error {
	if m.Version != 1 {
		return fmt.Errorf("preview model version must be 1")
	}
	frontend, err := endpoint(m.Listener.Address, false)
	if err != nil {
		return fmt.Errorf("listener: %w", err)
	}
	m.Listener.Address = frontend.String()
	if !safeFile(m.Listener.Certificate) {
		return fmt.Errorf("unsafe or missing certificate file reference")
	}
	if len(m.Pools) < 1 || len(m.Pools) > 32 || len(m.Routes) < 1 || len(m.Routes) > 64 {
		return fmt.Errorf("requires 1..32 pools and 1..64 routes")
	}
	pools := map[string]bool{}
	for i := range m.Pools {
		p := &m.Pools[i]
		if !identifier.MatchString(p.Name) || pools[p.Name] {
			return fmt.Errorf("invalid or duplicate pool identifier")
		}
		pools[p.Name] = true
		if !ascii(p.TLS.ServerName) {
			return fmt.Errorf("TLS identity must be ASCII DNS")
		}
		p.TLS.ServerName = strings.ToLower(p.TLS.ServerName)
		if !dns(p.TLS.ServerName) || !safeFile(p.TLS.CAFile) {
			return fmt.Errorf("pool %s requires explicit TLS DNS identity and CA reference", p.Name)
		}
		if len(p.Servers) < 1 || len(p.Servers) > 16 {
			return fmt.Errorf("pool %s requires 1..16 servers", p.Name)
		}
		seen := map[string]bool{}
		for j, s := range p.Servers {
			backend, err := endpoint(s, true)
			if err != nil {
				return fmt.Errorf("pool %s: %w", p.Name, err)
			}
			wildcardLoopback := frontend.Addr().IsUnspecified() && backend.Addr().IsLoopback() &&
				frontend.Addr().Is4() == backend.Addr().Is4() && frontend.Port() == backend.Port()
			if backend == frontend || wildcardLoopback {
				return fmt.Errorf("backend points to its own frontend listener")
			}
			canonical := backend.String()
			if seen[canonical] {
				return fmt.Errorf("duplicate backend address")
			}
			seen[canonical] = true
			p.Servers[j] = canonical
		}
		sort.Strings(p.Servers)
	}
	hosts := map[string]bool{}
	used := map[string]bool{}
	for i := range m.Routes {
		r := &m.Routes[i]
		if !ascii(r.Host) {
			return fmt.Errorf("route hostname must be ASCII DNS")
		}
		r.Host = strings.ToLower(r.Host)
		if !dns(r.Host) || hosts[r.Host] {
			return fmt.Errorf("invalid or duplicate route hostname")
		}
		hosts[r.Host] = true
		if !pools[r.Pool] {
			return fmt.Errorf("route refers to unknown pool")
		}
		used[r.Pool] = true
		if r.Inspection != "none" {
			return fmt.Errorf("preview requires explicit inspection=none; required WAF is unsupported")
		}
	}
	if len(used) != len(pools) {
		return fmt.Errorf("unused pool")
	}
	sort.Slice(m.Routes, func(i, j int) bool { return m.Routes[i].Host < m.Routes[j].Host })
	sort.Slice(m.Pools, func(i, j int) bool { return m.Pools[i].Name < m.Pools[j].Name })
	return nil
}

func render(m model) []byte {
	var b strings.Builder
	b.WriteString("# Vectivium preview; native validation and admission required.\ndefaults\n    mode http\n    timeout connect 5s\n    timeout client 30s\n    timeout server 30s\n\nfrontend public\n")
	fmt.Fprintf(&b, "    bind %s ssl crt %s ssl-min-ver TLSv1.2 alpn h2,http/1.1\n", m.Listener.Address, m.Listener.Certificate)
	b.WriteString("    http-request deny deny_status 400 unless { req.hdr_cnt(host) eq 1 }\n")
	a, _ := netip.ParseAddrPort(m.Listener.Address)
	port := strconv.Itoa(int(a.Port()))
	names := make([]string, len(m.Routes))
	for i, r := range m.Routes {
		names[i] = fmt.Sprintf("host_%03d", i)
		fmt.Fprintf(&b, "    acl %s req.hdr(host),lower -m str %s %s:%s\n", names[i], r.Host, r.Host, port)
	}
	fmt.Fprintf(&b, "    http-request deny deny_status 404 unless %s\n", strings.Join(names, " or "))
	for i, r := range m.Routes {
		fmt.Fprintf(&b, "    use_backend pool_%s if %s\n", r.Pool, names[i])
	}
	for _, p := range m.Pools {
		fmt.Fprintf(&b, "\nbackend pool_%s\n", p.Name)
		for i, s := range p.Servers {
			fmt.Fprintf(&b, "    server s%03d %s ssl verify required ca-file %s sni str(%s) verifyhost %s check check-sni %s alpn http/1.1\n", i, s, p.TLS.CAFile, p.TLS.ServerName, p.TLS.ServerName, p.TLS.ServerName)
		}
	}
	return []byte(b.String())
}
