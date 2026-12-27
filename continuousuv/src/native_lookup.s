; V33 alternate native projection arithmetic, no visibility/art.
; Two factored world distance LUT reads replace quarter-square multiply.
; d_abs = 16*high + low (0..511u); floor parts sum within one source U
; unit of signed Q6 exact product. No image/state atlas or host rendering.
; True source plane/coordinate for 0..511u. For harder/far calibration
; only, d_abs folds modulo 512 (explicit $0625 not used: sentinel flag
; instead uses bit7 of $062E); this is NOT a claim far U is correct.
.setcpu "6502"
.segment "CODE"
.include "config.inc"
px=$0a
fx=$0b
py=$0c
fy=$0d
yaw=$0e
coarse=$20
fine=$22
dlo=$24
dhi=$25
base=$26
neg=$27
scr=$28
samples=$0626
valid=$062e
sum=$062f
.proc compute
 lda py
 lsr a
 lsr a
 lsr a
 sta dhi
 lda py
 asl a
 asl a
 asl a
 asl a
 asl a
 sta scr
 lda fy
 lsr a
 lsr a
 lsr a
 ora scr
 sta scr
 lda #<NORMAL
 sec
 sbc scr
 sta dlo
 lda #>NORMAL
 sbc dhi
 sta dhi
 lda #0
 sta neg
 lda dhi
 bpl @abs
 inc neg
 lda dlo
 eor #$ff
 clc
 adc #1
 sta dlo
 lda dhi
 eor #$ff
 adc #0
 sta dhi
@abs:
 lda #0
 sta coarse
 sta fine
 lda dlo
 and #$0f
 clc
 adc #>fineTable
 sta fine+1
 lda dlo
 lsr a
 lsr a
 lsr a
 lsr a
 sta scr
 lda dhi
 and #1
 asl a
 asl a
 asl a
 asl a
 ora scr
 clc
 adc #>coarseTable
 sta coarse+1
 lda px
 asl a
 asl a
 asl a
 asl a
 asl a
 sta scr
 lda fx
 lsr a
 lsr a
 lsr a
 ora scr
 sec
 sbc #<TANGENT
 sta base
 lda #0
 sta sum
 sta valid
 lda dhi
 cmp #2
 bcc :+
 lda #$80
 sta valid ; far calibration arithmetic, not true physical U
:
 ldx #7
 lda #$80
: sta samples,x
 dex
 bpl :-
 ldx #0
@col:
 lda yaw
 clc
 adc slopeAngle,x
 tay
 lda slopePage,x
 beq @f0
 cmp #1
 beq @f1
 cmp #2
 beq @f2
 lda slopes+$300,y
 jmp @got
@f0: lda slopes,y
 jmp @got
@f1: lda slopes+$100,y
 jmp @got
@f2: lda slopes+$200,y
@got:
 cmp #$80
 beq @invalid
 ldy neg
 beq :+
 eor #$ff
 clc
 adc #1
: tay
 lda (coarse),y
 clc
 adc (fine),y
 clc
 adc base
 pha
 inc valid
 clc
 adc sum
 sta sum
 pla
 jmp @record
@invalid:
 lda #$80
@record:
 cpx #8
 bcs :+
 sta samples,x
:
 inx
 cpx #PROBECOLS
 bcc @col
 rts
.endproc
.align 256,$ff
.include "tables.inc"
