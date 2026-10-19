# Dedicated RAMDISK discovery executor

Source for the finite [D1 design](../../docs/milestones/M2a/D1/EDD.md). Do not run
this checkout as a launcher. Only a separately frozen, reviewed packet and fresh
human approval may execute. Approval receipt files do not grant authority.

The packet contains host.py, lifecycle.py, serial_driver.py, diagnostics.py,
verify_inputs.py, bootstrap_checks.sh and discover.sh. It has no product build,
package, patch, installed boot or full-fixture dispatch path. lifecycle.py remains an unchanged copy of the reviewed canonical PR6 helper.
bootstrap_checks.sh is now a discovery-only fork; the correction manifest binds
its exact source independently of the held full-fixture copy. No suite-wide helper is introduced.

The v1 native attempt is now exhausted. The current discovery-only parser and
collector implement [the captured-output correction](../../docs/milestones/M2a/D1/correction/README.md).
Current source must not be substituted into the frozen v1 packet. Complete
transport and complete mount interpretation are distinct; neither proves product
or installed-state acceptance. All execution still requires a new exact packet.
