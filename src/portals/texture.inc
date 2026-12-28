; The depth and ray angle locate a sample along the wall. The 6502
; selects a narrow strip, then draws only its visible vertical interval.
phasePtr = rowptr
prepareTexture:
 lda normal,y
 sta angleKey
 clc
 adc yaw
 tax
 and #63
 beq @square
 lda termXH,y
 jmp @save
@square:
 txa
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
 .repeat 4
 asl a
 .endrepeat
@save:
 sta uBase
 ; The phase bank and plane projection bank share a 128-byte
 ; row stride. Clamp the plane distance to log bins 16 through 79.
 ldy distance
 lda planeHigh+16,y
 sec
 sbc #$20
 sta phasePtr+1
 lda planeLow+16,y
 sta phasePtr
 ldx paintID
 lda textureBanks,x
 cmp #16
 bcs @material
 ldx sid
 lda ceilZ,x
 sec
 sbc floorZ,x
 cmp #13
 lda #14
 bcc :+
 lda #56
: sta textureBank
 lda angleKey
 clc
 adc yaw
 clc
 adc #32
 and #64
 beq @anchored
 inc textureBank
 bne @anchored
@material:
 sta textureBank
@anchored:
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
 ; One of eight 1 KiB groups, each containing all sixteen scales.
 and #$e0
 lsr a
 lsr a
 lsr a
 sta uOffset
 lda textureBank
 sta $8001
 ldy qval
 lda profileScale,y
 ora vPhase
 tay
 lda heightPhase,y
 clc
 adc scrollY
 sta texturePtr
 lda heightPhaseHi,y
 ora uOffset
 adc #0
 sta texturePtr+1
 lda clipMax
 lsr a
 sta nextClip
 lda clipMin
 lsr a
 tay
 bcc @whole
 lda (columnPtr),y
 and #$f0
 ora #$02
 sta (columnPtr),y
 iny
@whole:
 sty runStart
 tya
 sec
 sbc nextClip
 bcs copyTail
 tay
 lda copyJump+22-256,y
 sta jumpTo
 ldy runStart
 jmp (jumpTo)
copyTail:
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
 lda paintID
 cmp #3
 bne @return
 ; Lock the hazard rail to the last whole row on the door. A repeated
 ; texture alone can put it outside the slab at fractional heights.
 lda clipMax
 cmp #44
 bcs @return
 sec
 sbc clipMin
 cmp #3
 bcc @return
 ldy nextClip
 dey
 lda #HAZARD
 sta (columnPtr),y
 tya
 and #1
 beq @return
 lda clipMax
 sec
 sbc clipMin
 cmp #5
 bcc @return
 dey
 lda #SILL
 sta (columnPtr),y
@return:
 rts

textureBanks: .byte 14,15,16,17,18,19,15,14,20,59,17,21,16,14,14,16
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
