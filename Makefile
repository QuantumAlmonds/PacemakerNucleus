PYTHON ?= .venv/bin/python
MODEL_DIR := pacemakernucleus_3D_code
SIDE ?= 32

.PHONY: test benchmark
test: grid-test
	$(PYTHON) -m unittest discover -s $(MODEL_DIR) -p 'test_*.py'

benchmark:
	$(PYTHON) $(MODEL_DIR)/benchmark_grid.py --side $(SIDE) --repeats 5

.PHONY: example grid-test
example:
	$(PYTHON) -m interval_grid.circle_example

grid-test:
	$(PYTHON) -m unittest interval_grid.test_grid

MYPY ?= $(abspath .venv/bin/mypy)
.PHONY: typecheck
typecheck:
	$(MYPY) --config-file mypy.ini interval_grid
	cd $(MODEL_DIR) && MYPYPATH=.. $(MYPY) --config-file ../mypy.ini .
	cd analysis && $(MYPY) --config-file ../mypy.ini .
