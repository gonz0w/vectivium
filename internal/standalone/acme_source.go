//go:build vectivium_standalone_source

package standalone

import (
	"context"
	"errors"
	"fmt"
	"strings"
	"time"

	"github.com/gonz0w/vectivium/internal/plan"
)

const certificateAttempts = "/var/db/vectivium/maintenance/certificate-attempts"

// Certificate slots plus authenticated update inputs share5MiB INSIDE the
// existing48MiB file-data allowance, not an additional disk/runtime cap.
const maintenanceReserve = 5 * 1024 * 1024

// Only the actual native owner can report this after its original parents and
// inherited output-writer lifetime are terminal. It is not a credential verdict.
var errACMERefused = errors.New("certificate acquisition refused cleanly")

// Selection/configuration alone cannot enlarge ordinary startup. Only the
// actual initial input producer calls this, while the original4s is live.
func initialAcquisitionEnd(origin, now time.Time) (time.Time, error) {
	if origin.IsZero() || now.Before(origin) || !now.Before(origin.Add(4*time.Second)) {
		return time.Time{}, ErrUnavailable
	}
	return origin.Add(120 * time.Second), nil
}

type acmeFiles struct {
	base           string
	client, server []byte
}

// Only actual parsed model/policy data and a bounded retained slot determine
// stock-tool configuration. No arbitrary command/path/listener is accepted.
func (p *certificatePolicy) acmeConfiguration(model []byte, slot int) (*acmeFiles, error) {
	if p == nil || p.Mode != "acme-http-01" || len(p.Domains) == 0 || slot < 1 || slot > maxGenerations {
		return nil, ErrUnavailable
	}
	m, e := plan.ParseStandaloneSource(model)
	if e != nil {
		return nil, ErrUnavailable
	}
	address, e := m.HTTP01Address()
	if e != nil {
		return nil, ErrUnavailable
	}
	raw := fmt.Sprintf("%s/%02d", certificateAttempts, slot)
	client := fmt.Sprintf("authority vectivium {\n api url \"%s\"\n account key \"/etc/vectivium/standalone/maintenance/account.pem\"\n}\ndomain vectivium {\n domain name %s\n", p.IssuerDirectory, p.Domains[0])
	if len(p.Domains) > 1 {
		client += " alternative names { " + strings.Join(p.Domains[1:], " ") + " }\n"
	}
	client += fmt.Sprintf(" domain key \"/etc/vectivium/standalone/maintenance/domain.pem\"\n domain full chain certificate \"%s/chain.pem\"\n challengedir \"%s/public/challenges\"\n sign with vectivium\n}\n", raw, raw)
	server := fmt.Sprintf("chroot \"%s/public\"\nprefork 1\nserver \"%s\" {\n listen on \"%s\" port 80\n no log\n no syslog\n no banner\n", raw, p.Domains[0], address)
	for _, domain := range p.Domains[1:] {
		server += fmt.Sprintf(" alias \"%s\"\n", domain)
	}
	server += " location \"/.well-known/acme-challenge/*\" {\n  root \"/challenges\"\n  request strip 2\n }\n location \"*\" { block return 404 }\n}\n"
	if len(client) > 32768 || len(server) > 32768 {
		return nil, ErrUnavailable
	}
	return &acmeFiles{base: raw, client: []byte(client), server: []byte(server)}, nil
}

// The actual root owner implements these leaves. The coordinator is shared by
// initial provisioning and renewal; tests intercept leaves, never create keys.
type acmeProducer interface {
	claimACME(*certificatePolicy, []byte) (*acmeFiles, error)
	runACME(context.Context, *acmeFiles) error
	readACME(*acmeFiles) ([]byte, error)
	finishACME(*acmeFiles, []byte) error
	refuseACME(*acmeFiles) error
	quarantine()
}

func produceACME(ctx context.Context, b acmeProducer, p *certificatePolicy, model []byte) ([]byte, error) {
	if ctx == nil || ctx.Err() != nil || p == nil || p.Mode != "acme-http-01" {
		return nil, ErrUnavailable
	}
	f, e := b.claimACME(p, model)
	if e != nil {
		return nil, ErrUnavailable
	}
	// From the durable claim onward partial keys/files/actors must be retained.
	if ctx.Err() != nil {
		b.quarantine()
		return nil, ErrUnavailable
	}
	runErr := b.runACME(ctx, f)
	if runErr == errACMERefused && ctx.Err() == nil {
		if b.refuseACME(f) == nil {
			return nil, errACMERefused // retain the still-valid serving generation
		}
	}
	if runErr != nil || ctx.Err() != nil {
		b.quarantine()
		return nil, ErrUnavailable
	}
	public, e := b.readACME(f)
	if e != nil || ctx.Err() != nil || b.finishACME(f, public) != nil {
		b.quarantine()
		return nil, ErrUnavailable
	}
	return public, nil
}
