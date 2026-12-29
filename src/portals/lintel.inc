; An uninterrupted ceiling above a textured lintel can be drawn as
; one run. Equal projected depths keep the same vertical cut and
; scale. Horizontal texture sampling and actor tests remain per ray.
lintelJump = mx
lintelMix = screenx
lintelHigh = basetile

startLintel:
 ; Back height and depth are monotone over this interval. If both
 ; ends sit at or above the top, only the actor comparisons survive.
 ldy col
 lda (scalePtr),y
 clc
 adc distance
 bmi @prepare
 tay
 lda (stepY3),y
 cmp horizon
 bcc :+
 bne @prepare
: ldy endCol
 dey
 lda (scalePtr),y
 clc
 adc distance
 bmi @prepare
 tay
 lda (stepY3),y
 cmp horizon
 bcc :+
 bne @prepare
: jmp openPortal
@prepare:
 ldy pIndex
 sty lastTextureStrip
 jsr prepareTexture
 lda #>lintelFill
 sta lintelJump+1
 lda ceilingInk
 and #$70
 ora #2
 sta lintelMix
 lda #255
 sta qval
 ldx col
lintelColumn:
 lda topClip,x
 beq :+
 jmp regularCeiling
:
 projectedDepth
 cmp actDepth,x
 bcc :+
 sta qval
 jsr testOpening
 jmp lintelDepth
: cmp qval
 beq lintelDraw
 sta qval
lintelDepth:
 tay
 lda (stepY1),y
 sec
 sbc horizon
 bcs :+
 lda #0
: sta cutTop
 lda (stepY3),y
 sec
 sbc horizon
 bcs :+
 jmp regularCeiling
: cmp #51
 bcc :+
 jmp regularCeiling
: sta clipMax
 sec
 sbc cutTop
 cmp #5
 bcc regularCeiling
 lda clipMax
 lsr a
 sta nextClip
 lda cutTop
 lsr a
 tay
 lda lintelFrom,y
 sta lintelJump
 tya
 adc #0
 sta runStart
 sec
 sbc nextClip
 tay
 lda copyJump+25-256,y
 sta jumpTo
 ldy runStart
 noteRoof
 ldy qval
 lda profileScale,y
 ora vPhase
 tay
 lda heightPhase,y
 clc
 adc scrollY
 sta texturePtr
 lda heightPhaseHi,y
 adc #0
 sta lintelHigh
lintelDraw:
 lda bottomClip,x
 cmp clipMax
 bcc regularCeiling
 pointColumn
 lda clipMax
 sta topClip,x
 lsr a
 bcc :+
 tay
 lda (columnPtr),y
 and #$0f
 ora #$40
 sta (columnPtr),y
: lda cutTop
 lsr a
 lda ceilingInk
 ldy #0
 jmp (lintelJump)
regularCeiling:
 jmp slowCeiling

; The uppermost texture nibble shares a tile with the last ceiling
; half when cutTop is odd. Both sides are known, so write them once.
.align $100
lintelFill:
 .repeat 25
 sta (columnPtr),y
 iny
 .endrepeat
 bcc :+
 lda lintelMix
 sta (columnPtr),y
: jsr sampleLintel
 inx
 cpx endCol
 beq :+
 jmp lintelColumn
: jmp (advanceStrip)
sampleLintel:
 lda #58
 sta $8001
 lda rayTangents,x
 sec
 sbc angleKey
 and #127
 tay
 lda (phasePtr),y
 clc
 adc uBase
 and #$e0
 lsr a
 lsr a
 lsr a
 adc lintelHigh
 sta texturePtr+1
 lda textureBank
 sta $8001
 ldy runStart
 jmp (jumpTo)

lintelFrom: .repeat 26,I
 .byte <(lintelFill+3*(25-I))
.endrepeat
