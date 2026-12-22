ifeq ($(OS),Windows_NT)
  PY ?= .venv/Scripts/python
else
  PY ?= .venv/bin/python
endif

.PHONY: all fetch stage map merge validate coverage report site check-ontology accept-ontology test venv

all:
	$(PY) -m scripts.run all

fetch stage map merge validate coverage report site check-ontology accept-ontology:
	$(PY) -m scripts.run $@

test:
	$(PY) -m pytest -q tests profile_kg/llm_mitigation/tests profile_kg/llm_profile/tests

venv:
	python -m venv .venv
	$(PY) -m pip install -r requirements.txt
	$(PY) -m pip install -e profile_kg/llm_mitigation
	$(PY) -m pip install -e profile_kg/llm_profile
