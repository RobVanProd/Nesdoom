PYTHON ?= python3
CXX ?= c++
CA65 ?= ca65
LD65 ?= ld65
BUILD ?= build
WAD ?= DOOM1.WAD
.PHONY: all
all: $(BUILD)/Nesdoom-v10-pickups.nes
$(BUILD)/tables.inc: $(WAD) src/convert.py
	mkdir -p "$(BUILD)"
	$(PYTHON) src/convert.py "$(WAD)" "$(BUILD)"
	$(PYTHON) src/heightfiles.py "$(BUILD)"
$(BUILD)/profileatlas: src/profileatlas.cpp src/uvsource.hpp $(BUILD)/tables.inc
	$(CXX) -O3 "$<" -o "$@"
$(BUILD)/profile-rle.bin: $(BUILD)/profileatlas $(BUILD)/tables.inc
	"$(BUILD)/profileatlas" "$(BUILD)/physics.bin" "$(BUILD)/floorH.txt" "$(BUILD)/ceilH.txt" "$(BUILD)" 5 > "$(BUILD)/profile-study.json"
$(BUILD)/phasestudy: src/phasestudy.cpp src/uvsource.hpp $(BUILD)/profile-rle.bin
	$(CXX) -O3 "$<" -o "$@"
$(BUILD)/patchmap.bin: $(BUILD)/phasestudy
	"$(BUILD)/phasestudy" "$(BUILD)/physics.bin" "$(BUILD)/floorH.txt" "$(BUILD)/ceilH.txt" "$(BUILD)" > "$(BUILD)/phase-study.json"
$(BUILD)/region.inc: $(BUILD)/profile-rle.bin $(BUILD)/patchmap.bin src/losatlas.py src/packregions.py src/pickupatlas.py
	$(PYTHON) src/losatlas.py "$(WAD)" "$(BUILD)" > "$(BUILD)/losatlas.json"
	$(PYTHON) src/pickupatlas.py "$(WAD)" "$(BUILD)" > "$(BUILD)/pickupatlas.json"
	NEAR_BUDGET=320 HEAVY_ROWS=384 UPPER_BUDGET=100 RISER_BUDGET=200 PATCH_BUDGET=256 $(PYTHON) src/packregions.py "$(BUILD)" > "$(BUILD)/packing.json"
$(BUILD)/tiles-exram-rich.chr: $(BUILD)/region.inc src/tune_art.py verify/source_view.py
	$(PYTHON) src/tune_art.py "$(WAD)" "$(BUILD)" --rich > "$(BUILD)/material-fit.json"
$(BUILD)/Nesdoom-v10-pickups.nes: src/game.s src/cart.cfg $(BUILD)/region.inc $(BUILD)/tiles-exram-rich.chr
	$(CA65) -I "$(BUILD)" --bin-include-dir "$(BUILD)" --debug-info -o "$(BUILD)/game.o" src/game.s
	$(LD65) -C src/cart.cfg -m "$(BUILD)/game.map" -Ln "$(BUILD)/game.lbl" -o "$@" "$(BUILD)/game.o"
