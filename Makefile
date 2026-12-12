# SPDX-License-Identifier: Apache-2.0
UV := uv
GITLEAKS := $(or $(wildcard .tools/bin/gitleaks),gitleaks)
OSV_SCANNER := $(or $(wildcard .tools/bin/osv-scanner),osv-scanner)
TAPLO := $(or $(wildcard .tools/bin/taplo),taplo)
ACTIONLINT := $(or $(wildcard .tools/bin/actionlint),actionlint)
AUTHORED_TOML := pyproject.toml .project.toml docs/sources.toml docs/catalogue-sources.toml

.PHONY: check check-main unit db-check audit catalogue
check: check-main
	$(MAKE) db-check

check-main:
	@version="$$( $(TAPLO) --version )" && test "$$version" = "taplo 0.10.0"
	$(TAPLO) check $(AUTHORED_TOML)
	$(TAPLO) fmt --check $(AUTHORED_TOML)
	@version="$$( $(ACTIONLINT) -version )" && printf '%s\n' "$$version" | grep -Fxq '1.7.12'
	$(ACTIONLINT) .github/workflows/check.yml
	$(UV) sync --locked
	$(UV) run --no-sync ruff format --check src tests scripts
	$(UV) run --no-sync ruff check src tests scripts
	$(UV) run --no-sync ty check src tests scripts
	$(UV) run --no-sync pyright src tests scripts
	$(MAKE) unit
	git diff --check
	git diff --cached --check
	@version="$$( $(GITLEAKS) version )" && test "$$version" = "8.30.1"
	$(GITLEAKS) git --redact=100 --ignore-gitleaks-allow --no-banner \
		--log-opts='--full-history --all --diff-filter=tuxdb --diff-merges=first-parent' .
	@version="$$( $(OSV_SCANNER) --version )" && printf '%s\n' "$$version" | grep -Fxq 'osv-scanner version: 2.7.1'
	$(OSV_SCANNER) scan source --lockfile=uv.lock --all-vulns

unit:
	$(UV) run --no-sync pytest -m "not database"

db-check:
	$(UV) run --no-sync pytest -m database

audit:
	@PYTHONPATH=src $(UV) run --no-sync python -m sacra73.audit

catalogue:
	PYTHONPATH=src $(UV) run --no-sync python -m sacra73.catalogue
