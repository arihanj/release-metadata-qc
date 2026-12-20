PY ?= python
RELEASE ?= sample_data/messy_album

.PHONY: install check test app

install:
	$(PY) -m pip install -r requirements.txt

check:
	$(PY) -m qc $(RELEASE)

test:
	$(PY) -m pytest --cov=qc --cov-report=term-missing

app:
	$(PY) -m streamlit run app.py
