; A regular grid of ceiling fixtures. The map selects the ceiling height,
; the eye projects the centers. Draw only on intact ceiling tiles.
lampDepth = topClip
lampSide = bottomClip
lampCount = col
lampLimit = limitX
lampZ = farShade
lampAngle = angleKey
lampY = cutTop
lampX = endCol
lampW = backDelta
lampH = faceBits
lampPos = floorInk

; The high byte counts groups of four 8-unit map samples. Since
; 16 = 1 (mod 3), adding the two nibbles preserves the bay phase.
.macro bayCoord hi,lo,origin
 lda hi
 and #15
 sta decoded
 lda hi
 .repeat 4
 lsr a
 .endrepeat
 clc
 adc decoded
 tax
 lda lo
 .repeat 5
 lsr a
 .endrepeat
 ora three,x
 tax
 lda origin,y
 sec
 sbc toBay,x
 sta hi
.endmacro

lightX: .byte 0,16,24
lightY: .byte 19,5,3
lightHeight: .byte 1,3,5,8,11,13,15,9,11,12,13,15,8,9,9,10,11,11,12,13,13,14,15,15
lampShift: .repeat 24,I
 .byte (I >= 7)+(I >= 12)
.endrepeat
three: .repeat 32,I
 .byte (I .mod 3)*8
.endrepeat
toBay: .repeat 24,I
 .byte (4*I+1)/3
.endrepeat

lightCeiling:
 lda pitch
 cmp #$f6
 bne :+
 rts
:
 ldx currentSector
 lda ceilZ,x
 sec
 sbc eyeZ
 beq :+
 bcs :++
: rts
:
 ; Convert clearance to the 32-step light grid. Each octave
 ; doubles the bay width in the taller rooms.
 cmp #24
 bcc :+
 lda #23
: tax
 lda lightHeight,x
 sta lampZ
 lda lampShift,x
 tay
 lda px
 sta camU
 lda py
 sta camV
 lda fx
 sta floU
 lda fy
 sta floV
 tya
 tax
 beq @placed
: lsr camU
 ror floU
 lsr camV
 ror floV
 dex
 bne :-
@placed:
 bayCoord camU, floU, lightX
 bayCoord camV, floV, lightY
 lda yaw
 clc
 adc #32
 sta lampAngle
 lsr a
 lsr a
 lsr a
 lsr a
 lsr a
 lsr a
 tax
 beq @angle
@rotate:
 lda camV
 tay
 lda #0
 sec
 sbc camU
 sta camV
 sty camU
 dex
 bne @rotate
@angle:
 lda #22
 jsr switchA
 lda lampAngle
 and #63
 lsr a
 ora #$a0
 sta ptr+1
 lda #0
 ror a
 sta ptr
 ; Rotate the camera's offset from the nearest grid point.
 lda camU
 clc
 adc #16
 and #31
 tay
 lda (ptr),y
 sta floD
 tya
 ora #32
 tay
 lda (ptr),y
 sta floE
 lda camV
 clc
 adc #16
 and #31
 tay
 lda (ptr),y
 sec
 sbc floE
 sta floE
 tya
 ora #32
 tay
 lda (ptr),y
 clc
 adc floD
 sta floD
 ldy #64
 ldx #0
@visit:
 lda (ptr),y
 cmp #128
 beq @ready
 clc
 adc floD
 cmp #5
 bcc @next
 cmp #88
 bcs @next
 sta lampDepth,x
 iny
 lda (ptr),y
 clc
 adc floE
 sta lampSide,x
 inx
 iny
 bne @visit
@next:
 iny
 iny
 bne @visit
@ready:
 stx lampLimit
 lda #23
 jsr switchA
 ldy lampZ
 lda elevLo-1,y
 sta stepY0
 lda elevHi-1,y
 sta stepY0+1
 ldx #0
@center:
 cpx lampLimit
 bcs @done
 stx lampCount
 ldy lampDepth,x
 lda (stepY0),y
 cmp #2
 bcc @reject
 sta lampPos
 lda sideLo,y
 sta stepY1
 lda sideHi,y
 sta stepY1+1
 lda lampSide,x
 jsr absacc
 cmp #78
 bcs @reject
 tay
 lda (stepY1),y
 cmp #40
 bcs @reject
 ldy lampSide,x
 bpl :+
 eor #255
 sec
 bcs :++
: clc
: adc #32
 sta lampX
 jsr fixture
 ldx lampCount
@reject:
 inx
 bne @center
@done:
 rts

fixture:
 ldy lampPos
 ldx fixtureSize,y
 lda fixtureWidth,x
 sta lampW
 lda fixtureHeight,x
 sta lampH
 clc
 adc lampPos
 lsr a
 sta lampY
 lda pitch
 clc
 adc #12
 sec
 sbc lampY
 sta lampY
 clc
 adc lampH
 beq @empty
 bmi @empty
 lda lampX
 sec
 sbc lampW
 cmp #128
 ror a
 sta lampX
 lda lampStart,x
 tax
@columns:
 ldy lampX
 cpy #32
 bcs @off
 lda screenLo,y
 ora paintOffset
 sta columnPtr
 lda screenHi,y
 sta columnPtr+1
 ldy lampY
 lda lampH
 sta decoded
@vertical:
 cpy #25
 bcs @skip
 lda (columnPtr),y
 cmp #CEILING
 bne @skip
 lda lampStrips,x
 sta (columnPtr),y
@skip:
 inx
 iny
 dec decoded
 bne @vertical
@next:
 inc lampX
 dec lampW
 bne @columns
@empty:
 rts
@off:
 txa
 clc
 adc lampH
 tax
 jmp @next

fixtureSize: .repeat 64,I
 .byte (I >= 5) + (I >= 8) + (I >= 12) + (I >= 15) + (I >= 19) + (I >= 25)
.endrepeat
fixtureWidth: .byte 1,2,3,4,5,6,8
fixtureHeight: .byte 1,1,1,2,2,3,4
sideLo: .repeat 88,I
 .byte <($a000+78*I)
.endrepeat
sideHi: .repeat 88,I
 .byte >($a000+78*I)
.endrepeat
elevLo: .repeat 15,I
 .byte <($a000+88*(78+I))
.endrepeat
elevHi: .repeat 15,I
 .byte >($a000+88*(78+I))
.endrepeat
.include "ceiling.inc"
