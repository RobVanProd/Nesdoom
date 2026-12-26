PYTHON ?= python3
CA65 ?= ca65
LD65 ?= ld65
BUILD ?= build
WAD ?= DOOM1.WAD

.PHONY: all verify
all: $(BUILD)/Nesdoom-v2-quality.nes

$(BUILD)/tables.inc: $(WAD) src/convert.py
	mkdir -p "$(BUILD)"
	$(PYTHON) src/convert.py "$(WAD)" "$(BUILD)"

$(BUILD)/Nesdoom-v2-quality.nes: $(BUILD)/tables.inc src/game.s src/cart.cfg
	$(CA65) -I "$(BUILD)" --bin-include-dir "$(BUILD)" --debug-info -o "$(BUILD)/game.o" src/game.s
	$(LD65) -C src/cart.cfg -m "$(BUILD)/game.map" -Ln "$(BUILD)/game.lbl" -o "$@" "$(BUILD)/game.o"

verify: all
	$(PYTHON) verify/validate_quality.py "$(BUILD)" "$(FRONTEND)" $(if $(OTHER_FRONTEND),"$(OTHER_FRONTEND)")
