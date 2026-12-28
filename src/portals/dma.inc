; The two DMA pages are already in internal RAM. Assemble the sprite
; stores twice in an MMC3 bank so they can use absolute addresses in
; either one, with no 256-byte staging copy through cartridge RAM.
.segment "OAMCODE"
.scope APage
oam=$0200
.include "actors.inc"
.include "automap.inc"
.endscope
.scope BPage
oam=$0700
.include "actors.inc"
.include "automap.inc"
.endscope
.segment "CODE"

drawMap = APage::drawMap
statusLeft = APage::statusLeft
statusRight = APage::statusRight

initDMA:
hideSprites:
 lda #60
 jsr switch8
 jsr APage::hideSprites
 jmp BPage::hideSprites

; The transfer IRQ returns only after NMI has latched the previous
; OAM and nametable. Until then the CPU may compute geometry freely,
; but both DMA pages belong to the PPU pipeline.
getDMA:
 lda queued
 bne getDMA
 lda #60
 jsr switch8
 lda visibleOam
 eor #(2 ^ 7)
 sta pendingOam
 rts

drawSprites:
 jsr getDMA
 cmp #2
 bne :+
 jsr APage::sprites
 jmp APage::trim
: jsr BPage::sprites
 jmp BPage::trim

meta:
 lda pendingOam
 cmp #2
 bne :+
 jmp APage::meta
: jmp BPage::meta

mapSprites:
 lda pendingOam
 cmp #2
 bne :+
 jmp APage::mapSprites
: jmp BPage::mapSprites
