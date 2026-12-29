; The depth and ray angle locate a sample along the wall. The 6502
; selects a narrow strip, then draws only its visible vertical interval.
phasePtr = rowptr
prepareTexture:
 lda fanActive
 beq deriveTexture
 lda surfaceBank,y
 beq @first
 sta textureBank
 lda termXH,y
 sta uBase
 lda surfaceLow,y
 sta phasePtr
 lda surfaceHigh,y
 sta phasePtr+1
 lda surfaceV,y
 sta vPhase
 rts
@first:
 ; Changing heading changes the ray, but leaves the tangent origin,
 ; scale-table base and vertical material anchor at this edge alone.
 jsr deriveTexture
 ldy pIndex
 lda uBase
 sta termXH,y
 lda phasePtr
 sta surfaceLow,y
 lda phasePtr+1
 sta surfaceHigh,y
 lda vPhase
 sta surfaceV,y
 lda textureBank
 sta surfaceBank,y
 rts

deriveTexture:
 ldx normal,y
 txa
 and #63
 bne @sloped
 lda axisU,x
 bne @save
@sloped:
 lda termXH,y
@save:
 sta uBase
 ldx paintID
 lda textureBanks,x
 bpl @material
 ; For moving sectors the material holds the short texture bank
 ; with the high bit set. Its tall counterpart is 42 banks later.
 and #127
 sta textureBank
 ldx sid
 lda ceilZ,x
 sec
 sbc floorZ,x
 cmp #13
 bcc @anchored
 lda textureBank
 adc #41
@material:
 sta textureBank
@anchored:
 ; Anchor a moving door at its bottom. From the lift the high
 ; passage is fixed, even as the player's own floor changes height.
 ldx nextSector
 bmi @front
 lda paintID
 cmp #3
 bne @ledge
 lda ceilZ,x
 jmp @anchor
@front:
 ldx sid
@ledge:
 lda floorZ,x
@anchor:
 clc
 adc phaseBias
 ; The low nibble is the height modulo 16. With the 197-step
 ; bias and all legal Hangar eye heights the index is 128..255.
 tay
 lda texturePhase-128,y
 sta vPhase
 ; The phase bank and plane projection bank share a 128-byte
 ; row stride. Clamp the plane distance to log bins 16 through 79.
 ldy distance
 lda phasePage,y
 sta phasePtr+1
 lda planeLow+16,y
 sta phasePtr
 rts

.macro mapTexture kernel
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
 ; The shifts of a masked offset left C clear. The texture
 ; group occupies disjoint high-byte bits, so a single ADC also
 ; carries a possible page crossing from the vertical scroll.
 lda heightPhase,y
 adc scrollY
 sta texturePtr
 lda heightPhaseHi,y
 adc uOffset
 sta texturePtr+1
 ldy runStart
 jmp (kernel)
.endmacro

; The rim path has at least five exposed half tiles. Removing its
; two silhouette rows always leaves at least one whole texture row.
copyRim:
 sty runStart
 tya
 sec
 sbc nextClip
 tay
 lda copyJump+25-256,y
 sta rimJump
 mapTexture rimJump

textured:
 ; Paint partial tiles and any door trim outside the texture run.
 lda clipMax
 lsr a
 sta nextClip
 bcc @door
 tay
 lda (columnPtr),y
 and #$0f
 ora #$40
 sta (columnPtr),y
@door:
 lda paintID
 cmp #3
 bne @head
 lda clipMax
 cmp #50
 bcs @head
 sec
 sbc clipMin
 cmp #3
 bcc @head
 ldy nextClip
 dey
 sty nextClip
 lda #HAZARD
 sta (columnPtr),y
 tya
 and #1
 beq @head
 lda clipMax
 sec
 sbc clipMin
 cmp #5
 bcc @head
 dey
 sty nextClip
 lda #SILL
 sta (columnPtr),y
@head:
 lda clipMin
 lsr a
 tay
 bcc copyWhole
 lda (columnPtr),y
 and #$f0
 ora #$02
 sta (columnPtr),y
 iny
 jmp copyWhole
; A tall lower face has a lip followed by its texture. On an even
; start the lip and the texture's first half-tile both use ink 2.
; Exclude the entire tile from the copy in either case.
texturedStep:
 lda clipMax
 lsr a
 sta nextClip
 bcc :+
 tay
 lda (columnPtr),y
 and #$0f
 ora #$40
 sta (columnPtr),y
: lda clipMin
 lsr a
 tay
 lda #$22
 bcc :+
 lda (columnPtr),y
 and #$70
 ora #2
: sta (columnPtr),y
 iny
copyWhole:
 sty runStart
 tya
 sec
 sbc nextClip
 bcs @return
 tay
 lda copyJump+25-256,y
 sta jumpTo
 mapTexture jumpTo
@return:
 rts
