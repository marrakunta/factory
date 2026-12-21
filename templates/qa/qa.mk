# QA targets, the same in every product (factory docs/process/ci-time.md rules 9-11, ADR 0021).
# QA-owned (zone `tools`): the product's Makefile does `include qa/qa.mk` and may set, BEFORE the include:
#   QA_PREPARE   targets to run first, e.g. `build` when the QA servers serve the built app
#   QA_PW        the Playwright command for QA's own config (default: npx from the repo root)
#   QA_VITEST    the vitest command for qa/sim/ (default: npx from the repo root)
#   QA_LAST_RUN  Playwright's .last-run.json (default: test-results/, Playwright's default outputDir)
# A PR that sets any QA_ variable or edits the include gets the full review (factory next_step.py).
#
#   make qa                the whole QA suite: browser scenarios, then scenarios on the virtual clock
#   make qa SPEC=010       only spec 010's scenarios (titles carry `@S010-A1`); SPEC=008|010 for two
#   make qa-near           only the specs this branch changes against origin/main
#   make qa-sim            only the virtual-clock scenarios (qa/sim/, seconds)
#   make qa PW_WORKERS=1   one browser test at a time, as CI runs it
#
# Outside CI the browser scenarios run four at a time; timing scenarios can fail under that load, so the
# failed ones run again one at a time and only that second result counts. CI keeps one test per shard.

PW_WORKERS ?= $(if $(CI),1,4)
QA_PW ?= npx playwright test -c qa/playwright.qa.config.ts
QA_VITEST ?= npx vitest run -c qa/vitest.qa.config.ts
QA_PREPARE ?=
QA_GREP = $(if $(SPEC),--grep "@S($(SPEC))-")
# Specs this branch changes against origin/main, as `008|010`.
NEAR_SPECS = $(shell git diff --name-only origin/main... -- specs 2>/dev/null | sed -n 's|^specs/\([0-9][0-9][0-9]\)-.*|\1|p' | sort -u | paste -sd'|' -)
QA_HAS_SIM = $(shell find qa/sim -name '*.sim.ts' 2>/dev/null | head -1)
# qa_run: $(1) filter flags for both runs, $(2) first-run-only flags. qa_sim: $(1) a vitest `-t` filter (a regex too).
# The re-run takes only $(1): a first-run flag such as --pass-with-no-tests would let an empty failed list
# (servers or globalSetup broke before any test) pass. With no failed test recorded, the failure stands.
QA_LAST_RUN ?= test-results/.last-run.json
qa_failed_recorded = python3 -c "import json,sys; sys.exit(0 if json.load(open('$(QA_LAST_RUN)')).get('failedTests') else 1)" 2>/dev/null
qa_run = $(QA_PW) --workers=$(PW_WORKERS) $(1) $(2) || { [ "$(PW_WORKERS)" != "1" ] && $(qa_failed_recorded) && echo "Failed under $(PW_WORKERS) workers: running those again one at a time" && $(QA_PW) --workers=1 --last-failed $(1); }
qa_sim = $(if $(QA_HAS_SIM),$(QA_VITEST) --passWithNoTests $(1),true)

.PHONY: qa qa-near qa-sim

qa: $(QA_PREPARE)
	@if [ "$$(python3 qa/tools/trace.py --live-count)" -gt 0 ]; then \
		$(call qa_run,$(QA_GREP)); \
	else \
		$(QA_PW) $(QA_GREP) --pass-with-no-tests; \
	fi
	$(call qa_sim,$(if $(SPEC),-t "@S($(SPEC))-"))
	python3 qa/tools/trace.py
	python3 qa/tools/test_smells.py --all

# While building: only the scenarios of the specs this branch touches. The full `make qa` runs once,
# on the head that will be merged.
qa-near: $(QA_PREPARE)
	@test -n "$(NEAR_SPECS)" || { echo "No spec file changed against origin/main. Name the spec: make qa SPEC=010"; exit 1; }
	$(call qa_run,--grep "@S($(NEAR_SPECS))-",--pass-with-no-tests)
	$(call qa_sim,-t "@S($(NEAR_SPECS))-")

qa-sim:
	$(call qa_sim,$(if $(SPEC),-t "@S($(SPEC))-"))
