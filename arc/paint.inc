; 8x8 background tiles. Detail comes from aligned panel courses and
; world-space sampling of the floor and reflected ceiling grids.
.include "surface.inc"
; Grid pointers can be reused once all grid columns are complete.
capPtr=axisX
stripPtr=axisY
basePtr=ceilPtr
wallVector=$2e
gateVector=plnPtr
gateRow=plnOffset
priorGate=plnOffset+1

paint:
 lda #12
 clc
 adc pitch
 sta viewMid
 lda feetZ
 sec
 sbc #32
 asl a
 asl a
 asl a
 sta biasY
 lda liftZ
 asl a
 asl a
 asl a
 sta riseLimit
 lda #0
 sta planeStop
 lda passages
 beq @setup
 lda feetZ
 sec
 sbc #32
 lsr a
 lsr a
 clc
 adc #8
 sta temp
 lda gatePos
 lsr a
 sta temp2
 lda temp
 sec
 sbc temp2
 tax
 lda edgeL,x
 sta shutterPtr
 lda edgeH,x
 clc
 adc #>doorEdge
 sta shutterPtr+1
 ; When the shutter reaches the top edge and its bottom is at
 ; least -2, at most six ceiling samples remain above the horizon.
 cpx #4
 bcc @setup
 lda viewMid
 ora biasY
 tax
 lda gateStop,x
 sta planeStop
@setup:
 jsr gridPlanes
 lda vRamp
 beq :+
 ldy riseKey
 lda riserLo,y
 sta stepPtr
 sta riseDist
 lda riserHi,y
 sta stepPtr+1
 clc
 adc #24
 sta riseDist+1
 lda vRamp
 cmp #3
 bcc :+
 lda stepPtr+1
 clc
 adc #8
 sta stepPtr+1
:

 lda viewMid
 sec
 sbc #9
 asl a
 asl a
 sta temp
 lda biasY
 .repeat 5
 lsr a
 .endrepeat
 ora temp
 tax
 lda wallTopLo,x
 sta capPtr
 lda wallTopHi,x
 sta capPtr+1
 lda wallUVLo,x
 sta stripPtr
 lda wallUVHi,x
 sta stripPtr+1
 lda wallBottomLo,x
 sta basePtr
 lda wallBottomHi,x
 sta basePtr+1
 lda #>copyWall
 sta wallVector+1
 lda #>fillShutter
 sta gateVector+1

 lda #255
 sta priorGate
 lda #25
 sta tintStart
 lda #0
 sta stairExtent
 sta tintEnd
 lda #13
 sta proof
 lda #6
 sta bankSelect
 sta $8000
 ldx #31
loop:
 stx col
 lda screenLo,x
 ora paintOffset
 sta outPtr
 lda screenHi,x
 sta outPtr+1
 cpx #15
 bne :+
 lda tintStart
 sta rightStart
 lda tintEnd
 sta rightEnd
 lda #255
 sta priorGate
 lda #25
 sta tintStart
 lda #0
 sta tintEnd
: ldy wallDepth,x
 lda (capPtr),y
 sta cutTop
 cmp tintStart
 bcs :+
 sta tintStart
: lda (stripPtr),y
 sta txPtr
 ldy wallBase,x
 lda (basePtr),y
 sta cutFloor
 cmp tintEnd
 bcc :+
 sta tintEnd
: lda crossCount,x
 beq @walls
 jsr risers
 ldx col
@walls:
 ldy wallU,x
 lda wallKind,x
 asl a
 ora tileBank,y
 sta $8001
 lda tileU,y
 ldy wallDepth,x
 ora offsetHigh,y
 sta txPtr+1
 lda cutFloor
 sec
 sbc cutTop
 tay
 lda wallJump,y
 sta wallVector
 ldy cutTop
 jmp (wallVector)
wallDone:
 ldy doorDepth,x
 bmi nextWall
 ; Adjacent columns with the same interlock depth use the same
 ; clipping and fill run. Invalidate at the palette half boundary.
 cpy priorGate
 beq :+
 sty priorGate
 jsr shutter
: ldy gateRow
 bmi nextWall
 lda #136
 jmp (gateVector)
nextWall:
 dex
 bmi :+
 jmp loop
: rts
 .align 256
copyWall:
 .repeat 25
 lda (txPtr),y
 sta (outPtr),y
 iny
 .endrepeat
 jmp wallDone
wallJump: .repeat 26,I
 .byte <(copyWall+5*(25-I))
 .endrepeat



; Riser rows use the seven bytes of padding under each visible
; column. Last write is at most (horizon 15 + projected gap 15),
; so a short, straight-line stamp needs no per-tile clipping tests.
.macro stepOrigin
 lda outPtr
 ora viewMid
 sta ledgePtr
 lda outPtr+1
 sta ledgePtr+1
.endmacro

risers:
 ldy vRamp
 cpy #3
 bcc :+
 jmp elevatorFace
: ; A still holds the signed crossing count. C is clear.
 adc #19
 bmi @down
 sta $8001
 ldy slopeV,x
 lda (stepPtr),y
 beq @empty
 tax
 stepOrigin
 lda $8000,x
 sta mapPtr
 lda $8100,x
 sta mapPtr+1
 jmp (mapPtr)
@empty:
 rts
@down:
 and #127
 sta $8001
 ldy slopeV,x
 lda (riseDist),y
 beq @empty
 tax
 stepOrigin
 lda $8340,x
 clc
 adc viewMid
 cmp cutFloor
 bcs :+
 sta cutFloor
: lda $8200,x
 sta mapPtr
 lda $82a0,x
 sta mapPtr+1
 jmp (mapPtr)
.include "stairs.inc"

; The projected shaft is a run of identical tiles. At most 16 rows
; below the moving horizon can be touched in a 32-byte column.
elevatorFace:
 lda #16
 sta stairExtent
 lda #18
 sta $8001
 ldy slopeV,x
 lda (stepPtr),y
 ldy crossCount,x
 bmi @above
 ora riseLimit
 tax
 lda liftTop,x
 clc
 adc viewMid
 cmp #25
 bcs @done
 tay
 ; Only the lip has a non-neutral vote on a gray deck.
 cmp tintEnd
 bcc :+
 ; With C set, record the exclusive row after this lip.
 adc #0
 sta tintEnd
: lda #38
 sta (outPtr),y
 ; End at the bottom of the visible frame for a pitched-up view.
 lda liftStroke,x
 cmp shaftLimit,y
 bcs :+
 lda shaftLimit,y
: sta mapPtr
 lda #>shaft
 sta mapPtr+1
 lda #41
 jmp (mapPtr)
@above:
 tay
 lda stepLen+96,y
 clc
 adc viewMid
 cmp #25
 bcs @done
 tay
 cmp cutFloor
 bcs :+
 sta cutFloor
: lda #36
 sta (outPtr),y
@done:
 rts

; A forward interlock overlays part of the adjacent chamber. Slide the
; shutter's stripe up with the bottom of the door. No extra portal is
; traversed from behind the second door.
shutter:
 lda (shutterPtr),y
 clc
 adc viewMid
 beq @hidden
 bmi @hidden
 cmp #25
 bcc :+
 lda #25
: sta clip
 lda (capPtr),y
 tay
 cpy clip
 bcs @hidden
 sta gateRow
 ; The only colored tile in the shutter is its last row. The
 ; preceding steel rows can retain the plain ceiling palette.
 lda clip
 cmp tintEnd
 bcc :+
 sta tintEnd
: sec
 sbc #1
 cmp tintStart
 bcs :+
 sta tintStart
: lda clip
 sec
 sbc gateRow
 tay
 lda shutterJump,y
 sta gateVector
 rts
@hidden:
 lda #255
 sta gateRow
 rts
.align 256
shaft:
.repeat 15
 iny
 sta (outPtr),y
.endrepeat
 rts
fillShutter:
.repeat 24
 sta (outPtr),y
 iny
.endrepeat
 lda #38
 sta (outPtr),y
 jmp nextWall
shutterJump:
 .byte 0
 .repeat 25,I
 .byte <(fillShutter+3*(24-I))
 .endrepeat

shaftLimit:
.repeat 25,I
 .byte 3*(I-9)*(I>9)
.endrepeat
.assert >shaft=>fillShutter,error,"shaft and shutter must share a page"
