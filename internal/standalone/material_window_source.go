//go:build vectivium_standalone_source

package standalone

import (
	"bytes"
	"crypto/tls"
	"crypto/x509"
	"encoding/pem"
	"time"
)

// Only timestamps survive admission. The leaf sets the renewal threshold.
// Every required certificate constrains the usable lifetime of the service.
type materialWindow struct {
	from, until        time.Time
	renewAt, nextCheck time.Time
}

func (w *materialWindow) include(cert *x509.Certificate, now time.Time) bool {
	if cert == nil || now.Before(cert.NotBefore) || !now.Before(cert.NotAfter) {
		return false
	}
	if w.until.IsZero() {
		w.from, w.until = cert.NotBefore, cert.NotAfter
		w.renewAt = renewalThreshold(cert)
		return true
	}
	if cert.NotBefore.After(w.from) {
		w.from = cert.NotBefore
	}
	if cert.NotAfter.Before(w.until) {
		w.until = cert.NotAfter
	}
	return true
}

func (w materialWindow) current(now time.Time) bool {
	return !w.until.IsZero() && !now.Before(w.from) && now.Before(w.until)
}

func (w materialWindow) limit(end time.Time) time.Time {
	if w.until.Before(end) {
		return w.until
	}
	return end
}

// Check the wall clock even in manual mode and between scheduled checks.
func (w *materialWindow) renew(now time.Time, automatic bool) (bool, error) {
	if !w.current(now) {
		return false, ErrUnavailable
	}
	if !automatic || now.Before(w.nextCheck) {
		return false, nil
	}
	w.nextCheck = w.limit(now.Add(time.Hour))
	if now.Before(w.renewAt) {
		if w.renewAt.Before(w.nextCheck) {
			w.nextCheck = w.renewAt
		}
		return false, nil
	}
	return true, nil
}

func (w *materialWindow) validate(c *candidate, frontendRoots []byte, now time.Time) error {
	if c == nil {
		return ErrUnavailable
	}
	*w = materialWindow{}
	raw := c.files["public.pem"]
	if !materialShape(raw, true) {
		return ErrUnavailable
	}
	cert, e := tls.X509KeyPair(raw, raw)
	if e != nil || len(cert.Certificate) < 1 || len(cert.Certificate) > 8 {
		return ErrUnavailable
	}
	var prior *x509.Certificate
	for i, der := range cert.Certificate {
		parsed, e := x509.ParseCertificate(der)
		if e != nil || !w.include(parsed, now) {
			return ErrUnavailable
		}
		if i == 0 {
			serverUsage := len(parsed.ExtKeyUsage) == 0
			for _, usage := range parsed.ExtKeyUsage {
				serverUsage = serverUsage || usage == x509.ExtKeyUsageServerAuth || usage == x509.ExtKeyUsageAny
			}
			if parsed.IsCA || len(parsed.UnknownExtKeyUsage) != 0 || !serverUsage {
				return ErrUnavailable
			}
			for _, name := range c.names {
				if parsed.VerifyHostname(name) != nil {
					return ErrUnavailable
				}
			}
		}
		if prior != nil && prior.CheckSignatureFrom(parsed) != nil {
			return ErrUnavailable
		}
		prior = parsed
	}
	if len(frontendRoots) > 0 && w.includeRoots(frontendRoots, now) != nil {
		return ErrUnavailable
	}
	for name, raw := range c.files {
		if len(name) >= 5 && name[:5] == "root_" && w.includeRoots(raw, now) != nil {
			return ErrUnavailable
		}
	}
	return nil
}

func (w *materialWindow) includeRoots(raw []byte, now time.Time) error {
	if !materialShape(raw, false) {
		return ErrUnavailable
	}
	count := 0
	for len(bytes.TrimSpace(raw)) != 0 {
		raw = bytes.TrimSpace(raw)
		block, rest := pem.Decode(raw)
		if block == nil || block.Type != "CERTIFICATE" || len(block.Headers) != 0 || !bytes.HasPrefix(raw, []byte("-----BEGIN CERTIFICATE-----")) || bytes.Count(raw[:len(raw)-len(rest)], []byte("-----BEGIN ")) != 1 {
			return ErrUnavailable
		}
		ca, e := x509.ParseCertificate(block.Bytes)
		count++
		if e != nil || count > 8 || !ca.IsCA || ca.KeyUsage&x509.KeyUsageCertSign == 0 || !w.include(ca, now) {
			return ErrUnavailable
		}
		raw = rest
	}
	if count == 0 {
		return ErrUnavailable
	}
	return nil
}
