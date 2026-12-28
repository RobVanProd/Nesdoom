; Mark the joints between floor plates. A line is projected in the
; dominant direction, so the CPU visits at most one tile in each strip
; or row. Ceiling, stairs and walls have already occluded the deck.
deckRow = cutTop
deckRows = cutFloor
deckBound = faceBits
deckDirection = angleKey
deckFlip = farShade
deckDist = nearShade
deckPage = surface
deckAxis = wallLower
deckLimit = nextClip
deckSide = backDelta
deckCoord = topClip
deckKeys = bottomClip
deckNormals = wallPalette

deckHeight = mass
deckRoof = lightStep

projectDeck:
 lda #11
 sec
 sbc pitch
 cmp #2
 bcs :+
 rts
: sta deckRows
 ldx currentSector
 lda eyeZ
 sec
 sbc floorZ,x
 cmp #16
 bcc :+
 lda #15
: ldy #0
 sty deckRoof
 ldy #5
 jsr gridLines
 jmp drawDeck

; Share the projection with the ceiling. The larger panels need
; only the first visible joint on each side. Double the spacing in
; taller rooms to keep the joins sparse at a greater clearance.
selectRoof:
 lda #0
 sta deckLimit
 lda pitch
 clc
 adc #11
 cmp #5
 bcc @hidden
 sta deckRows
 ldx currentSector
 lda planeType,x
 and #$50
 bne @hidden
 lda ceilZ,x
 sec
 sbc eyeZ
 bcc @hidden
 beq @hidden
 sta deckRoof
 ldy #5
: cmp #7
 bcc gridLines
 iny
 lsr a
 jmp :-
@hidden:
 rts

; A = height steps, Y = log2 spacing in the camera's fixed point.
gridLines:
 sta deckHeight
 lda deckRows
 asl a
 asl a
 asl a
 sta deckBound
 lda pitch
 clc
 adc #11
 ora paintOffset
 sta deckRow
 cpy #5
 bne @scaled
 ; At four map units per sample just one high bit is needed.
 lda px
 lsr a
 lda fx
 ror a
 .repeat 4
 lsr a
 .endrepeat
 sta floU
 lda py
 lsr a
 lda fy
 ror a
 .repeat 4
 lsr a
 .endrepeat
 sta floV
 jmp @origin
@scaled:
 lda px
 sta camU
 lda py
 sta camV
 lda fx
 sta floU
 lda fy
 sta floV
: lsr camU
 ror floU
 lsr camV
 ror floV
 dey
 bne :-
@origin:
 lda floU
 sta deckCoord+2
 lda floV
 sta deckCoord+3
 lda #0
 sec
 sbc floU
 sta deckCoord
 lda #0
 sec
 sbc floV
 sta deckCoord+1
 lda #13
 jsr switchA
 lda deckHeight
 lsr a
 ror deckDist
 lsr a
 ror deckDist
 clc
 adc #>deckDepth
 sta ptr+1
 lda deckDist
 and #$c0
 sta ptr
 lda #0
 sec
 sbc yaw
 sta deckDirection
 lda #0
 sta deckAxis
 tax
@normal:
 lda deckDirection
 jsr absacc
 cmp #92
 bcs @skip
 tay
 lda rowLo,y
 sta dPtr
 lda rowHi,y
 sta dPtr+1
 ldy deckAxis
 lda deckCoord,y
 and #15
 tay
@distance:
 lda (ptr),y
 cmp #64
 bcs @skip
 sta deckKeys,x
 sty deckSide
 tay
 lda (dPtr),y
 cmp deckRows
 bcs @farther
 lda deckDirection
 sta deckNormals,x
 inx
 lda deckRoof
 bne @skip
@farther:
 lda deckSide
 clc
 adc #16
 tay
 lda deckRoof
 bne @high
 cpy #44
 bcc @distance
 bcs @skip
@high:
 cpy #64
 bcc @distance
@skip:
 lda deckDirection
 clc
 adc #64
 sta deckDirection
 inc deckAxis
 lda deckAxis
 cmp #4
 bcc @normal
 stx deckLimit
 rts

; Execute the drawing code from $8000 while the bank at $a000
; provides 32 packed addresses along one straight line.
.macro drawLines upper, bank, limit, along, across, reverse
.local lines,done,more,upright,back,square
 ldx deckLimit
lines:
 dex
 bmi done
 stx deckLimit
 lda deckKeys,x
 sta deckDist
 lda deckNormals,x
 sta deckFlip
 jsr absacc
 tay
 and #3
 asl a
 asl a
 asl a
 ora #$a0
 sta deckPage
 lda bank,y
 jsr switchA
 lda deckDist
 lsr a
 lsr a
 lsr a
 ora deckPage
 sta ptr+1
 lda deckDist
 .repeat 5
 asl a
 .endrepeat
 sta ptr
 lda deckDist
 cmp limit,y
 bcc upright
 lda deckFlip
 .if !upper
 beq square
 .endif
 bmi back
 jsr across
 jmp more
back:
 jsr reverse
 jmp more
 .if !upper
square:
 jsr deckLevel
 jmp more
 .endif
upright:
 jsr along
more:
 ldx deckLimit
 jmp lines
done:
 rts
.endmacro

drawDeck:
 drawLines 0, deckBank, verticalLimit, deckAlong, deckAcross, deckAcrossBack

; The output byte combines a row or column number with the tile shape.
.macro horizontal C,S,blue,steel
.local next,paint,put
 ldy #S
 lda (ptr),y
 cmp deckBound
 bcs next
 tay
 lda lineAddress,y
 adc deckRow
 tax
 lda columns+128*((C) .mod 16)+32*((C)/16),x
 cmp #DECK
 beq paint
 cmp #CARPET
 bne next
 lda blue,y
 jmp put
paint:
 lda steel,y
put:
 sta columns+128*((C) .mod 16)+32*((C)/16),x
next:
.endmacro

deckAcross:
 .repeat 32,C
 horizontal C,C,edgeRowBlue,edgeRowSteel
 .endrepeat
 rts

deckAcrossBack:
 .repeat 32,C
 horizontal 31-C,C,edgeBackBlue,edgeBackSteel
 .endrepeat
 rts

; Facing a cardinal direction, all the crosswise joints are parallel
; to a tile row. Resolve the address and both pigments just once.
deckLevel:
 ldy #0
 lda (ptr),y
 cmp deckBound
 bcc :+
 rts
: tay
 lda lineAddress,y
 adc deckRow
 tax
 lda edgeRowBlue,y
 sta decoded
 lda edgeRowSteel,y
 tay
 .repeat 32,C
 .scope
 lda columns+128*(C .mod 16)+32*(C/16),x
 cmp #DECK
 beq gray
 cmp #CARPET
 bne next
 lda decoded
 jmp put
gray:
 tya
put:
 sta columns+128*(C .mod 16)+32*(C/16),x
next:
 .endscope
 .endrepeat
 rts

; Predecode each packed address once in ROM. In a reflected view
; toggling bits 7 and 5 mirrors the low byte, XOR 7 mirrors the page.
.macro drawPosts upper, normal, mirror
.local back,loop,step,skip,mirrorLoop,mirrorStep,mirrorSkip,paint,reversePaint
 bit deckFlip
 bmi back
 ldy #0
loop:
 lda (ptr),y
 cmp #255
 beq skip
 tax
 lda postLo,x
 adc deckRow
 .if upper
 sty deckSide
 clc
 sbc deckSide
 .endif
 sta columnPtr
 lda postHi,x
 sta columnPtr+1
 .if upper
 ldy #0
 lda (columnPtr),y
 ldy deckSide
 cmp #CEILING
 bne skip
 lda normal,x
 ldy #0
 sta (columnPtr),y
 ldy deckSide
 .else
 lda (columnPtr),y
 cmp #DECK
 beq paint
 cmp #CARPET
 bne skip
 lda postBlue,x
 jmp step
paint:
 lda normal,x
step:
 sta (columnPtr),y
 .endif
skip:
 iny
 cpy deckRows
 bcc loop
 rts
back:
 ldy #0
mirrorLoop:
 lda (ptr),y
 cmp #255
 beq mirrorSkip
 tax
 lda postLo,x
 eor #$a0
 adc deckRow
 .if upper
 sty deckSide
 clc
 sbc deckSide
 .endif
 sta columnPtr
 lda postHi,x
 eor #7
 sta columnPtr+1
 .if upper
 ldy #0
 lda (columnPtr),y
 ldy deckSide
 cmp #CEILING
 bne mirrorSkip
 lda mirror,x
 ldy #0
 sta (columnPtr),y
 ldy deckSide
 .else
 lda (columnPtr),y
 cmp #DECK
 beq reversePaint
 cmp #CARPET
 bne mirrorSkip
 lda postBlueBack,x
 jmp mirrorStep
reversePaint:
 lda mirror,x
mirrorStep:
 sta (columnPtr),y
 .endif
mirrorSkip:
 iny
 cpy deckRows
 bcc mirrorLoop
 rts
.endmacro

deckAlong:
 drawPosts 0, postGray, postGrayBack

rowLo: .repeat 92,I
 .byte <(firstRow+64*I)
.endrepeat
rowHi: .repeat 92,I
 .byte >(firstRow+64*I)
.endrepeat
lineAddress: .repeat 168,I
 .byte I/8
.endrepeat
.include "deck.inc"
