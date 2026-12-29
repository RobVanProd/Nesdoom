; ARC FAULT. Standard NTSC NES with a passive MMC3 cartridge.
SECTORS = 1
PACE20 = 1
.setcpu "6502"
.segment "HEADER"
.ifdef COMPACT
chrBlocks=2
.else
WALL_BANKS=1
.ifdef STILL
chrBlocks=8
.else
chrBlocks=16
LIVE_PANELS=1
.endif
.endif
.byte $4e,$45,$53,$1a,32,chrBlocks,$41,$08,0,0,7,0
.ifdef PAL
.byte 1,0,0,1
damageMask=$58
.else
.byte 0,0,0,1
damageMask=$38
.endif
.include "map.inc"
.include "frame.inc"
.include "ram.inc"
.segment "BULK"
.include "stairbanks.inc"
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
roomEntry=$05dd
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
 ; Hold B and press Start for the endurance circuit.
 lda keyQueue,x
 and #$40
 sta roomEntry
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
 lda #59
 jsr switchA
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
: lda #59
 jsr switchA
 jsr inputs
 lda paused
 beq @live
 lda #2
 sta proof
 lda #61
 jsr switchA
 jsr dashboardView
 jmp endDraw
@live:
 lda #2
 sta proof
startDraw:
 lda #58
 jsr switchA
.if .defined(LIGHTING) .and .not .defined(NO_REUSE)
 jsr geometry
.else
 jsr cast
 jsr elevation
.endif
 lda #3
 sta proof
 lda #57
 jsr switchA
 jsr paint
.ifdef VAULT
 jsr vaultEdges
.endif
 lda #12
 sta proof
 lda #56
 jsr switchA
 jsr chooseColors
.if .defined(LIGHTING) .and .not .defined(NO_AMBIENCE)
 lda lightSetting
 cmp #2
 beq lightsDone
 lda #60
 jsr switchA
 jsr locateLights
 lda #61
 jsr switchA
 jsr shadeRoom
lightsDone:
.endif
 lda #60
 jsr switchA
 jsr drawSprites
endDraw:
 lda #4
 sta proof
 jsr submitView
 jmp tick

.include "transfer.inc"
bankInit: .byte 0,2,8,9,10,11,0,59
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
.include "sound.inc"
.segment "RODATA"
 .include "fixed.inc"
.include "rooms.inc"
.segment "TINT"
.include "color.inc"
.segment "PAINT"
.include "paint.inc"
.segment "CAST"
.include "cast.inc"
.segment "GAME"
.include "game.inc"
.include "boot.inc"
.segment "OBJECT"
.include "object.inc"
.segment "EXTRA"
.include "extra.inc"
.ifdef LIGHTING
.include "light.inc"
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
.ifdef INSTRUMENTS
 .byte "VIEW",8,192,217,23
.else
 .byte "VIEW",8,208,217,25
.endif
.segment "VECTORS"
.word nmi,boot,irq
.segment "CHRDATA"
.ifdef COMPACT
.incbin "tiles.chr"
.elseif .defined(STILL)
.incbin "extended.chr"
.elseif .defined(VAULT)
.incbin "vault.chr"
.elseif .defined(INSTRUMENTS)
.incbin "meter.chr"
.elseif .defined(LIGHTING)
.incbin "lit.chr"
.else
.incbin "live.chr"
.endif
.segment "CODE"
.ifdef VAULT
.include "vault.inc"
.else
.include "grid.inc"
.endif
