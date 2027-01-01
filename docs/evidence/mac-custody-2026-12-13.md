# Shared Mac custody observation, 2026-12-13

The lead recorded a reboot after the October
[B1 retained-artifact hold](../milestones/M2a/B1-retained/README.md). Cam
confirmed that this is the same Mac that hosted the four Aervium test
groups. The reboot resolves whether those four original October process
incarnations could still be running.

The frozen hold was recorded in commit `751701f` on October 21 local time
(October 22 UTC). The lead observed `kern.boottime` as
`1795447217` seconds and `694610` microseconds, corresponding to
November 23 at 15:20:17 UTC. A separate `last -1 reboot` observation
reported November 23 at 08:20 local time. These are observations from the
same Mac, with host continuity supplied by Cam. The October hold and its
records remain unchanged.

The lead also observed Darwin 27.3.0 on arm64, 18 physical CPUs and
137,438,953,472 bytes of physical memory. The project and `.tools`
destinations reported the same filesystem with 689,974,144 KiB available.
A filtered process inventory showed two concurrent QEMU workloads. These
are point-in-time observations and do not identify their owners or reserve
capacity for Vectivium.

Current custody and admission remain open. No fresh reservation or run
directory, current writer or descriptor clearance, host-limit proof, or
controller replay was established. No fixture was signaled or inspected,
and no denied observation was retried. The reboot does not restore lost
signal rights or authorize reuse of retained state.

The [diskless controller design](../design/mac-boot-controller.md) describes
the remaining independent evidence and review. No media acquisition, guest
boot, credential creation or native test occurred in this observation.
