# Requires: Python >= 3.11, Ollama running locally with the models listed in config/experiment.yaml.
PY ?= python

install:
	$(PY) -m pip install -e ".[dev]"

test:
	PYTHONPATH=src $(PY) -m pytest -q --cov=src/vigenere_squad/tools --cov-fail-under=70

reproduce:
	$(PY) scripts/reproduce.py

reproduce-small:
	$(PY) scripts/reproduce.py --small

.PHONY: install test reproduce reproduce-small