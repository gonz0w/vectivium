//go:build openbsd && vectivium_startup_source && vectivium_pair_source && vectivium_guard_source

package startupowner

import (
	"bytes"
	"context"

	"github.com/gonz0w/vectivium/internal/inspectorpair"
)

type preparedFrontend struct {
	config    *heldFile
	control   *inspectorpair.Source
	context   context.Context
	withdrawn bool
}

// prepareFrontend is private, uncalled source. It cannot grant native authority
// or bypass RunSource's unconditional refusal. It admits no caller receipt.
func (h *history) prepareFrontend(ctx context.Context) error {
	if ctx == nil || ctx.Err() != nil || !h.live() || !h.consumed || h.uncertain || h.frontend != nil || !dataProfileRecord(h.record[:]) {
		return h.fail(ErrUnavailable)
	}
	f := &preparedFrontend{context: ctx}
	h.frontend = f // one attempt, including all partial/failed preparation
	listen, err := h.readLocal("frontend-listen", 21)
	if err != nil {
		return err
	}
	candidate, err := inspectorpair.RenderFrontendSource(h.descriptor, h.role, string(listen))
	if err != nil || candidate.Tuple() != h.record {
		return h.fail(ErrUnavailable)
	}
	f.config, err = h.open(h.configDir, "frontend.cfg", false, 0600, false)
	if err != nil {
		return err
	}
	raw, err := h.readLocalHeld(f.config, "frontend.cfg", 32768)
	if err != nil || !bytes.Equal(raw, candidate.Bytes()) {
		return h.fail(ErrUnavailable)
	}
	combined, err := h.readLocal("frontend.pem", 81920)
	if err != nil {
		return err
	}
	cert, key, err := splitFrontendPEM(combined)
	if err != nil {
		return h.fail(err)
	}
	serverPEM, err := h.readLocal("inspector-root.pem", 32768)
	if err != nil {
		return err
	}
	serverDER, err := singleRootPEM(serverPEM)
	if err != nil {
		return h.fail(err)
	}
	clientDER, err := h.readLocal("frontend-root.der", 16384)
	if err != nil {
		return err
	}
	// Actual constructor verifies local role, pins, chains/usage and key. Tests
	// never call this function or substitute a transport/Peer/proof object.
	f.control, err = inspectorpair.NewSource(ctx, inspectorpair.Materials{
		Descriptor: h.descriptor, FrontendRole: h.role,
		CertificatePEM: cert, PrivateKeyPEM: key,
		InspectorRootDER: serverDER, FrontendRootDER: clientDER,
	})
	if err != nil {
		return h.fail(err)
	}
	match, err := f.control.MatchPreparedSource()
	tuple, complete := match.Tuple()
	if err != nil || !complete || tuple != h.record || ctx.Err() != nil || !h.live() {
		// The client deliberately exposes no cleanup-success proof on failure.
		// Its retained original endpoint may be uncertain; retain this writer too.
		h.uncertain = true
		f.withdraw()
		return h.fail(ErrUnavailable)
	}
	// This same protected held file is inherited, never reopened by config name.
	if _, err := f.config.file.Seek(0, 0); err != nil {
		return h.fail(err)
	}
	return nil
}

func (f *preparedFrontend) withdraw() {
	if f == nil {
		return
	}
	f.withdrawn = true
	if f.control != nil {
		f.control.RetireSource()
	}
}

func (h *history) frontendLive() bool {
	f := h.frontend
	return f != nil && !f.withdrawn && f.context != nil && f.context.Err() == nil && f.config != nil && f.config.fd() >= 3
}

// Full source composition, deliberately unreachable from RunSource. The actual
// Aeg DATA receiver owns the final per-request generation/backend barrier.
func runPreparedSource(ctx context.Context) (out error) {
	if ctx == nil || ctx.Err() != nil {
		return ErrUnavailable
	}
	h, err := openHistory()
	if err != nil {
		return ErrUnavailable
	}
	defer func() {
		if h.close() != nil {
			out = ErrUnavailable
		}
	}()
	if h.consumeLocal() != nil || h.prepareFrontend(ctx) != nil || h.launchForeground() != nil {
		return ErrUnavailable
	}
	defer h.frontend.withdraw()
	if h.child.supervise(ctx) != nil {
		return h.fail(ErrUnavailable)
	}
	return nil
}
