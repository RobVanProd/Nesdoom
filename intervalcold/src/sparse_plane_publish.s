; Fixed E000 bank routine. Called INSIDE existing forced-blank
; atomic ExRAM upload (mode2) after regular 32x15 direct strips
; and bottom writes; never writes during active rendering.
; NMI and IRQ already relocated to FE00, no C000 handler dependency.
.setcpu "6502"
.segment "CODE"
.include "config.inc"
col=$20
maskL=$21
maskH=$22
sfl=$23
sfh=$24
scl=$25
sch=$26
dest=$27
src=$29
val=$2b
rowAdd=$2c
iterMask=$2d
dirty=$a0
gPlaneIDs=$05a0
planeShape=$05c0
.proc patchCommonPlanes
 lda $8e
 bne :+
 rts
:
 lda #(GPLANEBANK|$80)
 sta $5116
 lda #0
 sta src
 ldx #0
@column:
 lda dirty,x
 beq @next
 stx col
 ldy planeShape,x
 lda $d200,y ; source floor 0..7
 sta sfl
 lda $d300,y ; source floor 8..14
 sta sfh
 lda $d400,y ; source ceiling 0..7
 sta scl
 lda $d500,y ; source ceiling 8..14
 sta sch
 ldy gPlaneIDs,x
 lda $d600,y
 and sfl
 sta maskL
 lda $d800,y
 and scl
 ora maskL
 sta maskL
 lda $d700,y
 and sfh
 sta maskH
 lda $d900,y
 and sch
 ora maskH
 sta maskH
 lda #0
 sta rowAdd
 lda maskL
 jsr patchBits
 lda #8
 sta rowAdd
 lda maskH
 jsr patchBits
 ldx col
@next:
 inx
 cpx #32
 bcc @column
 lda #$fe
 sta $5116
 rts
.endproc
.proc patchBits
 cmp #0
 beq @done
@loop:
 tay
 lda $de00,y ; all but first set bit
 sta iterMask
 lda $dd00,y ; first set bit index
 clc
 adc rowAdd
 tax
 lda $df00,x ; destination ExRAM row address
 sta dest
 lda $df10,x
 sta dest+1
 txa
 clc
 adc #$c0
 sta src+1
 ldx col
 ldy gPlaneIDs,x
 lda (src),y
 ldy col
 sta (dest),y
 lda iterMask
 bne @loop
@done:
 rts
.endproc
