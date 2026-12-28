; Project endpoints lazily. Vertices shared by adjoining polygons use
; the same bearing so rounding cannot open a crack between two edges.
.macro projectVertex PAGE
.local right,south,small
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
 rts
.endmacro

; Most endpoints have just been seen in the adjoining polygon.
; Only the first use at a position pays for the bearing subroutine.
.macro bearingAtEnd
.local high,first,second,ready
 ldy #0
 lda (edge),y
 tax
 iny
 lda (edge),y
 bmi high
 lda tagFrame
 cmp vertexCached,x
 bne first
 lda vertexDir,x
 jmp ready
first:
 jsr projectLowPage
 jmp ready
high:
 lda tagFrame
 cmp vertexCached+256,x
 bne second
 lda vertexDir+256,x
 jmp ready
second:
 jsr projectHighPage
ready:
 sec
 sbc yaw
.endmacro
projectLowPage:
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
 sta slopedCount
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
startEdge:
 bearingAtEnd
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
 bne startEdge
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
 bearingAtEnd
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
 ; If this edge spans the remainder of the piece, enter its child
 ; directly. It would otherwise be pushed and popped immediately.
 lda limitX
 cmp sliceR
 bne @split
 lda nextSector
 and #127
 sta sid
 ldy #2
 lda (edge),y
 tax
 iny
 lda (edge),y
 sta edge+1
 stx edge
 jmp startPiece
@split:
 ; A portal passes only the horizontal interval covered by its edge.
 ; Sibling intervals are disjoint. At most 32 can be waiting.
 ldx tasks
 cpx #32
 bcc :+
 jmp traversalStop
:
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
 bcs :+
 jmp nextBoundary
: jmp takePiece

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
 inc spanCount
 ; Axis-aligned edges use the signed distance lookup while the
 ; traversal tables are mapped. Only sloped edges need a second
 ; pass after the switchable edge bank has been released.
 ldy #1
 lda (edge),y
 and #127
 cmp #32
 bcs @sloped
 sta decoded
 ldy #8
 lda normal,x
 clc
 adc yaw
 and #64
 bne @y
 sec
 lda qx
 sbc (edge),y
 tay
 lda qx+1
 jmp @high
@y:
 sec
 lda qy
 sbc (edge),y
 tay
 lda qy+1
@high:
 sbc decoded
 clc
 adc #>(axisDepth+$300)
 sta ptr+1
 lda (ptr),y
 sta termXL,x
 rts
@sloped:
 sta termXH,x
 ldy #8
 lda (edge),y
 sta termXL,x
 txa
 ldy slopedCount
 sta slopedIndex,y
 inc slopedCount
 rts

; The original lines are either axis-aligned, or have two precomputed
; signed dot-product terms. Their sum uses sixteenth units of distance.
; Precompute the input indices once for all the diagonals in this view.
.macro axisBlocks input, axis
 lda input
 and #7
 tax
 lda bits,x
 sta roundBit+axis
 txa
 clc
 adc #116+128*axis
 sta inside+axis
 lda input+1
 lsr a
 sta decoded
 lda input
 ror a
 lsr decoded
 ror a
 lsr a
 .if axis = 1
 clc
 adc #72
 .endif
 sta outside+axis
 ora #128
 sta outsideHi+axis
.endmacro

.macro diagonalTerm axis
 ldy outside+axis
 lda (dPtr),y
 and roundBit+axis
 cmp #1
 ldy inside+axis
 lda (dPtr),y
 ldy outside+axis
 adc (ptr),y
 sta part+axis
 ldy outsideHi+axis
 lda (ptr),y
 adc #0
.endmacro

roundBit=camLogX
inside=negX
outside=sliceL
outsideHi=minAngle
part=targetX
findDepth:
 lda slopedCount
 bne :+
 rts
: axisBlocks qx,0
 axisBlocks qy,1
 lda #0
 sta dPtr
 ldy #6
 sty bankSelect
 sty $8000
@loop:
 dec slopedCount
 ldy slopedCount
 ldx slopedIndex,y
 lda termXH,x
 sta $8001
 lda termXL,x
 and #$fe
 sta ptr+1
 ora #1
 sta dPtr+1
 ; T = dot(eye, unit tangent). Keep four fractional bits until the
 ; final lookup. Both faces share the same coefficients in the ROM.
 ldy inside
 lda (ptr),y
 ldy inside+1
 clc
 adc (ptr),y
 ldy outsideHi
 clc
 adc (dPtr),y
 ldy outsideHi+1
 clc
 adc (dPtr),y
 sta termXH,x
 lda termXL,x
 lsr a
 bcc :+
 lda #0
 sec
 sbc termXH,x
 sta termXH,x
: diagonalTerm 0
 sta decoded
 diagonalTerm 1
 tay
 lda part
 clc
 adc part+1
 sta targetX
 tya
 adc decoded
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
 sta decoded
 lda targetX
 clc
 adc #8
 tay
 lda decoded
 adc #0
 sta decoded
 .repeat 4
 lsr a
 .endrepeat
 clc
 adc #>distLog
 sta ptr+1
 tya
 .repeat 4
 lsr a
 .endrepeat
 sta part
 lda decoded
 .repeat 4
 asl a
 .endrepeat
 ora part
 tay
 lda (ptr),y
 sta termXL,x
 lda slopedCount
 beq :+
 jmp @loop
: rts
