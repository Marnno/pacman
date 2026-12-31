MAZE_ZIP    = mazegenerator-00001.zip
LIBS        = libs
WHEEL       = $(LIBS)/mazegenerator-2.1.0-py3-none-any.whl
MAIN        = pac-man.py
CONFIG      = config/config.json
EXCLUDE     = .venv,$(LIBS),prototype

.PHONY: install run debug clean fclean lint lint-strict

$(WHEEL): $(MAZE_ZIP)
	mkdir -p $(LIBS)
	unzip -o -j $(MAZE_ZIP) '*.whl' -d $(LIBS)
	touch $@

install: $(WHEEL)
	uv sync --reinstall-package mazegenerator

run: $(WHEEL)
	uv run python $(MAIN) $(CONFIG)

debug: $(WHEEL)
	uv run python -m pdb $(MAIN) $(CONFIG)

clean:
	find . -name "__pycache__" -type d -prune -exec rm -rf {} +
	rm -rf .mypy_cache .pytest_cache

fclean: clean
	rm -rf .venv $(LIBS)

lint: $(WHEEL)
	uv run flake8 . --exclude $(EXCLUDE)
	uv run mypy . --exclude '\.venv|$(LIBS)|prototype' --warn-return-any \
		--warn-unused-ignores --ignore-missing-imports \
		--disallow-untyped-defs --check-untyped-defs

lint-strict: $(WHEEL)
	uv run flake8 . --exclude $(EXCLUDE)
	uv run mypy . --exclude '\.venv|$(LIBS)|prototype' --strict
