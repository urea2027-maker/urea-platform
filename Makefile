# Requiere make y bash (en Windows: Git Bash con make instalado).
SHELL := bash

.PHONY: init sync build build-front build-back status

init:
	git submodule update --init --recursive
	$(MAKE) sync

sync:
	bash scripts/sync.sh

build:
	bash scripts/build.sh all

build-front:
	bash scripts/build.sh front

build-back:
	bash scripts/build.sh back

status:
	bash scripts/status.sh
