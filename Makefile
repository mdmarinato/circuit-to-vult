PYTHON ?= python
NGSPICE ?= ngspice
REPORT_DIR ?= build/verification

.PHONY: verify test smoke spice standalone
verify: test smoke spice standalone

test:
	$(PYTHON) -m unittest discover -s tests -v

smoke:
	$(PYTHON) scripts/smoke_test.py

spice:
	mkdir -p "$(REPORT_DIR)"
	$(PYTHON) scripts/verify_rc_spice.py --ngspice "$(NGSPICE)" --report "$(REPORT_DIR)/rc-spice.json"

standalone:
	@set -eu; work=$$(mktemp -d); trap 'rm -rf "$$work"' EXIT; \
	$(PYTHON) scripts/build_lab.py --compiler node_modules/.bin/vultc --output "$$work/monotron.html"; \
	cmp monotron.html "$$work/monotron.html"
