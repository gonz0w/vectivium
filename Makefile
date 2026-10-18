PYTHON ?= python3
STANDARDS_DIR ?= $(HOME)/DEV/Suite-Standards

.PHONY: verify standards-check
verify:
	$(PYTHON) tools/verify.py

standards-check:
	$(PYTHON) tools/verify.py --standards-dir "$(STANDARDS_DIR)"
