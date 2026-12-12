PYTHON ?= .venv/bin/python
TECTONIC ?= tectonic
RUNTIME_PYTHON ?= $(PYTHON)

.PHONY: test replicate followup figures notebooks bibliography manuscript main supplement combined word slides release archive
test:
	$(PYTHON) -m unittest discover -s tests -v

replicate:
	PYTHONPATH=. $(PYTHON) scripts/replicate.py
	PYTHONPATH=. $(PYTHON) scripts/temporal_census.py

followup:
	PYTHONPATH=. $(PYTHON) scripts/followup_census.py
	PYTHONPATH=. $(PYTHON) scripts/verify_followup.py

figures:
	PYTHONPATH=. $(PYTHON) scripts/figures.py

notebooks:
	PYTHONPATH=. $(PYTHON) scripts/notebooks.py

bibliography:
	mkdir -p manuscript/build
	cd manuscript && $(TECTONIC) --keep-intermediates --keep-logs -o build main.tex

manuscript:
	mkdir -p manuscript/build manuscript/releases supplementary
	cd manuscript && for input in main supplement complete summary poster verification_report; do $(TECTONIC) --keep-intermediates --keep-logs -o build "$$input.tex" || exit; done
	cp manuscript/build/main.pdf manuscript/manuscript.pdf
	cp manuscript/build/supplement.pdf supplementary/supplementary.pdf
	cp manuscript/build/main.pdf manuscript/releases/Boolean_Network_Partition_Identifiability_v0.3.pdf
	cp manuscript/build/supplement.pdf manuscript/releases/Supplementary_Mathematics_v0.3.pdf
	cp manuscript/build/complete.pdf manuscript/releases/Complete_Research_Paper_v0.3.pdf
	cp manuscript/build/summary.pdf manuscript/releases/Research_Summary_v0.3.pdf
	cp manuscript/build/poster.pdf manuscript/releases/Symposium_Poster_v0.3.pdf
	cp manuscript/build/verification_report.pdf manuscript/releases/Verification_Report_v0.3.pdf

main supplement combined:
	mkdir -p manuscript/build manuscript/releases
	cd manuscript && $(TECTONIC) --keep-intermediates --keep-logs -o build $(if $(filter combined,$@),complete,$@).tex

slides:
	scripts/build_slides.sh

word:
	$(RUNTIME_PYTHON) scripts/word_export.py

archive:
	$(PYTHON) scripts/archive.py

release: figures manuscript word archive
