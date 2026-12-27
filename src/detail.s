; 32 rays, 22 tile rows. NROM-256, vertical mirroring ($2000 / $2400).
; PPU, controller and all rendering run here on the 2A03.
.setcpu "6502"
.segment "HEADER"
; Use the NES 2.0 timing field for PAL. The NTSC build is also
; compatible with frontends expecting the original iNES header.
.byte $4e,$45,$53,$1a,2,1,1
.ifdef PAL
.byte $08,0,0,0,0,1,0,0,1
damageMask=$5e
.else
.byte 0,0,0,0,0,0,0,0,0
damageMask=$3e
.endif
.include "frame.inc"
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
 bit $2002
: bit $2002
 bpl :-
 lda #0
 tax
: .repeat 8,I
 sta $100*I,x
 .endrepeat
 inx
 bne :-
: bit $2002
 bpl :-
 jsr fresh
 jsr initTitle
 lda #$b0
 sta front
 sta $2000

titleLoop:
 lda nmic
 cmp prevnmi
 beq titleLoop
 sta prevnmi
 lda pressed
 and #$10
 beq titleLoop
 ; One black refresh replaces the title with the game's two nametables.
 lda inputWrite
 sec
 sbc #1
 and #7
 sta inputRead
 tax
 lda pressQueue,x
 and #$ef                ; the first Start dismisses the title
 sta pressQueue,x
 jsr initGame
 inc games
 inc mode

tick:
 lda nmic
 cmp prevnmi
 beq tick
 sta prevnmi
 lda #1
 sta proof
 inc simtick
 bne :+
 inc sim_hi
: ; Drain the controller ring in order. Even an extra refresh waiting
 ; for sprite zero must not lose a turn or a one-poll button press.
@input:
 ldx inputRead
 lda keyQueue,x
 sta keys
 lda pressQueue,x
 sta pressed
 inx
 txa
 and #7
 sta inputRead
 jsr logic
 lda inputRead
 cmp inputWrite
 bne @input
drawLeft:
 lda #2
 sta proof
 jsr setupCamera
 lda #0
 sta half
 sta attrOffset
 lda paused
 beq @world
 jsr drawMap
 jmp @status
@world:
 jsr renderHalf
@status:
 jsr statusLeft
 lda #3
 sta proof
 jsr sendHalf

drawRight:
 lda #16
 sta half
 lda #4
 sta attrOffset
 lda paused
 beq @world
 jsr mapSprites
 jmp @status
@world:
 jsr renderHalf
 jsr sprites
@status:
 jsr statusRight
 lda #4
 sta proof
 jsr sendHalf
 ; The second interrupt already sampled the next pair's last input.
 jmp tick

.include "control.inc"
.include "video.inc"
.include "effects.inc"
.include "render.inc"
.include "actors.inc"
.include "automap.inc"
.ifdef DIAGNOSTIC
.include "diagnostic.inc"
.endif

.segment "RODATA"
.include "tables.inc"
bits: .byte 1,2,4,8,16,32,64,128
.ifdef DIAGNOSTIC
.include "test.inc"
.endif

.segment "VECTORS"
.word nmi,reset,irq
.segment "CHRDATA"
.incbin "tiles.chr"
