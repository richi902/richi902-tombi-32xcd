PYTHON ?= python3
DISC ?= original/TOMBI.CUE
EXTRACT ?= generated/disc
PHASE0B_PRIVATE ?= /Volumes/Privat/Projects/tombi-phase0b-private/reproduction
GEOMETRY_OUT ?= $(PHASE0B_PRIVATE)/geometry
VIEWER_OUT ?= $(PHASE0B_PRIVATE)/viewer
REF_ROOT ?= /Volumes/TombiPhase0B/Tombi-Decomp
REF_PYTHON ?= reference/phase0b-emu-venv/bin/python

.PHONY: test inventory extract resources streams audio transitions pressure sources budget safety verify provenance analyze phase0b-geometry phase0b-streaming phase0b-viewer phase0b-reference-audit phase0b-runtime phase0b-verify phase0b-static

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

# These targets reuse Phase-0 metadata; no repeated disc extraction is required.
# Converted resources and images must stay OUTSIDE this repository, in fresh paths.
phase0b-geometry:
	$(PYTHON) tools/phase0b_geometry.py --disc "$(EXTRACT)" --private-out "$(GEOMETRY_OUT)"
phase0b-streaming:
	$(PYTHON) tools/phase0b_streaming.py --fs "$(EXTRACT)"
phase0b-viewer:
	$(PYTHON) tools/geometry_viewer.py --root "$(GEOMETRY_OUT)" --output "$(VIEWER_OUT)" --report reports/geometry/viewer.json
phase0b-reference-audit:
	$(PYTHON) tools/reference_build.py audit --reference "$(REF_ROOT)" --extracted "$(EXTRACT)"
phase0b-runtime:
	$(REF_PYTHON) tools/phase0b_runtime.py capture --reference "$(REF_ROOT)" --extracted "$(EXTRACT)" --frames 300
phase0b-verify:
	$(PYTHON) tools/verify_phase0b.py --geometry-private "$(GEOMETRY_OUT)" --disc "$(EXTRACT)"
phase0b-static:
	$(MAKE) phase0b-geometry
	$(MAKE) phase0b-streaming
	$(MAKE) phase0b-viewer

# Native rendering prototype. SH_PREFIX and MD_PREFIX may be absolute tool prefixes.
.PHONY: phase1a phase1a-original phase1a-test
phase1a:
	$(PYTHON) tools/build_phase1a.py
phase1a-original:
	$(PYTHON) tools/build_phase1a.py --original --disc "$(EXTRACT)"
phase1a-test:
	$(PYTHON) -m unittest discover -s tests -p test_phase1a.py -v

.PHONY: phase1b phase1b-test
phase1b:
	$(PYTHON) tools/build_phase1b.py
phase1b-test:
	$(PYTHON) -m unittest discover -s tests -p test_phase1b.py -v

.PHONY: phase1b2 phase1b2-test
phase1b2:
	$(PYTHON) tools/build_phase1b2.py
phase1b2-test:
	$(PYTHON) -m unittest discover -s tests -p test_phase1b2.py -v

# Native R3 service and private ISO9660 fixtures; normal-int BASE stays separate.
.PHONY: phase1b3 phase1b3-original phase1b3-test phase1b3-check
SECURITY ?= build/phase1b2/base/TOMBI-P1B2-BASE.32x
phase1b3:
	$(PYTHON) tools/build_phase1b3.py --security "$(SECURITY)"
phase1b3-original:
	$(PYTHON) tools/build_phase1b3.py --security "$(SECURITY)" --original --disc "$(EXTRACT)"
phase1b3-test:
	$(PYTHON) -m unittest discover -s tests -p test_phase1b3.py -v
phase1b3-check:
	$(PYTHON) tools/check_phase1b3.py build/phase1b3/synthetic
	$(PYTHON) tools/check_phase1b3.py build/phase1b3/original-private

.PHONY: phase1b3-private-test
phase1b3-private-test:
	$(PYTHON) tools/check_phase1b3_host.py build/phase1b3/original-private

.PHONY: phase1b3-emulator phase1b3-repro
phase1b3-emulator:
	$(PYTHON) tools/check_phase1b3_emulator.py build/phase1b3/synthetic
phase1b3-repro:
	$(PYTHON) tools/check_phase1b3_repro.py --security "$(SECURITY)"
	$(PYTHON) tools/check_phase1b3_repro.py --security "$(SECURITY)" --original
