; Each horizontal interval can have walls behind a lower ledge and
; under a higher ceiling. Keep the remaining vertical opening per column.
.macro setPlane base, pointer
.local ready,high,low
 lda base,x
 sec
 sbc eyeZ
 clc
 adc #32
 bmi low
 cmp #64
 bcc ready
 lda #63
 bne ready
low:
 lda #0
ready:
 lsr a
 ora #$a0
 sta pointer+1
 lda #0
 ror a
 sta pointer
.endmacro

.macro cut pointer
.local low,ok,testBottom
 ldy qval
 lda (pointer),y
 sec
 sbc horizon
 bcc low
 cmp cutTop
 bcs testBottom
low:
 lda cutTop
testBottom:
 cmp cutFloor
 bcc ok
 lda cutFloor
ok:
.endmacro

rasterize:
 lda pitch
 asl a
 sta decoded
 lda #22
 sec
 sbc decoded
 sta horizon
 lda #2
 jsr switch8
 lda #3
 jsr switchA
 lda #0
 sta pIndex
 sta useLine
 ldx #31
strip_init:
 lda #0
 sta topClip,x
 sta wallPalette,x
 lda #44
 sta bottomClip,x
 lda #127
 sta zbuf,x
 dex
 bpl strip_init
nextStrip:
 ldy pIndex
 cpy spanCount
 bcc setupStrip
 jmp attributes
setupStrip:
 lda xLeft,y
 sta col
 lda xRight,y
 sta endCol
 lda termXL,y
 sta distance
 lda normal,y
 lsr a
 lsr a
 lsr a
 ora #$80
 sta scalePtr+1
 lda normal,y
 asl a
 asl a
 asl a
 asl a
 asl a
 sta scalePtr
 lda skin,y
 sta paintID
 lda #0
 sta lightStep
 sta wallLower
 ldx paintID
 lda tints,x
 sta nearShade
 ldx fromSector,y
 stx sid
 lda planeType,x
 sta farShade
 and #32
 beq strip_dry
 lda #$33
 bne strip_ink
strip_dry:
 lda farShade
 and #4
 beq :+
 lda #$44
 bne strip_ink
: lda #$22
strip_ink:
 sta floorInk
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
 and #36
 beq strip_ceiling
strip_paintFloor:
 lda #64
 sta faceBits
strip_ceiling:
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
 bpl enterColumn
 setPlane ceilZ,stepY1
enterColumn:
 ldx col
 lda topClip,x
 cmp bottomClip,x
 bcc :+
 jmp skipColumn
: sta cutTop
 lda bottomClip,x
 sta cutFloor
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
 cut stepY1
 cmp cutTop
 beq strip_floor
 sta clipMax
 ldy cutTop
 sty clipMin
 sta cutTop
 lda farShade
 and #64
 beq :+
 jsr skyStrip
 jmp strip_floor
: lda farShade
 and #16
 beq :+
 lda #$55
 bne strip_ceil
: lda #$11
strip_ceil:
 jsr fillBand
strip_floor:
 bit faceBits
 bvc strip_close
 cut stepY0
 cmp cutFloor
 beq strip_close
 sta clipMin
 ldy cutFloor
 sty clipMax
 sta cutFloor
 lda floorInk
strip_ground:
 ; Mark the front lip of a descending tread when it is wide enough.
 ldy wallLower
 beq strip_flat
 ldy clipMin
 iny
 cpy clipMax
 bcs strip_flat
 pha
 lda clipMax
 pha
 sty clipMax
 lda #$77
 jsr fillBand
 inc clipMin
 pla
 sta clipMax
 pla
strip_flat:
 jsr fillBand
strip_close:
 lda mass
 beq :+
 jmp solidBand
:
 lda backCeil
 beq strip_lower
 cut stepY3
 cmp cutTop
 beq strip_lower
 sta clipMax
 ldy cutTop
 sty clipMin
 sta cutTop
 jsr relief
strip_lower:
 lda backDelta
 beq strip_pass
 bmi strip_pass
 cut stepY2
 cmp cutFloor
 beq strip_pass
 sta clipMin
 ldy cutFloor
 sty clipMax
 sta cutFloor
 ; A tread has just one bright leading lip. Repeating the lip
 ; through a tall riser would turn a single ledge into fake stairs.
 lda clipMax
 sec
 sbc clipMin
 cmp #2
 bcc strip_lip
 lda clipMax
 pha
 lda clipMin
 clc
 adc #1
 sta clipMax
 lda #$77
 jsr fillBand
 lda clipMax
 sta clipMin
 pla
 sta clipMax
 lda backDelta
 cmp #4
 bcc strip_small
 jsr relief
 jmp strip_pass
strip_small:
 lda #$66
 bne strip_drawStep
strip_lip:
 lda #$77
strip_drawStep:
 jsr fillBand
strip_pass:
 lda cutTop
 sta topClip,x
 lda cutFloor
 sta bottomClip,x
 jmp skipColumn
solidBand:
 lda qval
 sta zbuf,x
 lda wallPalette,x
 bpl :+
 and #3
 jmp :++
: lda nearShade
: sta wallPalette,x
 lda cutFloor
 sta clipMax
 lda cutTop
 sta clipMin
 sta bottomClip,x
 cmp cutFloor
 bcs @checkUse
 jsr textured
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
 inc col
 lda col
 cmp endCol
 beq :+
 jmp enterColumn
: inc pIndex
 jmp nextStrip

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
 sta (columnPtr),y
 iny
@whole:
 cpy nextClip
 bcs @end
 lda decoded
: sta (columnPtr),y
 iny
 cpy nextClip
 bcc :-
@end:
 lda clipMax
 lsr a
 bcc @done
 lda (columnPtr),y
 eor decoded
 and #$0f
 eor decoded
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
: lda nearShade
 ora #$80
 sta wallPalette,x
 jmp textured
@flat:
 lda #$44
 jmp fillBand

tints: .byte 1,1,3,2,0,2,3,3,0,3,1,0,1,0,1,3
screenLo: .repeat 32,I
 .byte <(columns+128*(I .mod 16)+32*(I/16))
.endrepeat
screenHi: .repeat 32,I
 .byte >(columns+128*(I .mod 16)+32*(I/16))
.endrepeat

attributes:
 ldx #0
 ldy #0
: lda wallPalette+3,x
 and #3
 asl a
 asl a
 ora wallPalette+1,x
 and #15
 sta decoded
 asl a
 asl a
 asl a
 asl a
 ora decoded
 sta colors,y
 sta upperColors,y
 sta lowerColors,y
 iny
 inx
 inx
 inx
 inx
 cpx #32
 bcc :-
 lda #32
 sta rays
 jmp ground

.include "texture.inc"

.include "planes.inc"
