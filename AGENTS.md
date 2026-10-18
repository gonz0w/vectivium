# Agent instructions

Read README, docs/AUTHORITY.md, docs/ROADMAP.md, TESTING.md and the pinned
standards adoption before changing this repository. Inspect path/symlinks, Git
status/worktrees, applicable instructions, active tasks/processes and existing
issues/PRs before claiming work. Preserve concurrent work; do not stop fixtures.
This task owns only ReverseProxy. Other suite repositories and Codevium lifecycle
work belong to a separate owner. Do not spawn agents without explicit authorization.

Use one bounded outcome per branch/PR, signed Conventional Commits and author
DCO sign-offs when the existing identity works. Do not create keys/credentials or
change security configuration to make signing pass. Record actual base/head/tree,
checks, cleanup and gaps. Self-review is not independent review. Native/product
acceptance cannot be inferred from portable checks or documents.

HAProxy is the one provisional beta engine. Go management, a narrow privileged
helper, OpenBSD base tools where suitable and official OpenBSD ports for every
extra runtime dependency are direction constraints. Caddy may be reconsidered
only for a recorded material HAProxy feasibility blocker. No silent engine swap.
The beta is not pledged. Pledge patches belong after beta in a separate reusable
patchset repository under gonz0w, only when its name/payload is authorized.

No new software, credentials, keys, VM starts, live listeners, firewall/service
changes, deployment, publication, visibility or license changes are authorized by
this foundation. No contact with external people/groups; no issue/PR/patch in
others' repositories. Published technical standards may be read independently.
New remote creation needs explicit destination and exact payload approval.
Keep all Git remotes absent until that approval. Never infer permission from the
broader suite workflow. Do not change branch/security rules or install CI services.

Write detailed EDD and behavioral TDD at milestone entry, after its prerequisites
are known. Do not prewrite every milestone design. Use documented bounded checks
and reversible local changes. Follow TESTING.md before executing candidate code;
this foundation authorizes offline document checks only, no native/VM experiments.
