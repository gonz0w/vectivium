# Dedicated RAMDISK discovery executor

Source for the finite [D1 design](../../docs/milestones/M2a/D1/EDD.md). Do not run
this checkout as a launcher. Only a separately frozen, reviewed packet and fresh
human approval may execute. Approval receipt files do not grant authority.

The packet contains host.py, lifecycle.py, serial_driver.py, diagnostics.py,
verify_inputs.py, bootstrap_checks.sh and discover.sh. It has no product build,
package, patch, installed boot or full-fixture dispatch path. lifecycle.py and
bootstrap_checks.sh are unchanged copies of reviewed canonical PR6 helpers;
keep the source hash correspondence explicit. No suite-wide helper is introduced.
