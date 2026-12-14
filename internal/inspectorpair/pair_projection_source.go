//go:build vectivium_pair_source

// SPDX-License-Identifier: BSD-3-Clause
package inspectorpair

// pairProjection is detached configuration data, never peer or readiness authority.
type pairProjection struct {
	Version    uint8
	Profile    string
	Generation string
	Routes     []pairRoute
}
type pairRoute struct {
	ID, PublicName, PolicyPin string
	PublicPort                uint16
	FrontendPeers             []string
	// InspectorAddress/Port are CONTROL only, including AGPAIR1.
	InspectorAddress, InspectorName string
	InspectorPort                   uint16
	DataAddress                     string
	DataPort                        uint16
	ServerAnchor, FrontendAnchor    [32]byte
}

func (d *pairDescriptor) pairProjection() (pairProjection, error) {
	if d == nil || len(d.data) == 0 || len(d.data) > 8192 {
		return pairProjection{}, errDescriptor
	}
	c := cursor{data: d.data}
	version, generation, profile, err := descriptorHeader(&c)
	if err != nil {
		return pairProjection{}, errDescriptor
	}
	out := pairProjection{Version: version, Profile: profile, Generation: generation}
	n := c.u8()
	for i := 0; i < n; i++ {
		r := pairRoute{ID: c.str8(32), PublicName: c.str16(253), PublicPort: uint16(c.u16())}
		r.PolicyPin = string(c.take(64))
		peers := c.u8()
		for j := 0; j < peers; j++ {
			r.FrontendPeers = append(r.FrontendPeers, c.str16(253))
		}
		r.InspectorAddress = c.str8(45)
		r.InspectorPort = uint16(c.u16())
		if version == 2 {
			r.DataAddress = c.str8(45)
			r.DataPort = uint16(c.u16())
		}
		r.InspectorName = c.str16(253)
		copy(r.ServerAnchor[:], c.take(32))
		copy(r.FrontendAnchor[:], c.take(32))
		out.Routes = append(out.Routes, r)
	}
	if c.bad || c.at != len(d.data)-22 || n < 1 || n > 8 {
		return pairProjection{}, errDescriptor
	}
	return out, nil
}
