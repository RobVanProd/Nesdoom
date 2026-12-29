; Rotate at a fixed ray origin. The quadrant limits and local wall
; planes are still in RAM from the last closed-bay cast. The angle of
; a ray in the room is independent of the current screen column.
; Project its raw distance again when its screen position changes.
tagged   = $7800
rawRange = $7900
along    = $7a00
faceType  = $7b00
baseZ    = $7c00
stepsZ   = $7d00
epoch    = $2b
rayAngle = $2c

spin:
 lda #6
 sta bankSelect
 sta $8000
 lda #44
 sec
 sbc feetZ
 lsr a
 lsr a
 tax
 .repeat 4,I
 lda crossing+I,x
 sta crossMap+I
 .endrepeat
 ldx room
 textureEnd endPtr,switchKind
 lda rayKey+7
 sta epoch
 lda #0
 sta tPtr
 ldx #31
@ray:
 lda yaw
 clc
 adc rayDelta,x
 tay
 lda tagged,y
 cmp epoch
 bne @missing
@copy:
 lda along,y
 sta wallU,x
 lda faceType,y
 sta wallKind,x
 lda stepsZ,y
 sta crossCount,x
 lda rawRange,y
 clc
 adc rayAdjust,x
.ifdef VAULT
 sta rayAbs,x
.endif
 sty rayAngle
 tay
 lda qClamp,y
 sta wallDepth,x
 ldy rayAngle
 ora baseZ,y
 sta wallBase,x
 dex
 bpl @ray
 rts
@missing:
 stx colRight
 sty rayAngle
 tya
 tax
 lda epoch
 sta tagged,x
 lda angleAbs,x
 ldy quadrant,x
 cmp firstSide,y
 bcs @side

 ; End wall. Use the same rounded tangents as chooseFace.
 lda bankX,x
 sta $8001
 lda pageXDir,x
 sta tPtr+1
 lda xRange,y
 tay
 cpx #128
 bcs @north
 lda py
 adc (tPtr),y
 bcc @end
@north:
 lda py
 sbc (tPtr),y
@end:
 sta along,x
 lda logDist,y
 clc
 adc invX,x
 bcc :+
 lda #255
: sta rawRange,x
 ldy along,x
 lda (endPtr),y
 sta faceType,x
 lda heightMap,y
 tay
 jmp @height

@side:
 sty sideSign
 lda bankY,x
 sta $8001
 lda pageYDir,x
 sta tPtr+1
 lda yRange,y
 sta edgeDist
 tya
 lsr a
 lda px
 ldy edgeDist
 bcs @west
 adc (tPtr),y
 jmp @clamp
@west:
 sbc (tPtr),y
 bcs @clamp
 lda #0
@clamp:
 cmp length
 bcc :+
 lda length
: sta edgeX
 clc
 adc #12
 sta along,x
 lda logDist,y
 clc
 adc invY,x
 bcc :+
 lda #255
: sta rawRange,x
 ldy edgeX
 lda sideBlock,y
 ldy sideSign
 ora sideTrim,y
 tay
 lda sides,y
 cmp #6
 bne :+
 lda switchKind
: sta faceType,x
 ldy sideSign
 lda sideHeight,y
 tay
@height:
 lda bandOffset,y
 sta baseZ,x
 lda crossMap,y
 sta stepsZ,x
 ldy rayAngle
 ldx colRight
 jmp @copy
