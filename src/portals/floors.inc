; Mark the joints between floor plates. A line is projected in the
; dominant direction, so the CPU visits at most one tile in each strip
; or row. Ceiling, stairs and walls have already occluded the deck.
deckRow = cutTop
deckRows = cutFloor
deckBound = faceBits
deckDirection = angleKey
deckAxis = wallLower
deckLimit = nextClip
deckSide = backDelta
deckCoord = topClip
deckKeys = bottomClip
deckNormals = wallPalette

deckFirst = nearShade
deckEntry = distance
deckOrigin = clipMin
deckFirstRow = clipMax
deckCut = surface
deckHeight = mass
deckRoof = lightStep
deckMask = farShade
deckSpacing = qval
.ifdef HANGAR_LIGHTS
PLATE_PERIOD = 32
.else
PLATE_PERIOD = 16
.endif

projectDeck:
 ; Both passes use the same horizon. Keep the published limit of
 ; 21 decoded across-screen floor rows at full down-tilt.
 lda pitch
 clc
 adc #12
 sta deckFirst
 ora paintOffset
 sta deckRow
 ora #128
 sta deckOrigin
 ; The first exposed tile is ceil(floorReach/2). Rows 49 and
 ; 50 leave no complete tile below. The roof still needs deckRow.
 lda floorReach
 cmp #49
 bcc :+
 rts
: adc #1
 lsr a
 sec
 sbc deckFirst
 bcs :+
 lda #0
: tax
 stx deckFirst
 ldy floorEntry,x
 sty deckEntry
 clc
 adc deckRow
 sta deckFirstRow
 lda #13
 sec
 sbc pitch
 sta deckRows
 tax
 lda floorBound,x
 ora #128
 sta deckCut
 and #31
 clc
 adc deckRow
 sta deckBound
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
 jmp gridLines

; Share the projection with the ceiling. The larger panels need
; only the first visible joint on each side. Double the spacing in
; taller rooms to keep the joins sparse at a greater clearance.
selectRoof:
 lda #0
 sta deckLimit
 lda deckRow
 and #31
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
 lda paintOffset
 sec
 sbc #1
 sta deckBound
 .ifdef ceilingReach
 lda deckRows
 sec
 sbc ceilingReach
 bcs :+
 lda #0
:
 .else
 lda #0
 .endif
 sta deckFirst
 clc
 adc #8
 sta deckEntry
 lda deckRow
 sec
 sbc deckFirst
 sta deckFirstRow
 lda deckRoof
 ldy #5
: cmp #7
 bcc gridLines
 iny
 lsr a
 jmp :-
@hidden:
 rts

; The lit edition uses 128-unit floor plates under the light pools.
; Each sample is four map units. Only the two lowest integer bits
; and the top three fractional bits contribute to the plate index.
.macro floorPhase hi,lo,out
 lda hi
 sta out
 lda lo
 .repeat 3
 asl a
 rol out
 .endrepeat
.endmacro

; A = height steps, Y = log2 spacing in the camera's fixed point.
gridLines:
 sta deckHeight
 cpy #5
 bne @scaled
 .ifdef HANGAR_LIGHTS
 floorPhase px,fx,floU
 floorPhase py,fy,floV
 .else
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
 .endif
 jmp @origin
@scaled:
 ; The scaled roof rounds the camera down by one or more full
 ; octaves. Work from its integer byte for the six- and seven-bit
 ; shifts, bringing over just the one or two fractional bits used.
 cpy #8
 bcs @whole
 lda fx
 sta camU
 lda fy
 sta camV
 lda px
 asl camU
 rol a
 cpy #6
 bne :+
 asl camU
 rol a
: sta floU
 lda py
 asl camV
 rol a
 cpy #6
 bne :+
 asl camV
 rol a
: sta floV
 jmp @origin
@whole:
 lda px
 sta floU
 lda py
 sta floV
: cpy #8
 beq @origin
 lsr floU
 lsr floV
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
 ldx deckHeight
 cpx #5
 bne @scale
 lda deckRoof
 bne @scale
 jmp walkGrid
@scale:
 ; Roof panels always use the 16-sample period, with coordinates
 ; scaled above. Pick the period once for the four directions.
 lda #16
 .ifdef HANGAR_LIGHTS
 ldy deckRoof
 bne :+
 lda #PLATE_PERIOD
:
 .endif
 sta deckSpacing
 sec
 sbc #1
 sta deckMask
 lda #13
 sta mappedA
 sta $8001
 lda depthLo,x
 sta ptr
 lda depthHi,x
 sta ptr+1
 lda #0
 sta deckAxis
 tax
 sec
 sbc yaw
@normal:
 sta deckDirection
 bpl :+
 eor #255
 clc
 adc #1
: cmp #92
 bcc :+
 jmp @skip
: tay
 lda rowLo,y
 sta dPtr
 lda rowHi,y
 sta dPtr+1
 ldy deckAxis
 lda deckCoord,y
 and deckMask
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
 adc deckSpacing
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
 inc deckAxis
 lda deckAxis
 cmp #4
 bcs :+
 lda deckDirection
 adc #64
 jmp @normal
: stx deckLimit
 lda deckRoof
 bne :+
 jmp drawDeck
: rts

; At walking height depth = round(5*d/5). Each bearing has at
; most three eligible lines, all in one bank. Plate spacing is two
; pages in the standard build and four in the lit build.
; Starting at d+32, skip it if it reaches the cutoff of 44.
; Testing the nearest joint for vertical projection suffices since
; the greatest vertical limit is 11. Preserve drawLines order by
; walking the axes and their joints backwards.
.macro drawBatch name
 .scope
 cpx #12
 bcs mid
 jsr name
mid:
 .ifdef HANGAR_LIGHTS
 lda ptr+1
 sec
 sbc #4
 sta ptr+1
 .else
 dec ptr+1
 dec ptr+1
 jsr name
 dec ptr+1
 dec ptr+1
 .endif
 ldy deckDirection
 lda deckSide
 cmp verticalLimit,y
 bcc upright
 jsr name
 jmp advance
 .endscope
.endmacro

walkGrid:
 .scope
 lda #3
 sta deckAxis
 lda #192
 sec
 sbc yaw
axis:
 sta deckDirection
 cmp #92
 bcc active
 cmp #165
 bcs active
 jmp advance
active:
 tay
 lda deckBank,y
 sta mappedA
 sta $8001
 ldx deckAxis
 lda deckCoord,x
 and #(PLATE_PERIOD-1)
 sta deckSide
 tax
 lda phaseByte,x
 sta ptr
 lda phasePage,x
 ora deckPages,y
 sta ptr+1
 tya
 beq square
 bmi back
 drawBatch deckAcross
back:
 drawBatch deckAcrossBack
square:
 drawBatch deckLevel
upright:
 ldy #23
 lda (ptr),y
 cmp deckRows
 bcs advance
 ldy deckDirection
 jsr deckAlong
advance:
 dec deckAxis
 bmi done
 lda deckDirection
 sec
 sbc #64
 jmp axis
done:
 rts
 ; The first across-line call starts 32 distances ahead. Its
 ; low byte repeats every eight distances, the page advances by four.
 phaseByte = deckKeyByte
 phasePage = deckKeyPage + 32
 .endscope

; Execute the drawing code from $8000 while the bank at $a000
; holds the shape groups or post addresses for one straight line.
.macro drawLines upper, bank, pages, limit, along, across, reverse
.local lines,upright,back,square,keyPage,keyByte
 ldx deckLimit
 bne lines
 rts
lines:
 dex
 stx deckLimit
 ldy deckNormals,x
 lda bank,y
 sta mappedA
 sta $8001
 lda deckKeys,x
 tax
 lda keyPage,x
 ora pages,y
 sta ptr+1
 lda keyByte,x
 sta ptr
 txa
 cmp limit,y
 bcc upright
 tya
 beq square
 bmi back
 jsr across
 ldx deckLimit
 bne lines
 rts
back:
 jsr reverse
 ldx deckLimit
 bne lines
 rts
square:
 .if upper
 jsr roofLevel
 .else
 jsr deckLevel
 .endif
 ldx deckLimit
 bne lines
 rts
upright:
 jsr along
 ldx deckLimit
 bne lines
 rts
 .if !upper
deckKeyPage:
 .endif
keyPage: .repeat 64,I
 .byte I/8
.endrepeat
 .if !upper
deckKeyByte:
 .endif
keyByte: .repeat 64,I
 .byte (I .mod 8)*32
.endrepeat
.endmacro

drawDeck:
 drawLines 0, deckBank, deckPages, verticalLimit, deckAlong, deckAcross, deckAcrossBack

; The first eight bytes each describe four successive tile shapes.
; Bytes 8..30 select the first sample for each near clip. Positive
; entries give the first column on deckFirstRow. A negative entry
; gives a row biased by 128, or 255 for an empty run. Adding the
; similarly biased deckOrigin cancels bit 7. A horizontal line can
; advance by only 0 or 1 row between consecutive columns.
.macro acrossLine name,reverse,upper,step,blue,steel
name:
 .scope
 ldy deckEntry
 lda (ptr),y
 bpl clipped
 .if upper
 cmp #255
 bcc :+
 rts
: eor #255
 .else
 cmp deckCut
 bcc :+
 rts
:
 .endif
 adc deckOrigin
 tax
 jmp first
clipped:
 ldx deckFirstRow
 .if upper
 dex
 .endif
 tay
 lda jumpLo,y
 sta dPtr
 lda jumpHi,y
 sta dPtr+1
 tya
 lsr a
 lsr a
 tay
 lda (ptr),y
 tay
 jmp (dPtr)
first:
 .repeat 32,I
  .if I .mod 4 = 0
  ldy #(I/4)
  lda (ptr),y
  tay
  .endif
  .ident(.sprintf("sample%d",I)):
  .scope
  C = I+(31-2*I)*reverse
  here = columns+128*(C .mod 16)+32*(C/16)
  offset = (I .mod 4)*seamCount
  lda here,x
  .if upper
  cmp #CEILING
  bne next
  .else
  cmp #DECK
  beq paint
  cmp #CARPET
  bne next
  lda blue+offset,y
  jmp put
  .endif
paint:
  lda steel+offset,y
put:
  sta here,x
next:
  .if I < 31
   .if (I .mod 4) = 3
   cpy #seamSplit
   bcc skip
   .else
   lda step+offset,y
   beq skip
   .endif
   .if upper
   dex
   .else
   inx
   .endif
   cpx deckBound
   bne skip
   rts
skip:
  .endif
  .endscope
 .endrepeat
 rts
jumpLo:
 .repeat 32,I
 .byte <.ident(.sprintf("sample%d",I))
 .endrepeat
jumpHi:
 .repeat 32,I
 .byte >.ident(.sprintf("sample%d",I))
 .endrepeat
 .endscope
.endmacro

acrossLine deckAcross,0,0,deckStep,edgeRowBlue,edgeRowSteel
acrossLine deckAcrossBack,1,0,deckStep,edgeBackBlue,edgeBackSteel

; Facing a cardinal direction, all the crosswise joints are parallel
; to a tile row. Resolve the address and both pigments just once.
deckLevel:
 ldy deckEntry
 lda (ptr),y
 cmp deckCut
 bcc :+
 rts
: adc deckOrigin
 tax
 ldy #0
 lda (ptr),y
 tay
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

; Pack only the five shapes emitted by the projector. Mirroring
; flips bits 7 and 5 of the low byte and all three page bits.
.macro drawPosts upper,normal,mirror
 .local back,postLow,postPage,twice
 ; Each projected line starts on a 32-byte boundary. Trim rows
 ; near the horizon by biasing the source and reducing the count.
 lda deckFirst
 ora ptr
 sta ptr
 tya
 bmi back
 .repeat 2,reverse
  .if reverse
back:
  .endif
  .scope
 lda deckRows
 sec
 sbc deckFirst
 tay
 dey
loop:
 lda (ptr),y
 cmp #255
 beq skip
 tax
 lda postLow,x
 .if reverse
 eor #$a0
 .endif
 adc deckFirstRow
 .if upper
 ; The load and store both add Y. Subtract 2*Y+1 now to
 ; address horizon-1-Y. Carry is clear from the byte sum.
 sbc twice,y
 .endif
 sta columnPtr
 lda postPage,x
 .if reverse
 eor #7
 .endif
 .if upper
 sbc #0
 .endif
 sta columnPtr+1
 lda (columnPtr),y
 .if upper
 cmp #CEILING
 bne skip
 .else
 cmp #DECK
 beq paint
 cmp #CARPET
 bne skip
 .if reverse
 lda postBlueBack,x
 .else
 lda postBlue,x
 .endif
 jmp step
 .endif
paint:
 .if reverse
 lda mirror,x
 .else
 lda normal,x
 .endif
step:
 sta (columnPtr),y
skip:
 dey
 bpl loop
 rts
  .endscope
 .endrepeat
 .if upper
twice: .repeat 23,I
 .byte 2*I
.endrepeat
 .endif
postLow: .repeat 160,I
 .byte <(columns+128*((I/5) .mod 16)+32*(I/80))
.endrepeat
postPage: .repeat 160,I
 .byte >(columns+128*((I/5) .mod 16)+32*(I/80))
.endrepeat
.endmacro

deckAlong:
 drawPosts 0, postGray, postGrayBack

; Select the empty entry for a clip past the across-line limit.
.pushseg
.segment "CODE"
floorEntry: .repeat 23,I
 .if I<21
 .byte I+8
 .else
 .byte 31
 .endif
.endrepeat
floorBound: .repeat 24,I
 .byte .min(21,I)
.endrepeat
.popseg
; Both switched code banks begin at $8000. Keep the three
; signed bearing tables page-aligned for indexed reads.
.res (-( * - lightCeiling)) & $ff, $ff
.include "deck.inc"
