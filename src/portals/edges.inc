; Project endpoints lazily. Vertices shared by adjoining polygons use
; the same bearing so rounding cannot open a crack between two edges.
.macro projectVertex PAGE
.local calculate,right,south,small
 lda tagFrame
 cmp vertexCached+PAGE,x
 bne calculate
 lda vertexDir+PAGE,x
 sec
 sbc yaw
 rts
calculate:
 sta vertexCached+PAGE,x
 sec
 lda qx
 sbc vertexXL+PAGE,x
 tay
 lda qx+1
 sbc vertexXH+PAGE,x
 sta negX
 clc
 adc #$ab
 sta ptr+1
 lda (ptr),y
 sta camLogX
 sec
 lda qy
 sbc vertexYL+PAGE,x
 tay
 lda qy+1
 sbc vertexYH+PAGE,x
 sta negY
 clc
 adc #$ab
 sta ptr+1
 lda (ptr),y
 ; atan2 from the difference of two log magnitudes.
 sec
 sbc camLogX
 tay
 lda $ae00,y
 bcc small
 lda $af00,y
small:
 bit negX
 bmi right
 eor #255
 clc
 adc #129
right:
 bit negY
 bmi south
 eor #255
 clc
 adc #1
south:
 sta vertexDir+PAGE,x
 sec
 sbc yaw
 rts
.endmacro

bearingAtEnd:
 ldy #0
 lda (edge),y
 tax
 iny
 lda (edge),y
 bne projectHighPage
 projectVertex 0
projectHighPage:
 projectVertex 256

walkPortals:
 lda #0
 jsr switch8
 lda #1
 jsr switchA
 ; Reuse endpoint bearings across turns at a single position.
 ; At a fixed heading the horizontal intervals are reusable as well,
 ; unless a door has moved. Elevations are always projected afresh.
 lda #0
 sta ptr
 lda seenVertices
 beq @move
 ldx #3
: lda qx,x
 cmp lastPose,x
 bne @move
 dex
 bpl :-
 lda validSpans
 beq @camera
 lda yaw
 cmp lastYaw
 bne @camera
 inc reuseCount
 rts
@move:
 ldx #3
: lda qx,x
 sta lastPose,x
 dex
 bpl :-
 lda #1
 sta seenVertices
 inc tagFrame
 bne @camera
 lda #0
 tax
: sta vertexCached,x
 sta vertexCached+256,x
 inx
 bne :-
 inc tagFrame
@camera:
 lda yaw
 sta lastYaw
 lda #1
 sta validSpans
 lda #0
 sta tasks
 sta spanCount
 sta cellVisits
 sta sliceL
 ldx cellID
 lda cellLo,x
 sta edge
 sta pass
 lda cellHi,x
 sta edge+1
 lda cellSector,x
 sta sid
 lda #32
 sta sliceR
 lda #255
 sta minAngle
 ; In the containing polygon all edges face the eye. Start with
 ; the first endpoint clockwise from the leftmost sample.
@start:
 jsr bearingAtEnd
 clc
 sbc bearings
 cmp minAngle
 bcs @next
 sta minAngle
 lda edge
 sta first
@next:
 ldy #7
 lda (edge),y
 sta edge
 cmp pass
 bne @start
 lda first
 sta edge
 jmp startPiece

takePiece:
 ldx tasks
 beq noPieces
 dex
 stx tasks
 lda stackEdge,x
 sta edge
 lda stackPage,x
 sta edge+1
 lda stackStart,x
 sta sliceL
 lda stackStop,x
 sta sliceR
 lda stackSector,x
 sta sid
startPiece:
 inc cellVisits
 beq traversalStop
 lda #12
 sta guard
 jmp visitEdge

traversalStop:
 inc traversalError
noPieces:
 jmp findDepth

nextBoundary:
 ldy #7
 lda (edge),y
 sta edge
 dec guard
 beq traversalStop
visitEdge:
 jsr bearingAtEnd
 tay
 ldx sliceL
 sec
 sbc bearings,x
 beq nextBoundary
 cmp #129
 bcc @forward
 ; A nearly collinear diagonal can round to 129 angular units
 ; in the containing polygon. Only there may the successor span
 ; exceed a half-turn. Never grant that tolerance to an entry edge.
 bne nextBoundary
 ldy cellVisits
 dey
 beq @limit
 bne nextBoundary
@forward:
 cmp #55
 bcs @limit
 lda angleColumn,y
 cmp sliceR
 bcc @set
@limit:
 lda sliceR
@set:
 sta limitX
 ldy #4
 lda (edge),y
 sta nextSector
 cmp #255
 beq @solid
 cmp #128
 bcs @open
 tax
 lda floorZ,x
 cmp ceilZ,x
 bcs @solid
 jsr emitSpan
@open:
 ; A portal passes only the horizontal interval covered by its edge.
 ; Sibling intervals are disjoint. At most 32 can be waiting.
 ldx tasks
 cpx #32
 bcs traversalStop
 ldy #2
 lda (edge),y
 sta stackEdge,x
 iny
 lda (edge),y
 sta stackPage,x
 lda sliceL
 sta stackStart,x
 lda limitX
 sta stackStop,x
 lda nextSector
 and #127
 sta stackSector,x
 inc tasks
 jmp @step
@solid:
 jsr emitSpan
@step:
 lda limitX
 sta sliceL
 cmp sliceR
 bcc nextBoundary
 jmp takePiece

emitSpan:
 ldx spanCount
 cpx #255
 bne :+
 inc traversalError
 rts
: lda sliceL
 sta xLeft,x
 lda limitX
 sta xRight,x
 lda sid
 sta fromSector,x
 lda nextSector
 sta toSector,x
 ldy #5
 lda (edge),y
 sec
 sbc yaw
 sta normal,x
 iny
 lda (edge),y
 sta skin,x
 ; Index the side tables by the 10-bit edge ID.
 lda edge+1
 and #31
 lsr a
 lsr a
 lsr a
 clc
 adc #$b0
 sta ptr+1
 lda edge+1
 ror a
 ror a
 ror a
 ror a
 and #$e0
 sta decoded
 lda edge
 lsr a
 lsr a
 lsr a
 ora decoded
 tay
 lda (ptr),y
 sta termXL,x
 lda ptr+1
 clc
 adc #4
 sta ptr+1
 lda (ptr),y
 sta termXH,x
 inc spanCount
 rts

; The original lines are either axis-aligned, or have two precomputed
; signed dot-product terms. Their sum uses sixteenth units of distance.
findDepth:
 ldx #0
@loop:
 cpx spanCount
 bne :+
 rts
: lda termXH,x
 cmp #32
 bcs @sloped
 lda normal,x
 clc
 adc yaw
 and #64
 bne @y
 sec
 lda qx
 sbc termXL,x
 tay
 lda qx+1
 sbc termXH,x
 jmp @abs
@y:
 sec
 lda qy
 sbc termXL,x
 tay
 lda qy+1
 sbc termXH,x
@abs:
 bpl @axis
 ; The eye is at the midpoint of its cell. Complementing a negative
 ; difference gives the equivalent positive half-cell index.
 eor #255
 sta decoded
 tya
 eor #255
 tay
 lda decoded
@axis:
 clc
 adc #>axisDepth
 sta ptr+1
 lda (ptr),y
 sta termXL,x
 inx
 jmp @loop

@sloped:
 ldy #6
 sty bankSelect
 sty $8000
 sta $8001
 lda termXL,x
 clc
 adc qx+1
 sta ptr+1
 ldy qx
 lda (ptr),y
 sta targetX
 lda ptr+1
 clc
 adc #4
 sta ptr+1
 lda (ptr),y
 sta targetX+1
 lda #128
 sta dPtr
 lda termXL,x
 clc
 adc #2
 adc qy+1
 sta dPtr+1
 ldy qy
 lda (dPtr),y
 clc
 adc targetX
 sta targetX
 ; Preserve the carry from the low-byte addition across the pointer change.
 lda dPtr+1
 php
 clc
 adc #4
 sta dPtr+1
 plp
 lda (dPtr),y
 adc targetX+1
 bpl @positive
 eor #255
 sta targetX+1
 lda targetX
 eor #255
 clc
 adc #1
 sta targetX
 lda targetX+1
 adc #0
@positive:
 sta targetX+1
 lda targetX
 clc
 adc #8
 sta targetX
 bcc :+
 inc targetX+1
: .repeat 4
 lsr targetX+1
 ror targetX
 .endrepeat
 lda targetX+1
 clc
 adc #>distLog
 sta ptr+1
 ldy targetX
 lda (ptr),y
 sta termXL,x
 inx
 jmp @loop
