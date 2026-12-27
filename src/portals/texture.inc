; The depth and ray angle locate a sample along the wall. The 6502
; selects a narrow strip, then draws only its visible vertical interval.
prepareTexture:
 lda normal,y
 sta angleKey
 clc
 adc yaw
 clc
 adc #32
 and #$c0
 cmp #64
 beq @minusX
 cmp #128
 beq @minusY
 cmp #192
 beq @plusX
 lda qy
 jmp @positive
@minusY:
 lda qy
 jmp @negative
@minusX:
 lda qx
@negative:
 eor #255
 jmp @positive
@plusX:
 lda qx
@positive:
 sec
 rol a
 sta uBase
 ldx paintID
 lda textureBanks,x
 sta textureBank
 lda materialPage,x
 sta texturePage
 lda materialMask,x
 sta uMask
 ; Anchor a moving door at its bottom. From the lift the high
 ; passage is fixed, even as the player's own floor changes height.
 ldx sid
 lda floorZ,x
 ldx nextSector
 cpx #255
 beq @anchor
 lda paintID
 cmp #3
 bne @ledge
 lda ceilZ,x
 jmp @anchor
@ledge:
 lda floorZ,x
@anchor:
 clc
 adc #5
 sec
 sbc eyeZ
 asl a
 asl a
 asl a
 asl a
 sta vPhase
 rts

textured:
 ; $8000 holds a signed texture offset by distance and bearing.
 lda #6
 sta bankSelect
 sta $8000
 lda #58
 sta $8001
 lda qval
 clc
 adc rayAdjust,x
 cmp #96
 bcc :+
 lda #95
: cmp #32
 bcs :+
 lda #32
: sec
 sbc #32
 lsr a
 ora #$80
 sta texturePtr+1
 lda #0
 ror a
 sta texturePtr
 lda rayTangents,x
 sec
 sbc angleKey
 and #127
 tay
 lda (texturePtr),y
 clc
 adc uBase
 ; The horizontal phase repeats every 128 WAD units.
 and uMask
 beq :+
 lda #128
: sta uOffset
 lda textureBank
 sta $8001
 ldy qval
 lda profileScale,y
 ora texturePage
 sta texturePtr+1
 lda profileScale,y
 ora vPhase
 tay
 lda heightPhase,y
 ora uOffset
 sec
 sbc pitch
 sta texturePtr
 lda clipMax
 lsr a
 sta nextClip
 lda clipMin
 lsr a
 tay
 bcc @whole
 lda (columnPtr),y
 and #$f0
 ora #$07
 sta (columnPtr),y
 iny
@whole:
 cpy nextClip
 bcs @end
: lda (texturePtr),y
 sta (columnPtr),y
 iny
 cpy nextClip
 bcc :-
@end:
 lda clipMax
 lsr a
 bcc @done
 lda (columnPtr),y
 and #$0f
 ora #$40
 sta (columnPtr),y
@done:
 lda #2
 sta $8001
 rts

textureBanks: .byte 4,4,59,59,60,60,4,4,61,59,59,61,59,4,4,59
materialPage: .byte $80,$90,$80,$90,$80,$90,$80,$90,$80,$80,$90,$90,$80,$80,$80,$80
materialMask: .byte 8,16,8,16,8,16,8,16,8,8,16,8,8,8,8,8
rayAdjust: .byte 3,3,3,2,2,2,1,1,1,1,1,0,0,0,0,0,0,0,0,0,0,1,1,1,1,1,2,2,2,3,3,3
rayTangents: .byte 37,38,40,41,43,44,46,48,49,51,53,55,57,59,61,63,65,67,69,71,73,75,77,79,80,82,84,85,87,88,90,91
profileScale:
.repeat 128,I
 .if I<30
 .byte 0
 .elseif I>=90
 .byte 15
 .else
 .byte (I-30)/4
 .endif
.endrepeat
