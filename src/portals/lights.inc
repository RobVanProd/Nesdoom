; A regular grid of ceiling fixtures. The map selects the ceiling height,
; the eye projects the centers. Draw only on intact ceiling tiles.
lampSide = backCeil
lampAngle = angleKey
lampY = cutTop
lampX = endCol
lampW = backDelta
lampPos = floorInk
lampHorizon = scrollY
lampNear = nextClip
lampFar = nearShade

; Each octave uses a different bay period. The high byte is
; already aligned to the number of fractional bits kept below it.
.macro bayCoord high,low,xorigin,yorigin
 ldx px
 ldy fx
 lda high,x
 ora low,y
 tax
 lda xorigin,x
 sta camU
 ldx py
 ldy fy
 lda high,x
 ora low,y
 tax
 lda yorigin,x
 sta camV
.endmacro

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
 stx lampAngle
 lda #22
 sta mappedA
 sta $8001
 ldy lightHeight,x
 lda elevLo,y
 sta stepY0
 lda elevHi,y
 sta stepY0+1
 ; The top and bottom of a projected light move monotonically
 ; toward the horizon with depth. Only visit the corresponding
 ; interval for this ceiling height, pitch and exposed row limit.
 lda pitch
 clc
 adc #12
 sta lampHorizon
 .ifdef ceilingReach
 sec
 sbc ceilingReach
 bcs @reach
 lda #0
@reach:
 .else
 lda #0
 .endif
 clc
 adc farRow,y
 tax
 lda farLight,x
 sta lampFar
 lda lampHorizon
 clc
 adc nearRow,y
 tax
 lda nearLight-2,x
 cmp lampFar
 bcc :+
 rts
: sta lampNear
 ldx lampAngle
 cpx #7
 bcs :+
 bayCoord bayHigh0,bayLow0,bayX0,bayY0
 jmp @placed
: cpx #12
 bcs :+
 bayCoord bayHigh1,bayLow1,bayX1,bayY1
 jmp @placed
: bayCoord bayHigh2,bayLow2,bayX2,bayY2
@placed:
 ldy camU
 ldx camV
 lda yaw
 clc
 adc #32
 sta lampAngle
 bpl @east
 cmp #192
 bcs @north
 lda negOffset,y
 sta camU
 lda negOffset,x
 sta camV
 jmp @angle
@north:
 lda negOffset,x
 sta camU
 sty camV
 jmp @angle
@east:
 cmp #64
 bcc @angle
 stx camU
 lda negOffset,y
 sta camV
@angle:
 lda lampAngle
 and #63
 tax
 stx lampAngle
 lda offsetPage,x
 sta ptr+1
 lda offsetByte,x
 sta ptr
 ldy camU
 lda (ptr),y
 sta floD
 tya
 ora #32
 tay
 lda (ptr),y
 sta floE
 ldy camV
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
 sec
 sbc #32
 sta floD
 ; Move the near and far tests into the table's depth coordinates.
 lda lampNear
 sec
 sbc floD
 sta lampNear
 lda lampFar
 sec
 sbc floD
 sta lampFar
 ; Centers in the bearing table are sorted by depth. Stop as
 ; soon as the far limit is reached, and discard points outside
 ; the 90-degree cone before paying for the full projection.
 lda #23
 sta mappedA
 sta $8001
 .repeat 22,I
  .scope
 lda lampCenters+128*I,x
 cmp lampNear
 bcc next
 cmp lampFar
 bcc hit
 rts
hit:
 adc floD
 tay
 lda lampCenters+128*I+64,x
 jsr center
next:
  .endscope
 .endrepeat
 rts

.macro smallLight index
 .local skip
 cpx #32
 bcs skip
 lda screenLo,x
 sta columnPtr
 lda screenHi,x
 sta columnPtr+1
 lda (columnPtr),y
 cmp #CEILING
 bne skip
 lda lampStrips+index
 sta (columnPtr),y
skip:
 inx
.endmacro

; Address the triangular side table only after rejecting the
; outside of the projection cone. X is the same bearing on return.
center:
 clc
 adc floE
 sta lampSide
 bpl :+
 eor #255
 clc
 adc #1
: cmp sideWidth,y
 bcc :+
 rts
: tax
 lda (stepY0),y
 sta lampPos
 lda sideLo,y
 sta stepY1
 lda sideHi,y
 sta stepY1+1
 txa
 tay
 ; sideWidth limits the projected offset to 39 half tiles.
 ; Carry is still clear from the successful comparison.
 lda (stepY1),y
 bit lampSide
 bpl :+
 eor #255
 sec
: adc #32

; A holds the center in half tiles. Only intact ceiling tiles
; receive light. At a distance the fixture fits a single tile row.
fixture:
 ldy lampPos
 sec
 sbc fixtureWidth,y
 cmp #128
 ror a
 tax
 lda lampHorizon
 sec
 sbc fixtureTop,y
 cpy #12
 bcc :+
 jmp lampLarge
:
 ora paintOffset
 cpy #5
 bcs :+
 jmp lampOne
:
 cpy #8
 bcc lampTwo
 tay
 .repeat 3,I
 smallLight 3+I
 .endrepeat
 ldx lampAngle
 rts
lampTwo:
 tay
 .repeat 2,I
 smallLight 1+I
 .endrepeat
 ldx lampAngle
 rts
lampOne:
 tay
 smallLight 0
 ldx lampAngle
 rts
lampLarge:
 sta lampY
 stx lampX
 lda fixtureWidth,y
 sta lampW
 ldx lampStart,y
 cpy #19
 bcc lampDouble
 cpy #25
 bcc lampTriple
 jmp lampQuad

; The lower edge of a visible lamp cannot reach the status area.
; Only a leading row can run off the top. Test its signed Y, and
; keep the final row unconditional since nearLight clipped the rest.
.macro tallLight name,rows
 .local columns,off,next
name:
columns:
 ldy lampX
 cpy #32
 bcs off
 lda screenLo,y
 ora paintOffset
 sta columnPtr
 lda screenHi,y
 sta columnPtr+1
 ldy lampY
 .repeat rows,I
  .scope
  .if I < rows-1
   bmi skip
  .endif
  lda (columnPtr),y
  cmp #CEILING
  bne skip
  lda lampStrips,x
  sta (columnPtr),y
skip:
  inx
  .if I < rows-1
   iny
  .endif
  .endscope
 .endrepeat
next:
 inc lampX
 dec lampW
 bne columns
 ldx lampAngle
 rts
off:
 .repeat rows
 inx
 .endrepeat
 jmp next
.endmacro
tallLight lampDouble,2
tallLight lampTriple,3
tallLight lampQuad,4

.include "ceiling.inc"
