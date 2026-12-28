; Whole tile codes. On a mixed tile mask each nibble to three bits.
CEILING = $11
LIP = $22
NUKAGE = $33
RISER = $44
CARPET = $55
DECK = $99
GLOW = $aa
TREAD = $cc

; Each horizontal interval can have walls behind a lower ledge and
; under a higher ceiling. Keep the remaining vertical opening per column.
heightBias = phaseU
ceilingInk = phaseV
; All E1M1 surfaces are within 64 height steps of the eye. Saturate
; the difference to the nearest representable projection at each end.
.macro setPlane base, pointer
 lda base,x
 clc
 adc heightBias
 tay
 lda planeHigh,y
 sta pointer+1
 lda planeLow,y
 sta pointer
.endmacro

; Projection is monotone along either side of a portal. If a surface
; is already occluded, leave the aperture and adjoining tile alone.
.macro clipAbove pointer, done
 ldy qval
 lda (pointer),y
 sec
 sbc horizon
 bcc done
 cmp cutTop
 bcc done
 beq done
 cmp cutFloor
 bcc :+
 lda cutFloor
 cmp cutTop
 beq done
: sta clipMax
 ldy cutTop
 sty clipMin
 sta cutTop
.endmacro

.macro clipBelow pointer, done
 ldy qval
 lda (pointer),y
 sec
 sbc horizon
 bcc :+
 cmp cutFloor
 bcs done
 cmp cutTop
 bcs :++
: lda cutTop
 cmp cutFloor
 beq done
: sta clipMin
 ldy cutFloor
 sty clipMax
 sta cutFloor
.endmacro

; Scratch bytes shared with the actor pass.
previousTop = tf
previousBottom = ang
capMode = mdx
backwards = mdy
jumpTo = xphase
runStart = yphase
rasterize:
 lda #>copyWall
 sta jumpTo+1
 lda #64
 sec
 sbc eyeZ
 sta heightBias
 lda #10
 sec
 sbc pitch
 sta scrollY
 lda pitch
 asl a
 sta decoded
 lda #20
 sec
 sbc decoded
 sta horizon
 ; The whole strip pass keeps R6 selected. Switching between
 ; projection tables and a texture needs one data write.
 lda #3
 jsr switchA
 lda #2
 jsr switch8
 lda #0
 sta pIndex
 sta useLine
 ; The renderer seeds every aperture on every view. Straight-line
 ; stores avoid the counter and indexed stores in this hot loop.
 lda #0
 .repeat 32,I
 sta topClip+I
 .endrepeat
 lda #50
 .repeat 32,I
 sta bottomClip+I
 .endrepeat
nextStrip:
 ldy pIndex
 cpy spanCount
 bcc setupStrip
 jmp attributes
setupStrip:
 lda termXL,y
 sta distance
 ldx normal,y
 bmi @west
 lda xLeft,y
 sta col
 lda xRight,y
 sta endCol
 lda #0
 beq @order
@west:
 lda xRight,y
 sec
 sbc #1
 sta col
 lda xLeft,y
 sec
 sbc #1
 sta endCol
 lda #4
@order:
 sta backwards
 lda scalePage,x
 sta scalePtr+1
 lda scaleByte,x
 sta scalePtr
 lda skin,y
 sta paintID
 lda #0
 sta lightStep
 sta wallLower
 ldx fromSector,y
 stx sid
 lda planeType,x
 sta farShade
 tax
 lda planeFloor,x
 cmp #NUKAGE
 bne :+
 lda clock
 lsr a
 lsr a
 lsr a
 and #3
 tay
 lda ripples,y
 ldy pIndex
: sta floorInk
 lda planeCeil,x
 sta ceilingInk
 ldx toSector,y
 stx nextSector
 cpx #255
 bne :+
 jmp markSolid
: lda floorZ,x
 cmp ceilZ,x
 bcc :+
 jmp markSolid
: lda #0
 sta mass
 sta backCeil
 sta faceBits
 ; Continuing through a portal with the same plane and material
 ; leaves no boundary to project on that side. Complete it later.
 lda planeType,x
 eor farShade
 sta surface
 ldy sid
 lda floorZ,x
 sec
 sbc floorZ,y
 sta backDelta
 beq strip_floorType
 bpl strip_rise
 inc wallLower
 bne strip_paintFloor
strip_rise:
 setPlane floorZ,stepY2
 jmp strip_paintFloor
strip_floorType:
 lda surface
 and #38
 beq strip_ceiling
strip_paintFloor:
 lda #64
 sta faceBits
strip_ceiling:
 ldy sid
 lda ceilZ,x
 cmp ceilZ,y
 beq strip_ceilType
 bcs strip_paintCeil
 inc backCeil
 setPlane ceilZ,stepY3
 jmp strip_paintCeil
strip_ceilType:
 lda surface
 and #80
 beq frontPlanes
strip_paintCeil:
 lda faceBits
 ora #128
 sta faceBits
 jmp frontPlanes
markSolid:
 ldx paintID
 lda outline,x
 ora backwards
 sta capMode
 lda #0
 sta previousTop
 lda #50
 sta previousBottom
 lda #1
 sta mass
 ldy pIndex
 jsr prepareTexture
 inc lightStep
 lda #192
 sta faceBits
frontPlanes:
 ldx sid
 bit faceBits
 bvc :+
 setPlane floorZ,stepY0
: bit faceBits
 bpl :+
 setPlane ceilZ,stepY1
: ldx col
enterColumn:
 lda topClip,x
 sta cutTop
 lda bottomClip,x
 cmp cutTop
 bne :+
 jmp skipColumn
: sta cutFloor
 lda screenLo,x
 ora paintOffset
 sta columnPtr
 lda screenHi,x
 sta columnPtr+1
 txa
 tay
 lda (scalePtr),y
 clc
 adc distance
 bpl :+
 lda #127
: sta qval
 cmp actDepth,x
 bcc :+
 jsr testActor
:
 bit faceBits
 bpl strip_floor
 clipAbove stepY1, strip_floor
 lda ceilingInk
 bne strip_ceil
 stx col
 jsr skyStrip
 jmp strip_floor
strip_ceil:
 jsr fillBand
strip_floor:
 bit faceBits
 bvc strip_close
 clipBelow stepY0, strip_close
 lda floorInk
strip_ground:
 ; Mark the front lip of a descending tread when it is wide enough.
 ldy wallLower
 beq strip_flat
 ldy clipMin
 iny
 cpy clipMax
 bcs strip_flat
 jsr singleLip
 inc clipMin
 lda floorInk
strip_flat:
 jsr fillBand
strip_close:
 lda mass
 beq :+
 jmp solidBand
:
 lda backCeil
 beq strip_lower
 clipAbove stepY3, strip_lower
 jsr relief
strip_lower:
 lda backDelta
 beq strip_pass
 bmi strip_pass
 clipBelow stepY2, strip_pass
 ; A tread has just one bright leading lip. Repeating the lip
 ; through a tall riser would turn a single ledge into fake stairs.
 lda clipMax
 sec
 sbc clipMin
 cmp #2
 bcc strip_lip
 jsr singleLip
 inc clipMin
 lda backDelta
 cmp #4
 bcc strip_small
 jsr relief
 jmp strip_pass
strip_small:
 lda #RISER
 jsr fillBand
 jmp strip_pass
strip_lip:
 jsr singleLip
strip_pass:
 lda cutTop
 sta topClip,x
 lda cutFloor
 sta bottomClip,x
 jmp skipColumn
solidBand:
 lda cutFloor
 sta clipMax
 lda cutTop
 sta clipMin
 sta bottomClip,x
 cmp cutFloor
 bcs @checkUse
 jsr textured
 lda capMode
 bmi @checkUse
 lda clipMax
 sec
 sbc clipMin
 cmp #5
 bcc @checkUse
 ; Apply an edge inside the current wall, from far to near within
 ; this span. When the projected height changes by a half tile the
 ; new pattern joins the previous strip at the same pixel.
 lda clipMin
 beq @base
 cmp previousTop
 sta previousTop
 rol a
 and #3
 ora capMode
 tay
 lda topRim,y
 sta decoded
 lda clipMin
 lsr a
 tay
 lda decoded
 sta (columnPtr),y
@base:
 lda previousBottom
 cmp clipMax
 lda clipMax
 sta previousBottom
 rol a
 and #3
 ora capMode
 tay
 lda bottomRim,y
 sta decoded
 ldy clipMax
 cpy #50
 beq @checkUse
 dey
 tya
 lsr a
 tay
 lda decoded
 sta (columnPtr),y
@checkUse:
 cpx #16
 bne skipColumn
 lda qval
 cmp #56
 bcs skipColumn
 lda paintID
 cmp #5
 bne :+
 lda #5
 sta useLine
: ldy #3
 lda nextSector
: cmp doorIds,y
 beq @found
 dey
 bpl :-
 jmp skipColumn
@found:
 iny
 sty useLine
skipColumn:
 lda backwards
 beq :+
 dex
 jmp :++
: inx
: cpx endCol
 beq :+
 jmp enterColumn
: inc pIndex
 jmp nextStrip

; A leading tread edge is always exactly one half tile.
singleLip:
 lda clipMin
 lsr a
 tay
 lda (columnPtr),y
 bcs @bottom
 and #$07
 ora #$20
 sta (columnPtr),y
 rts
@bottom:
 and #$70
 ora #$02
 sta (columnPtr),y
 rts

; Pair two four-pixel bands in a tile ID. Each band code occupies one
; nibble. Writes to half a tile preserve the adjoining material.
fillBand:
 sta decoded
 lda clipMax
 lsr a
 sta nextClip
 lda clipMin
 lsr a
 tay
 bcc @whole
 lda (columnPtr),y
 eor decoded
 and #$f0
 eor decoded
 and #$77
 sta (columnPtr),y
 iny
@whole:
 sty runStart
 tya
 sec
 sbc nextClip
 bcs fillTail
 tay
 lda fillJump+25-256,y
 sta jumpTo
 ldy runStart
 lda decoded
 jmp (jumpTo)
fillTail:
 lda clipMax
 lsr a
 bcc @done
 lda (columnPtr),y
 eor decoded
 and #$0f
 eor decoded
 and #$77
 sta (columnPtr),y
@done:
 rts

relief:
 lda clipMax
 sec
 sbc clipMin
 cmp #5
 bcc @flat
 lda lightStep
 bne :+
 txa
 pha
 ldy pIndex
 jsr prepareTexture
 inc lightStep
 pla
 tax
: jmp textured
@flat:
 lda #TREAD
 jmp fillBand


; Two short unrolled loops live on one CPU page, so each span
; need only set the low byte of its indirect jump. The count is
; start minus end, from -25 through -1. An empty run skips the jump.
.align $100
copyWall:
 .repeat 25
 lda (texturePtr),y
 sta (columnPtr),y
 iny
 .endrepeat
 jmp copyTail
fillSolid:
 .repeat 25
 sta (columnPtr),y
 iny
 .endrepeat
 jmp fillTail
.assert >copyWall = >(*-1), error, "span kernels cross page boundary"
copyJump: .repeat 25,I
 .byte <(copyWall+5*I)
.endrepeat
fillJump: .repeat 25,I
 .byte <(fillSolid+3*I)
.endrepeat

planeHigh:
.repeat 128,I
 .if I < 32
 .byte $a0
 .elseif I >= 96
 .byte $bf
 .else
 .byte $a0+(I-32)/2
 .endif
.endrepeat
planeLow:
.repeat 128,I
 .if I < 32
 .byte 0
 .elseif I >= 96
 .byte $80
 .else
 .byte (I .mod 2)*128
 .endif
.endrepeat
ripples: .byte NUKAGE,$b3,$bb,$3b
planeFloor:
.repeat 128,I
 .if I & 32
 .byte NUKAGE
 .elseif I & 2
 .byte CARPET
 .elseif I & 4
 .byte TREAD
 .else
 .byte DECK
 .endif
.endrepeat
planeCeil:
.repeat 128,I
 .if I & 64
 .byte 0
 .elseif I & 16
 .byte GLOW
 .else
 .byte CEILING
 .endif
.endrepeat
outline: .byte 0,0,128,128,128,128,0,0,128,128,128,128,128,0,0,128
scaleByte: .repeat 256,I
 .byte (I .mod 8)*32
.endrepeat
scalePage: .repeat 256,I
 .byte $80+I/8
.endrepeat
screenLo: .repeat 32,I
 .byte <(columns+128*(I .mod 16)+32*(I/16))
.endrepeat
screenHi: .repeat 32,I
 .byte >(columns+128*(I .mod 16)+32*(I/16))
.endrepeat

postLo: .repeat 256,I
 .byte <(columns+128*((I/8) .mod 16)+32*(I/128))
.endrepeat
postHi: .repeat 256,I
 .byte >(columns+128*((I/8) .mod 16)+32*(I/128))
.endrepeat

attributes:
 lda #32
 sta rays
 jmp ground

.include "texture.inc"

.include "planes.inc"
