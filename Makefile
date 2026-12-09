PYTHON ?= python3
NODE ?= node
SCAN_REPORT ?= build/degraded-scans.json

.PHONY: verify
verify:
	$(PYTHON) scripts/prepare_reference.py
	$(NODE) scripts/check_falstad_oscillator.cjs
	$(PYTHON) scripts/check_bmc011.py
	$(PYTHON) -m unittest discover -s tests -v
	mkdir -p "$(dir $(SCAN_REPORT))"
	$(PYTHON) scripts/check_degraded_scans.py "$(SCAN_REPORT)"
	$(PYTHON) scripts/check_examples.py
	$(PYTHON) scripts/build_lab.py --check --compiler node_modules/.bin/vultc
	$(PYTHON) scripts/check_studio.py
