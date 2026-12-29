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
 inc pIndex
 jmp nextStrip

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
 inc pIndex
 jmp nextStrip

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
 lda bottomClip,x
 cmp topClip,x
 bne :+
 jmp @next
: sta cutFloor
 projectedDepth
 cmp actDepth,x
 bcc :+
 sta qval
 jsr testOpening
: tay
 firstRowAt stepY2,@near
 cmp cutFloor
 bcc :+
 jmp @next
: cmp topClip,x
 bcs :+
@near:
 lda topClip,x
: sta bottomClip,x
 pointColumn
 lda (stepY0),y
 sec
 sbc horizon
 bcc @all
 cmp cutFloor
 bcs @lip
 cmp topClip,x
 bcc @all
 sta clipMin
 ldy cutFloor
 sty clipMax
 sta cutFloor
 noteFloor
 lda floorInk
 jsr fillBand
@lip:
 ; A step projects at or above its landing, even after clipping.
 ; Keep the endpoints in bottomClip and cutFloor on this hot path.
 lda cutFloor
 sec
 sbc bottomClip,x
 beq @next
 cmp #2
 bcc @one
 lda bottomClip,x
 lsr a
 tay
 bcs @odd
 lda #$24
 sta (columnPtr),y
 jmp @more
@odd:
 lda (columnPtr),y
 and #$70
 ora #2
 sta (columnPtr),y
@more:
 iny
 lda cutFloor
 sta clipMax
 lda #RISER
 sta decoded
 jsr fillBandWhole
 jmp @next
@one:
 lda bottomClip,x
 lsr a
 tay
 lda (columnPtr),y
 bcs @oneLower
 and #7
 ora #$20
 sta (columnPtr),y
 jmp @next
@oneLower:
 and #$70
 ora #2
 sta (columnPtr),y
 jmp @next
@all:
 lda topClip,x
 noteFloor
 sta clipMin
 lda cutFloor
 sta clipMax
 lda floorInk
 jsr fillBand
@next:
 inx
 cpx endCol
 beq :+
 jmp @column
: inc pIndex
 jmp nextStrip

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
 inc pIndex
 jmp nextStrip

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
: inc pIndex
 jmp nextStrip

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
: inc pIndex
 jmp nextStrip

; The far floor rises and the far ceiling drops. This is the full
; four-surface case of enterColumn without any material dispatch.
doubleStep:
 ldx col
@column:
 lda topClip,x
 sta cutTop
 lda bottomClip,x
 cmp cutTop
 bne :+
 jmp @next
: sta cutFloor
 pointColumn
 projectedDepth
 sta qval
 cmp actDepth,x
 bcc :+
 jsr testActor
 lda qval
 clc
: clipAbove stepY1,@floor,1
 lda ceilingInk
 beq @sky
 jsr fillBand
 noteRoof
 jmp @floor
@sky:
 jsr skyStrip
@floor:
 clipBelow stepY0,@close
 noteFloor
 lda floorInk
 jsr fillBand
@close:
 clipAbove stepY3,@lower
 jsr relief
@lower:
 clipBelow stepY2,@pass
 jsr drawStepFace
@pass:
 lda cutTop
 sta topClip,x
 lda cutFloor
 sta bottomClip,x
@next:
 inx
 cpx endCol
 beq :+
 jmp @column
: inc pIndex
 jmp nextStrip
