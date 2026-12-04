PYTHON ?= .venv/bin/python
MODEL_DIR := pacemakernucleus_3D_code
SIDE ?= 32

.PHONY: test benchmark
test:
	$(PYTHON) -m unittest discover -s $(MODEL_DIR) -p 'test_*.py'

benchmark:
	$(PYTHON) $(MODEL_DIR)/benchmark_grid.py --side $(SIDE) --repeats 5
