PYTHON ?= python3
CA65 ?= ca65
LD65 ?= ld65
BUILD ?= build
WAD ?= DOOM1.WAD

# All variants get independent tables, a symbol file and a linker map.
# Regenerate them on every build to prevent mixing IWADs or regions.
LIT = sectors-lit sectors-lit-pal sectors-test-lit sectors-test-lit-pal
MMC3 = sectors sectors-pal sectors-test sectors-test-pal $(LIT)
NROM = detail pal lab classic testcart testcart-pal
CARTS = $(MMC3) $(NROM)
DIAGS = sectors-test sectors-test-pal sectors-test-lit sectors-test-lit-pal testcart testcart-pal
FRONTENDS = $(foreach v,FRONTEND OTHER_FRONTEND THIRD_FRONTEND,$(if $($(v)),"$($(v))"))
.PHONY: all $(CARTS) verify $(addprefix verify-,$(CARTS))
.PHONY: replays chips chips-lit nrom-replays nrom-chips check-map check-map-lit arc verify-arc

# Older releases generated NROM symbols at the top level. Update the matching
# debug files as a set so the ROM inspector can check this copy, too.
all: sectors
	cp "$(BUILD)/sectors/game.lbl" "$(BUILD)/sectors/game.map" "$(BUILD)/sectors/constants.inc" "$(BUILD)/"
	cp "$(BUILD)/sectors/Nesdoom.nes" "$(BUILD)/Nesdoom.nes"

# The original, self-contained game needs neither an IWAD nor map conversion.
arc:
	ARC_BUILD="$(BUILD)/arc" PYTHON="$(PYTHON)" CA65="$(CA65)" LD65="$(LD65)" sh arc/build.sh

verify-arc: arc
	BUILD="$(BUILD)" PYTHON="$(PYTHON)" sh check/verify_arc.sh

$(CARTS): DIR = $(BUILD)/$@
$(CARTS): REGION = $(if $(filter pal %-pal,$@),-D PAL)
$(CARTS): LIGHTS = $(filter $(LIT),$@)
$(CARTS): TEST = $(if $(filter $(DIAGS),$@),-D DIAGNOSTIC)
$(CARTS): IS_MMC3 = $(filter $(MMC3),$@)
$(CARTS): SRC = $(if $(IS_MMC3),src/portals/main.s,$(if $(filter classic,$@),src/game.s,src/detail.s))
$(CARTS): CONFIG = $(if $(IS_MMC3),src/portals/cart.cfg,src/cart.cfg)
$(CARTS): DEFINES = $(if $(IS_MMC3),-D SECTORS,$(if $(filter-out classic,$@),-D DETAIL))
$(CARTS):
	mkdir -p "$(DIR)"
	$(if $(IS_MMC3),\
		$(PYTHON) src/build_sectors.py "$(WAD)" "$(DIR)" $(if $(LIGHTS),--lights),\
		$(PYTHON) src/convert.py $(if $(filter lab,$@),--lab,"$(WAD)") "$(DIR)" $(if $(filter-out classic,$@),--detail))
	$(if $(TEST),$(PYTHON) verify/testcart.py "$(DIR)" --generate)
	$(CA65) $(DEFINES) $(REGION) $(TEST) $(if $(LIGHTS),-D HANGAR_LIGHTS) -I src -I "$(DIR)" --bin-include-dir "$(DIR)" \
		-g -o "$(DIR)/game.o" $(SRC)
	$(LD65) -C $(CONFIG) -m "$(DIR)/game.map" -Ln "$(DIR)/game.lbl" \
		-o "$(DIR)/Nesdoom.nes" "$(DIR)/game.o"

verify: verify-sectors
verify-sectors: sectors
verify-sectors-pal: sectors-pal
verify-sectors-lit: sectors-lit
verify-sectors-lit-pal: sectors-lit-pal
verify-sectors verify-sectors-pal verify-sectors-lit verify-sectors-lit-pal:
	$(PYTHON) verify/sector_verify.py "$(BUILD)/$<" $(FRONTENDS)

verify-detail: detail
verify-pal: pal
verify-lab: lab
verify-detail verify-pal verify-lab:
	$(PYTHON) verify/detail.py "$(BUILD)/$<" $(FRONTENDS)

verify-classic: classic
	$(PYTHON) verify/cartridge.py "$(BUILD)/classic/Nesdoom.nes"
	$(PYTHON) verify/validation.py "$(BUILD)/classic" "$(FRONTEND)" $(if $(OTHER_FRONTEND),"$(OTHER_FRONTEND)")

verify-testcart: testcart detail
verify-testcart-pal: testcart-pal pal
verify-sectors-test: sectors-test sectors
verify-sectors-test-pal: sectors-test-pal sectors-pal
verify-sectors-test-lit: sectors-test-lit sectors-lit
verify-sectors-test-lit-pal: sectors-test-lit-pal sectors-lit-pal
$(addprefix verify-,$(DIAGS)):
	$(PYTHON) verify/testcart.py "$(BUILD)/$<" $(FRONTENDS)

# Hardware-independent check of every walk position and all 256 headings.
check-map: sectors
check-map-lit: sectors-lit
check-map check-map-lit:
	$(CC) -std=c11 -Wall -O3 $(OPENMP) verify/portal_check.c -o "$(BUILD)/portal-check$(patsubst check-map%,%,$@)"
	"$(BUILD)/portal-check$(patsubst check-map%,%,$@)" "$(BUILD)/$</Nesdoom.nes"

replays: sectors sectors-pal
nrom-replays: detail pal
replays nrom-replays:
	$(PYTHON) verify/fm2.py "$(BUILD)/$</Nesdoom.nes" "$(BUILD)/$</Hangar.fm2"
	$(PYTHON) verify/fm2.py "$(BUILD)/$(word 2,$^)/Nesdoom.nes" "$(BUILD)/$(word 2,$^)/Hangar.fm2"
	$(if $(filter replays,$@),$(PYTHON) verify/fm2.py "$(BUILD)/sectors/Nesdoom.nes" "$(BUILD)/sectors/Hangar-29.fm2" --full)
	$(if $(filter replays,$@),$(PYTHON) verify/fm2.py "$(BUILD)/sectors-pal/Nesdoom.nes" "$(BUILD)/sectors-pal/Hangar-29.fm2" --full)

chips: sectors sectors-pal
chips-lit: sectors-lit sectors-lit-pal
nrom-chips: detail pal
chips chips-lit nrom-chips:
	$(PYTHON) verify/cartridge.py "$(BUILD)/$</Nesdoom.nes" --split
	$(PYTHON) verify/cartridge.py "$(BUILD)/$(word 2,$^)/Nesdoom.nes" --split
