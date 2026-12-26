PYTHON ?= python3
CXX ?= c++
CA65 ?= ca65
LD65 ?= ld65
BUILD ?= build
WAD ?= DOOM1.WAD
.PHONY: all
all: $(BUILD)/Nesdoom-v20-family.nes
$(BUILD)/tables.inc: $(WAD) src/convert.py
	mkdir -p "$(BUILD)"
	$(PYTHON) src/convert.py "$(WAD)" "$(BUILD)"
	$(PYTHON) src/heightfiles.py "$(BUILD)"
$(BUILD)/source-lines.txt: $(BUILD)/tables.inc src/source_geometry.py verify/source_view.py
	$(PYTHON) src/source_geometry.py "$(WAD)" "$(BUILD)" > "$(BUILD)/source-geometry.json"
$(BUILD)/lineprofiles: src/lineprofiles.cpp $(BUILD)/source-lines.txt
	$(CXX) -O3 "$<" -o "$@"
$(BUILD)/profile-rle.bin: $(BUILD)/lineprofiles $(BUILD)/source-lines.txt
	"$(BUILD)/lineprofiles" "$(BUILD)" > "$(BUILD)/profile-study.json"
$(BUILD)/profileatlas: src/profileatlas.cpp src/uvsource.hpp $(BUILD)/tables.inc
	$(CXX) -O3 "$<" -o "$@"
$(BUILD)/use-atlas.bin: $(BUILD)/profileatlas $(BUILD)/tables.inc src/useatlas.py
	mkdir -p "$(BUILD)/use-reference"
	cp "$(BUILD)/surface.bin" "$(BUILD)/texture-origin.txt" "$(BUILD)/walls-uv.txt" "$(BUILD)/walluv.bin" "$(BUILD)/use-reference/"
	"$(BUILD)/profileatlas" "$(BUILD)/physics.bin" "$(BUILD)/floorH.txt" "$(BUILD)/ceilH.txt" "$(BUILD)/use-reference" 5 > "$(BUILD)/use-reference/profile-study.json"
	$(PYTHON) src/useatlas.py "$(BUILD)/use-reference" "$(BUILD)" > "$(BUILD)/useatlas.json"
$(BUILD)/region.inc: $(BUILD)/profile-rle.bin $(BUILD)/use-atlas.bin src/enemygraph.py src/losatlas.py src/packregions.py src/pickupatlas.py
	$(PYTHON) src/losatlas.py "$(WAD)" "$(BUILD)" > "$(BUILD)/losatlas.json"
	$(PYTHON) src/pickupatlas.py "$(WAD)" "$(BUILD)" > "$(BUILD)/pickupatlas.json"
	NEAR_BUDGET=192 HEAVY_ROWS=320 UPPER_BUDGET=100000 RISER_BUDGET=100000 PATCH_BUDGET=1024 STRIP_BUDGET=6144 $(PYTHON) src/packregions.py "$(BUILD)" > "$(BUILD)/packing.json"
	$(PYTHON) src/enemygraph.py "$(WAD)" "$(BUILD)" --mobile 12 --nodes 13 > "$(BUILD)/enemygraph.json"
$(BUILD)/tiles-exram-rich.chr: $(BUILD)/region.inc src/tune_art.py verify/source_view.py
	$(PYTHON) src/tune_art.py "$(WAD)" "$(BUILD)" --rich > "$(BUILD)/material-fit.json"
$(BUILD)/hud.inc: src/hud.py $(BUILD)/tiles-exram-rich.chr
	$(PYTHON) src/hud.py "$(WAD)" "$(BUILD)" > "$(BUILD)/hud-generation.json"
$(BUILD)/tiles-exram-hud.chr: $(BUILD)/hud.inc
	@test -f "$@" || $(PYTHON) src/hud.py "$(WAD)" "$(BUILD)" > "$(BUILD)/hud-generation.json"
$(BUILD)/Nesdoom-v20-family-base.nes: src/game.s src/cart.cfg $(BUILD)/region.inc $(BUILD)/hud.inc $(BUILD)/tiles-exram-hud.chr
	$(CA65) -I "$(BUILD)" --bin-include-dir "$(BUILD)" --debug-info -o "$(BUILD)/game.o" src/game.s
	$(LD65) -C src/cart.cfg -m "$(BUILD)/game.map" -Ln "$(BUILD)/game.lbl" -o "$@" "$(BUILD)/game.o"

# V20: source-wall-family geometry and fitted texture dictionary;
# physical source geometry and controller validation remain separate.
.PHONY: v20
v20: $(BUILD)/Nesdoom-v20-family.nes
$(BUILD)/perspective-patches.npz: $(BUILD)/Nesdoom-v20-family-base.nes src/collect_perspective.py verify/source_view.py
	OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 $(PYTHON) src/collect_perspective.py "$(WAD)" "$(BUILD)" "$@" --workers 7 --train 10 --held 4 > "$(BUILD)/perspective-collection.json"
$(BUILD)/Nesdoom-v20-family.nes: $(BUILD)/Nesdoom-v20-family-base.nes $(BUILD)/perspective-patches.npz src/refit_perspective.py
	OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 $(PYTHON) src/refit_perspective.py "$(BUILD)/Nesdoom-v20-family-base.nes" "$(BUILD)" "$(BUILD)/perspective-patches.npz" "$@" "$(BUILD)/perspective-art" --style structured --warm-palette --fixed-family > "$(BUILD)/perspective-fit.json"

# Optional visual experiment only: not the default fidelity candidate.
.PHONY: v20-blue-display-study
v20-blue-display-study: $(BUILD)/Nesdoom-v20-blue-displays.nes
$(BUILD)/Nesdoom-v20-blue-displays.nes: $(BUILD)/Nesdoom-v20-family.nes src/blue_display_art.py
	$(PYTHON) src/blue_display_art.py "$(BUILD)/Nesdoom-v20-family.nes" "$(BUILD)/perspective-art" "$(BUILD)/perspective-patches.npz" "$@" "$(BUILD)/blue-display-study.json"
