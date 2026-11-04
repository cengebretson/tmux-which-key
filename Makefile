PYTHON ?= python3
TMUX_BIN ?= tmux
TMP_INIT ?= /tmp/tmux-which-key-init-test.tmux

.PHONY: test unit validate generated-init build shellcheck smoke clean

test: unit validate generated-init shellcheck smoke

unit:
	$(PYTHON) -m unittest discover -s tests -p test_build.py

validate:
	$(PYTHON) plugin/build.py --validate config.example.yaml

generated-init:
	@tmp=$$(mktemp); \
	trap 'rm -f "$$tmp"' EXIT HUP INT TERM; \
	$(PYTHON) plugin/build.py config.example.yaml "$$tmp"; \
	diff -u plugin/init.example.tmux "$$tmp"

build:
	$(PYTHON) plugin/build.py config.example.yaml $(TMP_INIT)

shellcheck:
	@if command -v shellcheck >/dev/null 2>&1; then \
		shellcheck plugin.sh.tmux; \
	else \
		echo "shellcheck not installed; skipping"; \
	fi

smoke:
	TMUX_BIN="$(TMUX_BIN)" $(PYTHON) -m unittest discover -s tests -p test_tmux.py

clean:
	rm -f $(TMP_INIT)
