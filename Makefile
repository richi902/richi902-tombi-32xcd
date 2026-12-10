PYTHON ?= python3
DISC ?= original/TOMBI.CUE
EXTRACT ?= generated/disc

.PHONY: test inventory extract resources streams audio transitions pressure sources budget safety verify provenance analyze

test:
	$(PYTHON) -m unittest discover -s tests -v
inventory:
	$(PYTHON) tools/analyze_disc.py "$(DISC)" --out reports/disc
# Extraction refuses to overwrite an existing resource. Use a fresh EXTRACT path.
extract:
	$(PYTHON) tools/analyze_disc.py "$(DISC)" --out reports/disc --extract "$(EXTRACT)"
resources:
	$(PYTHON) tools/analyze_resources.py "$(EXTRACT)" --manifest reports/disc/files.json --out reports/resources
streams:
	$(PYTHON) tools/analyze_streams.py "$(EXTRACT)" --out reports/streams
audio:
	$(PYTHON) tools/analyze_audio.py --input "$(EXTRACT)/SOUND" --output reports/audio
transitions:
	$(PYTHON) tools/analyze_transitions.py "$(EXTRACT)"
pressure:
	$(PYTHON) tools/summarize_resource_pressure.py
sources:
	$(PYTHON) tools/audit_sources.py
budget:
	$(PYTHON) tools/check_memory_budget.py --csv reports/memory_budget.csv
safety:
	$(PYTHON) tools/check_repository.py --out reports/REPOSITORY_SAFETY.json
verify:
	$(PYTHON) tools/verify_reproducibility.py
provenance:
	$(PYTHON) tools/write_provenance.py
analyze:
	$(MAKE) inventory
	$(MAKE) sources
	$(MAKE) resources
	$(MAKE) streams audio transitions pressure budget
	$(MAKE) safety
