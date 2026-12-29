; Project endpoints lazily. Vertices shared by adjoining polygons use
; the same bearing so rounding cannot open a crack between two edges.
; Bias camera high bytes once. A high-byte subtraction now produces
; the page of the signed lookup directly. Pages $a8..$aa are negative
; displacements, $ab..$ad positive, including the sample half-step.
angleX = dx
angleY = dx+1
depthXHi = dx+2
depthYHi = dx+3
.macro projectVertex PAGE
.local right,south,small
 sta vertexCached+PAGE,x
 sec
 lda qx
 sbc vertexXL+PAGE,x
 tay
 lda angleX
 sbc vertexXH+PAGE,x
 sta negX
 sta ptr+1
 lda (ptr),y
 sta camLogX
 sec
 lda qy
 sbc vertexYL+PAGE,x
 tay
 lda angleY
 sbc vertexYH+PAGE,x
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
 ldy negX
 cpy #$ab
 bcc right
 eor #255
 clc
 adc #129
right:
 ldy ptr+1
 cpy #$ab
 bcc south
 eor #255
 clc
 adc #1
south:
 sta vertexDir+PAGE,x
 sec
.endmacro

projectLowPage:
 projectVertex 0
 rts
projectHighPage:
 projectVertex 256
 rts

leftAngle=$f8
fanActive=$06c5
fanYaw=$06c6
fanStart=$06c7
fanFailed=$06d0
lastSweep=$06d1
lastPivot=$06e5
hasPivot=$06e6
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
 beq @moved
 ldx #3
: lda qx,x
 cmp lastPose,x
 bne @moved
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
@moved:
 jmp @move
@turn:
 ldx fanActive
 beq @begin
 sec
 sbc lastYaw
 and #128
 cmp lastSweep
 beq :+
 sta lastSweep
 lda lastYaw
 sta lastPivot
 lda #1
 sta hasPivot
: lda yaw
 sec
 sbc fanYaw
 cmp #65
 bcs @open
 inc reuseCount
 lda yaw
 sta lastYaw
 rts
@begin:
 lda fanFailed
 beq :+
 jmp narrow
: lda cellVisits
 cmp #12
 bcs :+
 jmp narrow
: lda yaw
 sec
 sbc lastYaw
 and #128
 sta lastSweep
 lda #0
 sta hasPivot
@open:
 ; On reversal, center the next fan between this heading and the
 ; actual turning point. A fixed lead can evict the other side of
 ; a short back-and-forth sweep every time the player reverses.
 lda hasPivot
 beq @ahead
 lda #0
 sta hasPivot
 lda yaw
 sec
 sbc lastPivot
 clc
 adc #32
 cmp #65
 bcs @ahead
 lsr a
 clc
 adc #16
 bne @offset
@ahead:
 lda lastSweep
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
 .repeat 2,axis
 lda qx+1+axis*2
 clc
 adc #$ab
 sta angleX+axis
 adc #(>(axisDepth+$300))-$ab
 sta depthXHi+axis
 .endrepeat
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
 ldy #0
 lda (edge),y
 tax
 inc edge+1
 inc edge+1
 lda (edge),y
 bmi @high
 lda tagFrame
 cmp vertexCached,x
 beq :+
 jsr projectLowPage
 jmp firstAngle
: lda vertexDir,x
 jmp firstAngle
@high:
 lda tagFrame
 cmp vertexCached+256,x
 beq :+
 jsr projectHighPage
 jmp firstAngle
: lda vertexDir+256,x
firstAngle:
 sbc leftAngle
 cmp minAngle
 bcs @next
 sta minAngle
 lda edge
 sta first
@next:
 dec edge+1
 ldy #0
 lda (edge),y
 dec edge+1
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
 ldy edge
 lda edge+1
 cmp #$90
 bcs @upper
 cmp #$88
 bcs :+
 jmp visit0
: jmp visit1
@upper:
 bne :+
 jmp visit2
: jmp visit3

traversalStop:
 lda fanActive
 beq :+
 sta fanFailed
 jmp narrow
: inc traversalError
noPieces:
 jmp resumeJoin

; A cell fits in one group of eight parallel pages. Keep the edge
; number in Y while walking its circular list. In three of the four
; groups even the vertex page is known at assembly time.
.macro walkGroup entry, base, which
.scope
vertex = base
successor = base+$100
flags = base+$200
destination = base+$300
child = base+$400
direction = base+$500
material = base+$600
lineOffset = base+$700

next:
 dec guard
 bne :+
 jmp traversalStop
: lda successor,y
 tay
::entry:
 ldx vertex,y
 .if which = 3
 lda flags,y
 bmi high
 .endif
 .if which <> 2
 lda tagFrame
 cmp vertexCached,x
 bne projectLo
 lda vertexDir,x
 .if which = 3
 jmp angle
 .endif
 .endif
 .if which >= 2
high:
 lda tagFrame
 cmp vertexCached+256,x
 bne projectHi
 lda vertexDir+256,x
 .endif
angle:
 ; Cache hits and both projectors return carry set.
 sbc leftAngle
 bpl forward
 cmp #128
 bne next
 ; A nearly collinear diagonal can round to 129 angular units
 ; in the containing polygon only. Entry edges use the strict bound.
 ldx cellVisits
 dex
 bne next
 beq limit
 .if which <> 2
projectLo:
 sty edge
 .if which < 2
 projectVertex 0
 .else
 jsr projectLowPage
 .endif
 ldy edge
 jmp angle
 .endif
 .if which >= 2
projectHi:
 sty edge
 .if which = 2
 projectVertex 256
 .else
 jsr projectHighPage
 .endif
 ldy edge
 jmp angle
 .endif
forward:
 ldx fanActive
 beq :+
 sec
 adc sliceL
 jmp clip
: cmp #54
 bcs limit
 ldx sliceL
 sec
 adc bearings,x
 tax
 lda angleColumn,x
clip:
 cmp sliceR
 bcc found
limit:
 lda sliceR
found:
 sta limitX
 sty edge
 lda destination,y
 sta nextSector
 bpl portal
 cmp #255
 beq solid
 bne open
portal:
 cmp #35
 bne :+
 jsr keepJoin
 bcc @unjoined
 jmp step
@unjoined:
 lda nextSector
: tax
 lda floorZ,x
 cmp ceilZ,x
 bcs solid
 jsr emit
open:
 ; Enter the child directly if no sibling remains.
 lda limitX
 cmp sliceR
 bne split
 lda nextSector
 and #127
 sta sid
 ldy edge
 lda child,y
 sta edge
 lda flags,y
 and #24
 ora #$80
 sta edge+1
 jmp startPiece
split:
 ldx tasks
 cpx #32
 bcc :+
 jmp traversalStop
: ldy edge
 lda child,y
 sta stackEdge,x
 lda flags,y
 and #24
 ora #$80
 sta stackPage,x
 lda sliceL
 sta stackStart,x
 lda limitX
 sta stackStop,x
 lda nextSector
 and #127
 sta stackSector,x
 inc tasks
 jmp step
solid:
 lda joinEdge+1
 cmp #1
 bne ordinary
divide:
 jsr findJoinCut
 ldy edge
 jsr emit
 lda limitX
 cmp joinStop
 beq step
 sta sliceL
 lda joinStop
 sta limitX
 jmp divide
ordinary:
 jsr emit
step:
 lda limitX
 sta sliceL
 cmp sliceR
 bcs done
 ldy edge
 lda fanActive
 beq :+
 lda fanStart
 sec
 adc sliceL
 sta leftAngle
 jmp next
: ldx sliceL
 lda bearings,x
 sec
 adc yaw
 sta leftAngle
 jmp next
done:
 jmp takePiece

emit:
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
 lda direction,y
 sta normal,x
 lda material,y
 sta skin,x
 inc spanCount
 ; Keep bits 5, 2, 1 and 0 for the high byte of the signed
 ; displacement, or the 8 KiB bank containing a diagonal's terms.
 lda flags,y
 and #$27
 cmp #32
 bcs sloped
 sta decoded
 lda flags,y
 and #64
 bne alongY
 sec
 lda qx
 sbc lineOffset,y
 tay
 lda depthXHi
 jmp depth
alongY:
 sec
 lda qy
 sbc lineOffset,y
 tay
 lda depthYHi
depth:
 sbc decoded
 sta ptr+1
 lda (ptr),y
 sta termXL,x
 rts
sloped:
 sta termXH,x
 lda lineOffset,y
 sta termXL,x
 txa
 ldy slopedCount
 sta slopedIndex,y
 inc slopedCount
 rts
.endscope
.endmacro

walkGroup visit0,$8000,0
walkGroup visit1,$8800,1
walkGroup visit2,$9000,2
walkGroup visit3,$9800,3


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
: ; Distance is immutable. Read the log table from its native bank
 ; during the diagonal pass and return R7 to the actor tables.
 lda #5
 jsr switchA
 axisBlocks qx,0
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
 adc #>distanceTable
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
: lda #1
 jmp switchA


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
 jsr findDepth
 ; All diagonal terms are ready. Reuse the now-dead index list for
 ; links past nested intervals of the stationary turn fan. Each link
 ; covers only a contiguous run of descendants of this angular range.
 ; An empty screen interval or a fully sealed opening hides the run.
 lda fanActive
 beq @done
 ldx spanCount
 beq @done
 txa
 dex
@link:
 sta afterRange,x
 lda #0
 sta surfaceBank,x
 cpx #0
 beq @done
 dex
 lda xLeft+1,x
 cmp xLeft,x
 bcc @single
 bne @inside
 lda xRight,x
 cmp xRight+1,x
 bcc @single
 bne @linked
 ; Identical consecutive intervals can inherit their endpoints.
 ; A skip past the first always covers the second. Do not chain
 ; across solid walls or dynamic materials which can reverse X.
 lda skin,x
 cmp #16
 bcc @linked
 cmp #64
 bcc :+
 cmp #80
 bcc @linked
: ldy #128
 lda normal,x
 cmp normal+1,x
 bne :+
 ldy #255
: tya
 sta xLeft+1,x
 jmp @linked
@inside:
 lda xRight,x
 cmp xRight+1,x
 bcc @single
@linked:
 lda afterRange+1,x
 bne @link
@single:
 txa
 clc
 adc #1
 bne @link
@done:
 rts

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
