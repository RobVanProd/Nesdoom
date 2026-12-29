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
.macro bearingAtEnd localAngle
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
 .if localAngle
 sec
 sbc yaw
 .endif
.endmacro
projectLowPage:
 projectVertex 0
projectHighPage:
 projectVertex 256

leftAngle=$f8
fanActive=$06c5
fanYaw=$06c6
fanStart=$06c7
fanFailed=$06d0
lastSweep=$06d1
fanPtr=edge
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
 bne :+
 jmp narrow
:
 lda yaw
 cmp lastYaw
 bne @turn
 inc reuseCount
 rts
@turn:
 ldx fanActive
 beq @open
 sec
 sbc fanYaw
 cmp #65
 bcs @open
 inc reuseCount
 lda yaw
 sta lastYaw
 rts
@open:
 lda fanFailed
 bne narrow
 lda cellVisits
 cmp #12
 bcc narrow
 ; At a reversal keep most of the previous sweep in range. A
 ; continuous turn still leads by 48 headings on each refill.
 lda yaw
 sec
 sbc lastYaw
 and #128
 tax
 eor lastSweep
 beq @ahead
 lda fanActive
 beq @ahead
 txa
 eor #128
 jmp @lead
@ahead:
 txa
@lead:
 stx lastSweep
 bmi @left
 lda #16
 bne @offset
@left:
 lda #48
@offset:
 sta decoded
 lda yaw
 sec
 sbc decoded
 sta fanYaw
 sec
 sbc #27
 sta fanStart
 lda #1
 sta fanActive
 jmp buildSight
@move:
 lda #0
 sta fanFailed
 ldx #3
: lda qx,x
 sta lastPose,x
 dex
 bpl :-
 lda #1
 sta seenVertices
 inc tagFrame
 bne narrow
 lda #0
 tax
: sta vertexCached,x
 sta vertexCached+256,x
 sta diagonalTag,x
 inx
 bne :-
 inc tagFrame
narrow:
 lda #0
 sta fanActive
buildSight:
 lda yaw
 sta lastYaw
 lda #1
 sta validSpans
 lda #0
 sta tasks
 sta spanCount
 jsr newJoin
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
 lda fanActive
 beq @narrow
 lda #119
 sta sliceR
 lda fanStart
 clc
 adc #1
 jmp @angle
@narrow:
 lda #32
 sta sliceR
 lda yaw
 sec
 adc bearings
@angle:
 sta leftAngle
 lda #255
 sta minAngle
 ; In the containing polygon all edges face the eye. Start with
 ; the first endpoint clockwise from the leftmost sample.
startEdge:
 bearingAtEnd 0
 sec
 sbc leftAngle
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
setStart:
 lda fanActive
 beq :+
 lda fanStart
 sec
 adc sliceL
 sta leftAngle
 jmp startPiece
: ldx sliceL
 lda bearings,x
 sec
 adc yaw
 sta leftAngle
 ; Descending directly into a child preserves the left edge of
 ; the aperture. Only siblings and suspended pieces recalculate it.
startPiece:
 inc cellVisits
 beq traversalStop
 lda #12
 sta guard
 jmp visitEdge

traversalStop:
 lda fanActive
 beq :+
 sta fanFailed
 jmp narrow
: inc traversalError
noPieces:
 jmp resumeJoin

nextBoundary:
 ldy #7
 lda (edge),y
 sta edge
 dec guard
 beq traversalStop
visitEdge:
 bearingAtEnd 0
 sec
 sbc leftAngle
 bpl @forward
 cmp #128
 ; A nearly collinear diagonal can round to 129 angular units
 ; in the containing polygon. Only there may the successor span
 ; exceed a half-turn. Never grant that tolerance to an entry edge.
 bne nextBoundary
 ldy cellVisits
 dey
 beq @limit
 bne nextBoundary
@forward:
 ldx fanActive
 beq :+
 sec
 adc sliceL
 jmp @clip
: cmp #54
 bcs @limit
 ldx sliceL
 sec
 adc bearings,x
 tay
 lda angleColumn,y
@clip:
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
 cmp #35
 bne :+
 jsr keepJoin
 bcs @step
 lda nextSector
: tax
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
 lda joinEdge+1
 cmp #1
 bne @ordinary
@divide:
 jsr findJoinCut
 jsr emitSpan
 lda limitX
 cmp joinStop
 beq @step
 sta sliceL
 lda joinStop
 sta limitX
 jmp @divide
@ordinary:
 jsr emitSpan
@step:
 lda limitX
 sta sliceL
 cmp sliceR
 bcs :++
 lda fanActive
 beq :+
 lda fanStart
 sec
 adc sliceL
 sta leftAngle
 jmp nextBoundary
: ldx sliceL
 lda bearings,x
 sec
 adc yaw
 sta leftAngle
 jmp nextBoundary
: jmp takePiece

emitSpan:
 ldx spanCount
 cpx #255
 bne :+
 pla
 pla
 jmp traversalStop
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
diagonalKey=$c8
diagonalTag=$7e00
diagonalRange=$7f00
diagonalPhase=$7f80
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
 ; Opposite sides of the same segment share a distance and
 ; tangent. Only a change to the sampled X or Y invalidates them.
 lda termXL,x
 lsr a
 tay
 lda diagonalTag,y
 cmp tagFrame
 bne @compute
 lda diagonalPhase,y
 sta termXH,x
 lda termXL,x
 and #1
 beq @install
 lda #0
 sec
 sbc termXH,x
 sta termXH,x
@install:
 lda diagonalRange,y
 sta termXL,x
 jmp @next
@compute:
 sty diagonalKey
 lda tagFrame
 sta diagonalTag,y
 lda termXH,x
 sta $8001
 lda termXL,x
 and #$1e
 ora #128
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
 ldy diagonalKey
 sta diagonalPhase,y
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
 ldy diagonalKey
 sta diagonalRange,y
@next:
 lda slopedCount
 beq :+
 jmp @loop
: rts


; The armor gallery is connected to the staircase by a single threshold.
; Multiple disjoint convex cells on either side of the armor pedestal can
; reach it. Save the first opening and extend it only at a shared edge.
; Process a non-adjacent piece normally, retaining the occluder in the gap.
; At the end of the stack, walk the joined piece once, front to back.
; Solid textures depend on the previous column. Keep every old division
; so each silhouette starts with exactly the same rim state as before.
.pushseg
.segment "RODATA"
joinEdge=$06d2
joinLeft=$06d4
joinRight=$06d5
joinStamp=$06d6
joinStop=$06d7
joinCuts=$6180
newJoin:
 sta joinEdge+1
 inc joinStamp
 bne @done
 ldx #119
: lda #0
 sta joinCuts,x
 dex
 bpl :-
 inc joinStamp
@done:
 lda #0
 rts
keepJoin:
 lda sid
 cmp #29
 bne @reject
 lda joinEdge+1
 cmp #1
 beq @reject
 cmp #0
 bne @more
 lda edge
 sta joinEdge
 lda edge+1
 sta joinEdge+1
 lda sliceL
 sta joinLeft
 lda limitX
 sta joinRight
 sec
 rts
@more:
 ldx sliceL
 cpx joinRight
 bne @left
 lda limitX
 sta joinRight
 bne @mark
@left:
 ldx limitX
 cpx joinLeft
 bne @reject
 lda sliceL
 sta joinLeft
@mark:
 lda joinStamp
 sta joinCuts,x
 sec
 rts
@reject:
 clc
 rts
resumeJoin:
 lda joinEdge+1
 cmp #$80
 bcc @end
 sta edge+1
 lda joinEdge
 sta edge
 lda #1
 sta joinEdge+1
 lda joinLeft
 sta sliceL
 lda joinRight
 sta sliceR
 lda #29
 sta sid
 jmp setStart
@end:
 jmp findDepth

; Return with limitX set to the next cut, if any. The caller emits
; the left piece, then repeats with its right edge as the new origin.
findJoinCut:
 lda limitX
 sta joinStop
 ldx sliceL
@scan:
 inx
 cpx joinStop
 bcs @done
 lda joinCuts,x
 cmp joinStamp
 bne @scan
 stx limitX
@done:
 rts
.popseg

; At a stationary point each edge has a fixed world bearing. Keep the
; visible angular intervals for a 64-unit turn plus the field of view.
; The screen samples themselves remain the original 32 nonuniform rays.
; An endpoint is between -91 and +92 from yaw, so the 184-entry
; circular slice covers every endpoint without a page crossing.
; Copy the same ROM table used by visitEdge into the fixed bank.
.pushseg
.segment "RODATA"
.align 256
fanMap:
.incbin "banks.bin",angleColumn-$8000+165,91
.incbin "banks.bin",angleColumn-$8000,93
.popseg
