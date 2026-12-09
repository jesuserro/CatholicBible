# SPDX-License-Identifier: Apache-2.0
UV := uv
GITLEAKS := $(or $(wildcard .tools/bin/gitleaks),gitleaks)
OSV_SCANNER := $(or $(wildcard .tools/bin/osv-scanner),osv-scanner)

.PHONY: check
check:
	$(UV) sync --locked
	$(UV) run --no-sync ruff format --check
	$(UV) run --no-sync ruff check
	$(UV) run --no-sync ty check
	$(UV) run --no-sync pyright
	$(UV) run --no-sync pytest
	git diff --check
	git diff --cached --check
	@version="$$( $(GITLEAKS) version )" && test "$$version" = "8.30.1"
	$(GITLEAKS) git --redact=100 --ignore-gitleaks-allow --no-banner .
	@version="$$( $(OSV_SCANNER) --version )" && printf '%s\n' "$$version" | grep -Fxq 'osv-scanner version: 2.7.1'
	$(OSV_SCANNER) scan source --lockfile=uv.lock --all-vulns
