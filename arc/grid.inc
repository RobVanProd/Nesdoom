.macro single j, ceiling
 ldy #j
 lda (axisX),y
 adc (axisY),y
 tax
 .if ceiling
 ldy #15-(j)
 lda roofCodes,x
 sta (ceilPtr),y
 .else
 lda floorCodes,x
 sta (outPtr),y
 .endif
.endmacro

; Map a family of parallel lines into each PRG window. The offset and
; orientation for Y are those for an X axis rotated by a quarter turn.
.macro activeAxis pos,bank,page
 lda #bank
 sta bankSelect
 sta $8000
 lda xAxisBank,x
 sta $8001
 txa
 clc
 adc #1
 and #128
 ora pos
 tay
 lda xAxisPage,x
 ora xAxisPhase,y
 ora #($80+(bank-6)*32)
 sec
 sbc #1
 sta page
.endmacro
; The pitch tail is shared by every column in the view.
pitchTail=$28
lastPairs=$30
dropPtr=$24
gridPlanes:
 ldx viewMid
 lda limitLow-9,x
 sta lastPairs
 lda limitHigh-9,x
 sta lastPairs+1
 lda pitchLow-9,x
 sta pitchTail
 lda pitchHigh-9,x
 sta pitchTail+1
 ldx yaw
 activeAxis px,6,axisX+1
 txa
 sec
 sbc #64
 tax
 activeAxis py,7,axisY+1
 lda viewMid
 clc
 adc #1
 ora paintOffset
 sta planeVal
 ; wallBase = (3 - rear level) * 32 + depth. Adding the eye
 ; level minus four selects one of the three downward step counts.
 lda biasY
 clc
 adc #<(dropLimits-128)
 sta dropPtr
 lda #>(dropLimits-128)
 adc #0
 sta dropPtr+1
 lda biasY
 .repeat 5
 lsr a
 .endrepeat
 tax
 lda firstLo,x
 sta plnPtr
 sta plnOffset
 lda firstHi,x
 sta plnPtr+1
 clc
 adc #2
 sta plnOffset+1
 ldx #0
gridColumn:
 stx col
 lda axisLo,x
 sta axisX
 sta axisY
 ; Each family fills two aligned pages, sixteen columns per page.
 bne :+
 inc axisX+1
 inc axisY+1
: lda screenLo,x
 ora planeVal
 sta outPtr
 sec
 sbc #17
 sta ceilPtr
 lda screenHi,x
 sta outPtr+1
 sbc #0
 sta ceilPtr+1
 ldy doorDepth,x
 bmi :+
 cpy planeStop
 bcs :+
 jmp coveredSky
: ldy wallBase,x
 lda crossCount,x
 beq @clear
 bmi @descending
 ; A full ascent can cover a continuous stretch of deck below
 ; the horizon. Advance only within a deck-only prefix.
 cmp #3
 bne @clear
 cpy #13
 bcc @clear
 cpy coverLimit
 bcs @clear
 lda slopeV,x
 cmp coverBegin
 bcc @clear
 cmp coverEnd
 bcs @clear
 ; C is clear after the successful upper-bound comparison.
 lda (plnPtr),y
 adc coverBytes
 sta mapPtr
 lda (plnOffset),y
 adc #0
 sta mapPtr+1
 clc
 lda coverFirst
 beq :+
 single 0,0
: jmp (mapPtr)
@descending:
 lda slopeV,x
 cmp (dropPtr),y
 bcs @clear
 ; The lip can precede the projected floor. Keep all the deck
 ; samples here, retaining the ordinary roof trim.
 lda wallDepth,x
 ora biasY
 tay
 ldx roofSpan,y
 lda deckLow-1,x
 sta mapPtr
 lda deckHigh-1,x
 sta mapPtr+1
 clc
 jmp (mapPtr)
@clear:
 lda (plnPtr),y
 sta mapPtr
 lda (plnOffset),y
 sta mapPtr+1
 clc
 jmp (mapPtr)
; Compute a reflected pair with a single intersection expression.
; Upper bits flag a fluorescent fitting only where two bands meet.
.macro planes j
 ldy #j
 lda (axisX),y
 adc (axisY),y
 tax
 lda floorCodes,x
 sta (outPtr),y
 ldy #15-(j)
 lda roofCodes,x
 sta (ceilPtr),y
.endmacro
.align 256
pairs:
.repeat 9,I
 planes I
.endrepeat
trimPairs:
 jmp (lastPairs)
outerPairs:
.repeat 3,I
 planes I+9
.endrepeat
endPairs:
 jmp (pitchTail)

; At either pitch limit the last three rows on the shorter side
; would land outside the 25-row picture. Complete only the other side.
shortFloor:
.repeat 3,I
 single I+9,1
.endrepeat
 jmp roof3
shortRoof:
.repeat 3,I
 single I+9,0
.endrepeat
 jmp floor3

; Draw the extra rows from the outside in. C is still clear after the
; last pair. Neither axis sum can carry into the next sample.
roof3: single 14,1
roof2: single 13,1
roof1: single 12,1
 jmp finishPlanes
floor3: single 14,0
floor2: single 13,0
floor1: single 12,0
finishPlanes:
 ldx col
 inx
 cpx #32
 beq :+
 jmp gridColumn
: lda #57
 sta $8001
 rts
limitLow: .lobytes shortRoof,outerPairs,outerPairs,outerPairs,outerPairs,outerPairs,shortFloor
limitHigh: .hibytes shortRoof,outerPairs,outerPairs,outerPairs,outerPairs,outerPairs,shortFloor
pitchLow: .lobytes floor3,floor2,floor1,finishPlanes,roof1,roof2,roof3
pitchHigh: .hibytes floor3,floor2,floor1,finishPlanes,roof1,roof2,roof3
pairLen=(trimPairs-pairs)/9
.assert outerPairs-trimPairs=3,error,"pitch dispatch size changed"
.assert endPairs-outerPairs=3*pairLen,error,"unequal pair widths"
.assert >pairs=>endPairs,error,"Pair dispatch crossed a page"

; Single-sided prefixes share all the tails of the pair pass. The
; intersection is the sum of complementary axis codes, always <=255,
; so C stays clear throughout each run and into its paired tail.
deckLow: .lobytes deck1,deck2,deck3,deck4,deck5,deck6,deck7,deck8,deck9,deck10,deck11,deck12
deckHigh: .hibytes deck1,deck2,deck3,deck4,deck5,deck6,deck7,deck8,deck9,deck10,deck11,deck12
deckSize=12
lidSize=14
.repeat 12,N
.ident(.sprintf("deck%d",N+1)):
 .repeat N+1,I
 single I,0
 .endrepeat
 .assert *-.ident(.sprintf("deck%d",N+1))=(N+1)*deckSize,error,"deck width"
 jmp pairs+pairLen*(N+1)+3*(N>=9)
 ; A roof-only prefix starts where the upper wall ends. Its minimum
 ; row increases with the number of hidden floor rows.
 .if N>0
.ident(.sprintf("lid%d",N+1)):
 .repeat N-(N>=5)-(N>=9),I
 single 1+(N>=5)+(N>=9)+I,1
 .endrepeat
 .assert *-.ident(.sprintf("lid%d",N+1))=(N-(N>=5)-(N>=9))*lidSize,error,"roof width"
 jmp pairs+pairLen*(N+1)+3*(N>=9)
 .endif
.endrepeat

; A near shutter masks the entire ceiling. Its projected lower edge
; also bounds the visible floor. Do not fetch the hidden intersections.
coveredSky:
 lda (shutterPtr),y
 bmi highGate
 sec
 sbc #1
 cmp #13
 bcc :+
 lda #12
: tay
enterLower:
 lda lowerL,y
 sta tPtr
 lda lowerH,y
 sta tPtr+1
 clc
 jmp (tPtr)
; A slightly higher shutter leaves at most six samples between its
; sill and the horizon. The remainder needs only a deck projection.
highGate:
 ; For a level floor the rear wall covers the same center rows it
 ; would cover without the shutter. Enter the short run part-way in.
 lda crossCount,x
 ora biasY
 bne @full
 ldy wallDepth,x
 lda gateStart,y
 tay
 cpy #6
 bcs enterLower
 lda shortL,y
 sta mapPtr
 lda shortH,y
 sta mapPtr+1
 clc
 jmp (mapPtr)
@full:
 clc
shortPairs:
 .repeat 6,I
 planes I
 .endrepeat
 jmp lower+lowerWidth*6
lower:
 .repeat 12,I
 ldy #I
 lda (axisX),y
 adc (axisY),y
 tax
 lda floorCodes,x
 sta (outPtr),y
 .endrepeat
lowerEnd:
 lda pitch
 bpl :+
 jmp (pitchTail)
: jmp finishPlanes
lowerWidth=(lowerEnd-lower)/12
.assert lowerWidth=deckSize,error,"unequal floor widths"
lowerL: .repeat 13,I
 .byte <(lower+lowerWidth*I)
.endrepeat
lowerH: .repeat 13,I
 .byte >(lower+lowerWidth*I)
.endrepeat

shortL: .repeat 6,I
 .byte <(shortPairs+pairLen*I)
.endrepeat
shortH: .repeat 6,I
 .byte >(shortPairs+pairLen*I)
.endrepeat
