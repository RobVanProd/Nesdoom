; Hangar with sector heights. Standard MMC3 banking, NES CPU and PPU.
.setcpu "6502"
.segment "HEADER"
.byte $4e,$45,$53,$1a,32,2,$41,$08,0,0,7,0
.ifdef PAL
.byte 1,0,0,1
damageMask=$58
.else
.byte 0,0,0,1
damageMask=$38
.endif
.include "constants.inc"
.include "frame.inc"
.include "state.inc"
.segment "GEOMETRY"
.incbin "banks.bin",0,4*8192
; Runtime drawing code at $8000 replaces the empty slots kept for
; banks 4 and 12 in the map and lookup-table packer.
.segment "GAME"
.incbin "banks.bin",5*8192,7*8192
.segment "TABLES"
.incbin "banks.bin",13*8192,42*8192
BANK_WORLD = 55
.segment "MATERIALS"
.incbin "banks.bin",56*8192,4*8192
BANK_UPLOAD = 61
.segment "CODE"
reset:
 sei
 cld
 ldx #$40
 stx $4017
 ldx #$ff
 txs
 inx
 stx $2000
 stx $2001
 stx $4010
 stx $4015
 stx $e000
 stx $a000
 lda #$80
 sta $a001
 bit $2002
: bit $2002
 bpl :-
 lda #0
 tax
: .repeat 8,I
 sta $100*I,x
 .endrepeat
 .repeat 32,I
 sta $6000+$100*I,x
 .endrepeat
 inx
 bne :-
 ; The MMC3 fixes the final 8 KiB at $E000. Reset must take control
 ; there before using the switchable $C000 slot (see the reset stub).
 ldx #7
: stx $8000
 lda bankInit,x
 sta $8001
 dex
 bpl :-
 bit $2002
: bit $2002
 bpl :-
 jsr initTitle
 lda #$b0
 sta front
 sta $2000
titleLoop:
 lda nmic
 cmp prevnmi
 beq titleLoop
 sta prevnmi
 ldx inputWrite
 dex
 txa
 and #queueMask
 tax
 lda pressQueue,x
 and #$10
 beq titleLoop
 lda inputWrite
 sta inputRead
 lda #0
 sta $2001
 ; Select the in-game sprites in the high pattern table.
 ldx #2
: stx $8000
 lda bankGame-2,x
 sta $8001
 inx
 cpx #6
 bne :-
 lda #7
 sta visibleOam
 jsr initGame
 jsr fresh
 inc games
 inc mode
 cli
: lda nmic
 cmp prevnmi
 beq :-
tick:
 lda #1
 sta proof
 inc simtick
 bne :+
 inc sim_hi
: jsr inputs
 lda #255
 sta onScreen
 sta onScreen+4
 lda paused
 beq @world
 jsr getDMA
 jsr drawMap
 jsr mapSprites
 jmp @panel
@world:
 lda #2
 sta proof
 jsr walkPortals
 jsr projectActors
 lda #3
 sta proof
 jsr rasterize
 lda #5
 jsr switchA
 jsr drawSprites
 .ifdef HANGAR_LIGHTS
 ; Bank 55 also holds the shadow projector. Restore the sprite bank
 ; and bank 5 for the text and HUD after finishing the roof.
 lda ambientOnly
 bne :+
 lda #BANK_WORLD
 jsr switch8
 lda #BANK_UPLOAD
 jsr switchA
 jsr shadeFloor
: jsr finishRoof
 lda #5
 jsr switchA
 .endif
 jsr finishText
@panel:
 jsr statusLeft
 jsr statusRight
 lda #4
 sta proof
 jsr submitView
 jmp tick

.include "queue.inc"

bankInit: .byte 0,2,8,9,10,11,0,5
bankGame: .byte 4,5,6,7
switchA:
 sta mappedA
 ldx #7
 stx bankSelect
 stx $8000
 sta $8001
 rts
switch8:
 ldx #6
 stx bankSelect
 stx $8000
 sta $8001
 rts

.include "control.inc"
.include "video.inc"
.include "effects.inc"
.include "music.inc"
.include "dma.inc"
.include "world.inc"
.include "edges.inc"
.include "paint.inc"
.include "objects.inc"
.ifdef HANGAR_LIGHTS
.include "worklights.inc"
.endif

.segment "RODATA"
bits: .byte 1,2,4,8,16,32,64,128
.ifdef DIAGNOSTIC
.include "sector-test.inc"
.include "test.inc"
.endif
.segment "STUB"
boot:
 sei
 lda #0
 sta $e000
 sta $8000
 jmp reset
 ; The capture tools can distinguish the two MMC3 layouts from the
 ; cartridge alone. The reset stub falls before this read-only tag.
 .assert * - boot <= 16, error, "boot stub too long"
 .res 16 - (* - boot),$ff
 .byte "VIEW",8,208,217,25
.segment "VECTORS"
.word nmi,boot,irq
.segment "CHRDATA"
.incbin "tiles.chr"
