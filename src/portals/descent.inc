; Doors and lifts use a dynamic material class. When the current
; aperture is continuous on both sides there is no boundary to draw.
; Only columns with a pending actor still need a depth comparison.
openPortal:
 ldx col
@column:
 lda actDepth,x
 bmi @next
 projectedDepth
 cmp actDepth,x
 bcc @next
 jsr testOpening
@next:
 inx
 cpx endCol
 bne @column
 jmp (advanceStrip)

; Fast path for an open portal with a lower floor and an unchanged
; ceiling. Test projected actors at the same aperture as the general
; pass. Only fetch a column pointer when there is something to paint.
drawDescent:
 ldx col
@column:
 projectedDepth
 cmp actDepth,x
 bcc :+
 sta qval
 jsr testOpening
: tay
 firstRowAt stepY0,@clamp
 cmp bottomClip,x
 bcs @next
 cmp topClip,x
 bcs @draw
@clamp:
 lda topClip,x
 cmp bottomClip,x
 beq @next
@draw:
 sta clipMin
 ldy bottomClip,x
 sty clipMax
 sta bottomClip,x
 pointColumn
 jsr floorEdge
@next:
 inx
 cpx endCol
 bne @column
 jmp (advanceStrip)

; The first four-pixel band becomes a bright edge if at least two
; bands are visible. For an aligned edge, write both halves together.
floorEdge:
 lda clipMax
 sec
 sbc clipMin
 cmp #2
 bcc @narrow
 bne @long
 lda clipMin
 lsr a
 tay
 bcs @lower
 ; An aligned lip and the floor directly below it occupy one tile.
 lda floorInk
 and #7
 ora #$20
 sta (columnPtr),y
 rts
@long:
 lda clipMin
 lsr a
 tay
 bcs @lower
 lda floorInk
 and #7
 ora #$20
 sta (columnPtr),y
 jmp @rest
@lower:
 lda (columnPtr),y
 and #$70
 ora #2
 sta (columnPtr),y
@rest:
 ; A lip can consume the entire visible floor band. In that case
 ; the next whole row needs neither a fill nor a new lower bound.
 iny
 tya
 asl a
 cmp clipMax
 bcs @done
 noteFloor
 lda floorInk
 sta decoded
 jmp fillBandWhole
@done:
 rts
@narrow:
 lda clipMin
 lsr a
 tay
 bcc @upper
 lda (columnPtr),y
 eor floorInk
 and #$f0
 eor floorInk
 and #$77
 sta (columnPtr),y
 noteHalf
 rts
@upper:
 lda (columnPtr),y
 eor floorInk
 and #$0f
 eor floorInk
 and #$77
 sta (columnPtr),y
 noteHalf
 ; A second half may complete #CARPET. Two steel halves form
 ; #CEILING and are already covered by noteHalf.
 lda floorInk
 cmp #CARPET
 bne @done
 tya
 asl a
 noteFloor
 rts

; A short ascending riser never needs a textured wall. Draw the
; horizontal surface and the lip together where the camera can see it.
smallSteps:
 ldx col
@column:
 projectedDepth
 cmp actDepth,x
 bcc :+
 sta qval
 jsr testOpening
: tay
 firstRowAt stepY2,@near
 cmp bottomClip,x
 bcs @next
 cmp topClip,x
 bcs @visible
@near:
 lda topClip,x
 cmp bottomClip,x
 beq @next
@visible:
 sta clipMin
 pointColumn
 lda (stepY0),y
 sec
 sbc horizon
 bcc @ground
 cmp bottomClip,x
 bcc @ground
 ldy bottomClip,x
 lda clipMin
 sta bottomClip,x
 cpy #50
 bne @partial
 ; A riser that reaches the bottom edge has no partial last row.
 ; It runs from the half-tile lip to the end of this column.
 lsr a
 tay
 bcs @odd
 lda #$24
 sta (columnPtr),y
 jmp @whole
@odd:
 lda (columnPtr),y
 and #$70
 ora #2
 sta (columnPtr),y
@whole:
 iny
 lda fillToBottom,y
 sta jumpTo
 lda #RISER
 clc
 jsr enterFill
@next:
 inx
 cpx endCol
 bne @column
 jmp (advanceStrip)
@partial:
 sty clipMax
 lda #RISER
 jsr stepFace
 jmp @next
@ground:
 ; An unobstructed landing can share a fill with its front face.
 ; The transition from a riser to the floor needs no read-modify-
 ; write, since the renderer owns both halves of that row.
 ldy bottomClip,x
 sty clipMax
 cmp #128
 bcc :+
 jmp @all
:
 cmp topClip,x
 bcs :+
 jmp @all
:
 noteFloor
 sta cutFloor
 lda clipMin
 sta bottomClip,x
 cpy #50
 bne @split
 lda cutFloor
 sec
 sbc clipMin
 cmp #2
 bcc @split
 lda cutFloor
 lsr a
 sta nextClip
 lda clipMin
 lsr a
 tay
 bcs @mid
 lda #$24
 sta (columnPtr),y
 jmp @rest
@mid:
 lda (columnPtr),y
 and #$70
 ora #2
 sta (columnPtr),y
@rest:
 iny
 cpy nextClip
 bcs @transition
 sty runStart
 tya
 sec
 sbc nextClip
 tay
 lda fillToBottom+25-256,y
 sta jumpTo
 ldy runStart
 lda #RISER
 clc
 jsr enterFill
@transition:
 lda cutFloor
 lsr a
 bcc @base
 lda floorInk
 and #7
 ora #$40
 sta (columnPtr),y
 iny
@base:
 lda fillToBottom,y
 sta jumpTo
 lda floorInk
 clc
 jsr enterFill
 jmp @next
@split:
 lda cutFloor
 sta clipMin
 lda floorInk
 jsr fillBand
 lda bottomClip,x
 cmp cutFloor
 bne :+
 jmp @next
: sta clipMin
 lda cutFloor
 sta clipMax
 lda #RISER
 jsr stepFace
 jmp @next
@all:
 lda topClip,x
 sta bottomClip,x
 noteFloor
 sta clipMin
 lda floorInk
 jsr fillBand
 jmp @next
enterFill:
 jmp (jumpTo)

fillToBottom: .repeat 26,I
 .byte <(fillSolid+3*I)
.endrepeat

smallFace:
 lda #RISER
stepFace:
 sta decoded
 lda clipMin
 lsr a
 tay
 bcs @odd
 lda clipMax
 sec
 sbc clipMin
 cmp #2
 bcc @single
 lda #$24
 sta (columnPtr),y
 jmp @more
@single:
 lda (columnPtr),y
 and #7
 ora #$20
 sta (columnPtr),y
 rts
@odd:
 lda (columnPtr),y
 and #$70
 ora #2
 sta (columnPtr),y
@more:
 iny
 jmp fillBandWhole

; A ceiling that recedes without a floor boundary needs no column
; pointer until the projected band clears the previous top edge.
ceilingOnly:
 ldx col
@column:
 projectedDepth
 cmp actDepth,x
 bcc :+
 sta qval
 jsr testOpening
: tay
 firstRowAt stepY1,@next
 cmp topClip,x
 bcc @next
 beq @next
 cmp bottomClip,x
 bcc :+
 lda bottomClip,x
 cmp topClip,x
 beq @next
: sta clipMax
 ldy topClip,x
 sty clipMin
 sta topClip,x
 pointColumn
 lda ceilingInk
 beq @sky
 jsr fillBand
 noteRoof
 jmp @next
@sky:
 jsr skyStrip
@next:
 inx
 cpx endCol
 bne @column
 jmp (advanceStrip)

; The two kinds of portal with a front ceiling pay for a column
; pointer only on a visible band. If the ceiling is already hidden,
; Y still indexes the second plane. The lower face also retains its
; depth for a possible texture read.
ceilingWall:
 and #15
 sta paintID
 stx nextSector
 setPlane ceilZ,stepY3
drawCeiling:
 ldx col
 lda ceilingInk
 beq slowCeiling
 lda paintID
 cmp #3
 beq slowCeiling
 lda endCol
 sec
 sbc col
 cmp #4
 bcc slowCeiling
 jmp startLintel
slowCeiling:
@column:
 projectedDepth
 sta qval
 cmp actDepth,x
 bcc :+
 jsr testOpening
: tay
 firstRowAt stepY1,@lower
 cmp topClip,x
 bcc @lower
 beq @lower
 cmp bottomClip,x
 bcc :+
 lda bottomClip,x
 cmp topClip,x
 beq @next
: sta clipMax
 ldy topClip,x
 sty clipMin
 sta topClip,x
 pointColumn
 lda ceilingInk
 beq @emptyRoof
 jsr fillBand
 noteRoof
 jmp @again
@emptyRoof:
 jsr skyStrip
@again:
 ldy qval
@lower:
 lda (stepY3),y
 sec
 sbc horizon
 bcc @next
 cmp topClip,x
 bcc @next
 beq @next
 cmp bottomClip,x
 bcc :+
 lda bottomClip,x
 cmp topClip,x
 beq @next
: sta clipMax
 ldy topClip,x
 sty clipMin
 sta topClip,x
 pointColumn
 jsr relief
@next:
 inx
 cpx endCol
 beq :+
 jmp @column
: jmp (advanceStrip)

; A drop behind a rising ceiling gets no texture. Preserve the depth
; in Y if possible, saving it only while drawing the upper band.
wideDrop:
 ldx col
@column:
 projectedDepth
 cmp actDepth,x
 bcc :+
 sta qval
 jsr testOpening
: tay
 firstRowAt stepY1,@deck
 cmp topClip,x
 bcc @deck
 beq @deck
 cmp bottomClip,x
 bcc :+
 lda bottomClip,x
 cmp topClip,x
 beq @next
: sty qval
 sta clipMax
 ldy topClip,x
 sty clipMin
 sta topClip,x
 pointColumn
 lda ceilingInk
 beq @emptyRoof
 jsr fillBand
 noteRoof
 jmp @again
@emptyRoof:
 jsr skyStrip
@again:
 ldy qval
@deck:
 lda (stepY0),y
 sec
 sbc horizon
 bcc @clamp
 cmp bottomClip,x
 bcs @next
 cmp topClip,x
 bcs @draw
@clamp:
 lda topClip,x
 cmp bottomClip,x
 beq @next
@draw:
 sta clipMin
 ldy bottomClip,x
 sty clipMax
 sta bottomClip,x
 pointColumn
 jsr floorEdge
@next:
 inx
 cpx endCol
 beq :+
 jmp @column
: jmp (advanceStrip)

; At a narrowing portal all four projections use the same depth.
; Round and saturation preserve the order
;    front ceiling <= back ceiling <= back floor <= front floor.
; A hidden back ceiling therefore hides both upper fills. The
; corresponding lower test removes both floor fills. Draw top to
; bottom, retaining the first call on any clipped half-tile.
doubleStep:
 ldx col
@column:
 projectedDepth
 sta qval
 cmp actDepth,x
 bcc :+
 jsr testOpening
: tay
 firstRowAt stepY3,@lower
 cmp topClip,x
 bcc @lower
 beq @lower
 cmp bottomClip,x
 bcc :+
 lda bottomClip,x
 cmp topClip,x
 bne :+
 jmp @next
: sta cutTop
 pointColumn
 lda (stepY1),y
 sec
 sbc horizon
 bcc @face
 cmp topClip,x
 bcc @face
 beq @face
 cmp cutTop
 bcc :+
 lda cutTop
: sta clipMax
 ldy topClip,x
 sty clipMin
 sta topClip,x
 lda ceilingInk
 beq @sky
 jsr fillBand
 noteRoof
 jmp @after
@sky:
 jsr skyStrip
@after:
 lda cutTop
 cmp topClip,x
 beq @more
@face:
 ldy topClip,x
 sty clipMin
 lda cutTop
 sta clipMax
 sta topClip,x
 jsr relief
@more:
 ldy qval
@lower:
 lda (stepY2),y
 sec
 sbc horizon
 bcc @clamp
 cmp bottomClip,x
 bcs @next
 cmp topClip,x
 bcs @draw
@clamp:
 lda topClip,x
 cmp bottomClip,x
 beq @next
@draw:
 sta cutFloor
 pointColumn
 lda (stepY0),y
 sec
 sbc horizon
 bcc @all
 cmp bottomClip,x
 bcs @step
 cmp cutFloor
 bcc @all
 sta clipMin
 ldy bottomClip,x
 sty clipMax
 sta bottomClip,x
 noteFloor
 lda floorInk
 jsr fillBand
 lda cutFloor
 cmp bottomClip,x
 beq @next
@step:
 ldy bottomClip,x
 sty clipMax
 lda cutFloor
 sta bottomClip,x
 sta clipMin
 jsr drawStepFace
@next:
 inx
 cpx endCol
 beq :+
 jmp @column
: jmp (advanceStrip)
@all:
 lda cutFloor
 ldy bottomClip,x
 sty clipMax
 sta bottomClip,x
 noteFloor
 sta clipMin
 lda floorInk
 jsr fillBand
 jmp @next
