PYTHON ?= python3
STANDARDS_DIR ?= $(HOME)/DEV/Suite-Standards

.PHONY: verify standards-check
verify: storage-git-check
	$(PYTHON) -B tools/temper/run_retained.py verify -- $(PYTHON) tools/verify.py

standards-check:
	$(PYTHON) -B tools/temper/run_retained.py standards-check -- $(PYTHON) tools/verify.py --standards-dir "$(STANDARDS_DIR)"

.PHONY: storage-preflight storage-image-preflight storage-git-check
storage-preflight:
	python3 tools/storage_preflight.py
storage-image-preflight:
	@test -n "$(IMAGE_OUTPUT_BUDGET_BYTES)" -a -n "$(IMAGE_PEAK_BYTES)" || { echo "Reviewed image budget and peak required" >&2; exit 1; }
	python3 tools/storage_preflight.py --image --image-budget-bytes "$(IMAGE_OUTPUT_BUDGET_BYTES)" --image-peak-bytes "$(IMAGE_PEAK_BYTES)"
storage-git-check:
	python3 tools/storage_guard.py staged --repo .
	python3 tools/storage_guard.py tree --repo .
