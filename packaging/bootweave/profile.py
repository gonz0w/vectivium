# SPDX-License-Identifier: LicenseRef-All-Rights-Reserved
"""Vectivium-owned consumer configuration; no Bootweave/runtime import or effects."""
import re


def site_configuration(architecture, package_name, supervisor_sha256):
    """Select the existing stopped setup, using the exact reviewed built helper.

    This is configuration only: it authenticates nothing and cannot install or
    enable a service. Bootweave validates its generic package-entry-v1 contract.
    """
    if architecture not in ("amd64", "arm64"):
        raise ValueError("unsupported source architecture")
    if not isinstance(package_name, str) or not re.fullmatch(r"vectivium-[0-9][A-Za-z0-9+_.-]*\.tgz", package_name):
        raise ValueError("exact Vectivium package required")
    if not isinstance(supervisor_sha256, str) or not re.fullmatch(r"[0-9a-f]{64}", supervisor_sha256):
        raise ValueError("exact built supervisor digest required")
    return {"architecture": architecture, "root_package": package_name,
            "setup": {"package": package_name,
                      "path": "/usr/local/libexec/vectivium-supervisor",
                      "sha256": supervisor_sha256,
                      "arguments": ["prepare-appliance"]}}
