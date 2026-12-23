# make check  : every test suite + the offline smoke test + the offline replay (no API keys)
# make replay : the whole method on Northwind through the real phase code, outputs kept
# make demo-gtm : CRM audit, routing, signals and job checks on sample data
# make demo   : the smoke test, outputs kept
# make install-skills : link every skills/* folder into .claude/skills/ so Claude Code finds them
PY ?= python3

.PHONY: check test systems catalog first-batch demo demo-gtm replay install-skills

check: test
	$(PY) tools/check_kit.py
	$(PY) examples/check.py
	$(PY) examples/northwind-demo/replay.py

replay:
	$(PY) examples/northwind-demo/replay.py --keep

test: export GTM_NO_DOTENV = 1
test:
	cd skills/crawford && $(PY) -m pytest -q -p no:cacheprovider tests
	cd skills/calibrated-judge && $(PY) -m pytest -q -p no:cacheprovider tests
	cd skills/win-loss-rewind && $(PY) -m pytest -q -p no:cacheprovider tests
	cd skills/dossier-builder && $(PY) -m pytest -q -p no:cacheprovider tests
	cd skills/dossier-data-auditor && $(PY) -m pytest -q -p no:cacheprovider tests
	for s in crm-outcome-audit lead-routing buying-window automation-reliability; do (cd skills/$$s && $(PY) -m pytest -q -p no:cacheprovider tests) || exit 1; done
	$(PY) ontology/check.py
	$(PY) -m pytest -q -p no:cacheprovider tests systems

# Every system on sample data. Nothing is sent
systems:
	@for f in signal-engine/engine enrichment-waterfall/waterfall campaign-guard/guard reply-agent/reply_agent meeting-handoff/handoff crm-sync/crm_sync learning-loop/scoreboard; do echo "== $$f"; $(PY) systems/$$f.py || exit 1; echo; done

# Ten fictional accounts through the engine, with a reason for each decision
first-batch:
	@$(PY) examples/first-batch/run.py

catalog:
	$(PY) tools/build_catalog.py

# The audit and freshness samples contain faults, so exit code 1 is the expected result.
demo-gtm:
	@echo "== CRM outcome audit"; $(PY) skills/crm-outcome-audit/scripts/audit.py --snapshot skills/crm-outcome-audit/fixtures/snapshot.json --now 2026-01-15T12:00:00Z; test $$? -eq 1
	@echo "\n== Lead routing"; $(PY) skills/lead-routing/scripts/route.py --config skills/lead-routing/fixtures/config.json --leads skills/lead-routing/fixtures/leads.json
	@echo "\n== Buying window"; $(PY) skills/buying-window/scripts/score.py --accounts skills/buying-window/fixtures/accounts.json --today 2026-01-15
	@echo "\n== Job freshness"; $(PY) skills/automation-reliability/scripts/freshness.py --jobs skills/automation-reliability/fixtures/jobs.json --now 2026-01-15T12:00:00Z; test $$? -eq 1

demo:
	$(PY) examples/check.py --keep

install-skills:
	mkdir -p .claude/skills
	for f in skills/*/SKILL.md; do n=$$(basename "$$(dirname "$$f")"); ln -sfn "../../skills/$$n" ".claude/skills/$$n"; done
	@ls .claude/skills/*/SKILL.md
