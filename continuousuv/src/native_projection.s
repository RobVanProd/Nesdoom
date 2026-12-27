; V33 instrumented 2A03 shadow projection benchmark.
; One original fixed physical axis-aligned source wall, chosen independently
; from source geometry. No image/texture selection, no visibility claims.
; Actual native camera coordinates + exact 1/4-angle LUT + signed Q6 slope.
; Computes U modulo 256 through real quarter-square multiplication.
; $0626..$062D samples + $062E valid count + $062F modulo sum are proof.
; Fixed-point positions are converted to integer source-world units; exact
; tangent origin preserved. All calculations in native NES 6502 code.
.setcpu "6502"
.segment "CODE"
.include "config.inc"
px=$0a
fx=$0b
py=$0c
fy=$0d
yaw=$0e
plusLo=$20
minusLo=$22
plusHi=$24
minusHi=$26
farPlus=$28
farMinus=$2a
dlo=$2c
dhi=$2d
base=$2e
resultLo=$2f
resultHi=$30
cursor=$31
scr=$32
samples=$0626
valid=$062e
sum=$062f
; positive internal world X/Y source coordinates are cell * 32 + frac /8.
; Single line y = -2048 has internal normal gridY=32. The source tangent
; +X starts at x=1664, internal gridX=2464.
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
 ; Quarter-square table pointers: S(a+b)-S(a-b).
 lda dlo
 sta plusLo
 sta plusHi
 eor #$ff
 sta minusLo
 sta minusHi
 lda dhi
 sta farPlus
 eor #$ff
 sta farMinus
 lda #>sqlo
 sta plusLo+1
 sta farPlus+1
 lda #>sqhi
 sta plusHi+1
 lda #>rslo
 sta minusLo+1
 sta farMinus+1
 lda #>rshi
 sta minusHi+1
 lda #0
 sta valid
 sta sum
 sta cursor
 ldx #7
 lda #$80
: sta samples,x
 dex
 bpl :-
 ; All columns share the plane identity for an optimistic arithmetic
 ; budget probe. Source visibility and tile dictionary not executed.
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
 tay
 ; Product with signed slope via low unsigned products modulo 2^16.
 ; We need only bits 6..13, so modular arithmetic is exact.
 lda (plusLo),y
 sec
 sbc (minusLo),y
 sta resultLo
 lda (plusHi),y
 sbc (minusHi),y
 sta resultHi
 lda (farPlus),y
 sec
 sbc (farMinus),y
 clc
 adc resultHi
 sta resultHi
 tya
 bpl @pos
 lda resultHi
 sec
 sbc dlo
 sta resultHi
@pos:
 asl resultLo
 rol resultHi
 asl resultLo
 rol resultHi
 lda resultHi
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
