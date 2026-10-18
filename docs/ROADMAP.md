# Roadmap and milestone entry policy

| Milestone | Scope | Entry | Exit |
| --- | --- | --- | --- |
| M0 Foundation | Local requirements, boundaries, source pins and gates | Approved local direction | Consistency checks and signed/DCO foundation receipt; no product claim |
| M1 Exact-package feasibility | One release/architecture, official dependency closure, protocol/TLS/cert/rc experiments | Target and fixture authorization; write M1 EDD/TDD | G01 plus engine decision and measured budgets; remaining protocol/recovery results recorded |
| M2 Control and persistence | Canonical model, Go management/helper, generation journal and base ACME lifecycle | M1 passes; write M2 EDD/TDD and threat/recovery design | G02, G04–G07 against implementation |
| M3 Console and attachments | BSD Classic operator workflows, WAF/DNS/perimeter contracts, independent installation | M2 contracts stable; write M3 EDD/TDD | G08–G10 and protocol regression G03 |
| M4 Homelab beta | Bounded native soak, upgrade/restore/remove and operational docs | G01–G11 evidence reviewed, lab separately authorized | G12 owner acceptance; beta explicitly not pledged |
| M5 Post-beta hardening | Reusable pledge patchset feasibility and reproducible official-port integration | Beta accepted; separate repo name/payload and work approved | Independent sandbox regression/security evidence; no retroactive beta claim |
| M6 Open-source release | Final licensing, provenance, support/security docs, release payload | Homelab validation and explicit public license/visibility/publication approval | Reviewed immutable release with source/license obligations satisfied |

These are high-level milestones, not completed features. Write the detailed EDD
and independently specified behavioral TDD only when entering the next milestone.
Each design names acceptance IDs, exact target/toolchain, budgets, privilege and
storage effects, recovery, evidence capture and cleanup. Resolve contradictions
before execution. Acceptance IDs can be refined in review, never deleted to
convert a failed run to success. No other suite project or Codevium work is owned
by this roadmap. Auth attachment remains optional later; upstream h3 and HA are
uncommitted future directions requiring separate requirements.
