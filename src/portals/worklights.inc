; Light the completed work page, leaving its geometry, palette votes
; and sprites alone. R6 holds the projector and stamp code. R7 holds the
; height and ink tables alongside the interrupt's transfer routines.
.segment "PHYSICS"
spotX = col
spotY = endCol
caster = sid
sourceZ = planeLoPtr
separation = angleKey
shadowSide = decoded
eyeRow = clipMin
rayX = stepY0
rayY = stepY1

shadeFloor:
 lda #0
 sta sourceZ
 lda poolDepth
 beq @actors
 jsr lightDeck
@actors:
 ldx viscount
 beq @end
 dex
 stx caster
@next:
 jsr castShadow
 dec caster
 bpl @next
@end:
 rts

; Use the same horizontal projection as the ceiling light. On the floor
; the vertical displacement depends on eye clearance. Normalize depth
; from the current lighting grid (3, 6 or 12 map units per sample).
lightDeck:
 ldx currentSector
 lda eyeZ
 sec
 sbc floorZ,x
 bcc @skip
 cmp #16
 bcc :+
 lda #15
: tay
 lda lightRowLo,y
 sta ptr
 lda lightRowHi,y
 sta ptr+1
 lda ceilZ,x
 sec
 sbc eyeZ
 ldy poolDepth
 cmp #7
 bcc @low
 cmp #12
 bcc @ready
 tya
 asl a
 tay
 jmp @ready
@low:
 tya
 lsr a
 adc #0
 tay
@ready:
 lda sourceRange,y
 sta sourceZ
 lda pitch
 clc
 adc #12
 asl a
 asl a
 asl a
 adc #8
 sta eyeRow
 lda (ptr),y
 clc
 adc pitch
 clc
 adc #12
 cmp #27
 bcs @skip
 sta spotY
 lda poolScreen
 lsr a
 sta spotX
 cpy #22
 bcs :+
 jmp poolNear
: cpy #44
 bcs :+
 jmp poolMid
: jmp poolFar
@skip:
 rts

; Only actors admitted to this frame's OAM can receive a shadow.
; Start from the visible feet. Use a local contact patch if there
; is no lamp on the deck or its height is below the sample point.
castShadow:
 ldx caster
 txa
 asl a
 asl a
 tay
 lda onScreen,y
 cmp #ENCOUNT
 bcs @return
 lda shoeY,x
 sec
 sbc #7
 bcc @return
 lsr a
 lsr a
 lsr a
 sta spotY
 lda onScreen+2,y
 lsr a
 lsr a
 lsr a
 sta spotX
 lda sourceZ
 beq @draw
 jsr projectCast
 ldx caster
@draw:
 lda shoeScale,x
 cmp #60
 bcs :+
 jmp castNear
: cmp #70
 bcs :+
 jmp castMid
: jmp castFar
@return:
 rts

projectCast:
 ; H uses the actor's own sector elevation (onScreen + 1), which
 ; can differ from the player's. Clamp to the 2..31 table range.
 ldx currentSector
 lda ceilZ,x
 sec
 sbc onScreen+1,y
 bcc :+
 cmp #2
 bcs :++
: rts
: cmp #32
 bcc :+
 lda #31
: tax
 lda castXLo-2,x
 sta rayX
 lda castXHi-2,x
 sta rayX+1
 lda castYLo-2,x
 sta rayY
 lda castYHi-2,x
 sta rayY+1
 ; Subtract logarithms to get the relative depth. The indices
 ; start at -32 and end at +31. An equal depth has index 32.
 ldx caster
 lda sourceZ
 sec
 sbc shoeScale,x
 bcs :+
 lda #0
: cmp #64
 bcc :+
 lda #63
: sta separation
 ; Distance from the foot to the lamp's center, in half tiles.
 lda onScreen+2,y
 lsr a
 lsr a
 sec
 sbc poolScreen
 sta shadowSide
 bpl :+
 eor #255
 clc
 adc #1
: ldy separation
 cmp (rayX),y
 bcc @vertical
 ; A single tile for small and medium actors. The largest can
 ; cover a second tile when the offset crosses the next threshold.
 sbc (rayX),y
 ldx caster
 ldy shoeScale,x
 cpy #60
 bcs @one
 ldy separation
 sec
 sbc (rayX),y
 bcc @one
 cmp (rayX),y
 bcc @one
 bit shadowSide
 bmi :+
 inc spotX
 bne @one
: dec spotX
@one:
 bit shadowSide
 bmi @left
 inc spotX
 bne @vertical
@left:
 dec spotX
@vertical:
 ldx caster
 lda shoeY,x
 sec
 sbc eyeRow
 ; A large pitch can leave the foot more than 127 pixels above
 ; the horizon. Use carry for the sign of this unsigned difference.
 ldy #0
 bcs :+
 dey
 eor #255
 clc
 adc #1
: sty shadowSide
 ldy separation
 cmp (rayY),y
 bcc @exit
 ; Nearer lamps displace the shadow toward the horizon. Reverse
 ; the direction for an actor whose feet are above the horizon.
 tya
 sec
 sbc #32
 eor shadowSide
 bmi @up
 inc spotY
 rts
@up:
 dec spotY
@exit:
 rts

.macro stampAt radius, rise
 lda spotX
 sec
 sbc #radius
 sta spotX
 lda spotY
 sec
 sbc #rise
 sta spotY
.endmacro

; Each table maps a floor tile to one gradient. Unrelated tiles map to
; themselves. In particular a patch cannot cross a rail or erase a wall.
.macro paintDot ink
 .if .not .match({ink},{0})
 cpy #25
 bcs :+
 lda (columnPtr),y
 tax
 lda ink,x
 sta (columnPtr),y
:
 .endif
.endmacro

.macro stamp a0, a1, a2, a3, a4
.local next
 ldx spotX
 cpx #32
 bcs next
 lda screenLo,x
 ora paintOffset
 sta columnPtr
 lda screenHi,x
 sta columnPtr+1
 ldy spotY
 paintDot a0
 .ifnblank a1
 iny
 paintDot a1
 .endif
 .ifnblank a2
 iny
 paintDot a2
 .endif
 .ifnblank a3
 iny
 paintDot a3
 .endif
 .ifnblank a4
 iny
 paintDot a4
 .endif
next:
 inc spotX
.endmacro

.include "radiance.inc"
.segment "CODE"
