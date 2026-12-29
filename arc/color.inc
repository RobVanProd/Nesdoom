; Attribute rows outside the wall interval can use a uniform palette.
; Track the left and right halves independently until chooseColors.
tintStart=texOffset
tintEnd=wMask
rightStart=ftop
rightEnd=fbot
stairExtent=slope

; Shared seams begin four tiles away from the horizon. Across every
; legal pitch, the last roof seam is on row 11 and the first floor seam
; is on row 13. Select their tint table at assembly time.
; Sample opposing tile centers in each 16 x 16 palette quadrant.
; The background's floor color applies only on quadrants facing the deck.
; X selects a half of one of the two pictures in work RAM. The first
; two quadrants share a row with the blank strip above the playfield.
.macro vote first, row, quadrant, deck
 .local pigment
 .if row<13
 pigment = ceilingVote+deck*512
 .else
 pigment = tileVote+deck*512
 .endif
 .if row < 0
 ldy columns+128*(first),x
 lda pigment,y
 ldy columns+128*(first+1),x
 .else
 ldy columns+128*(first)+row,x
 lda pigment,y
 ldy columns+128*(first+1)+row+1,x
 .endif
 ora pigment,y
 tay
 .if quadrant = 0
 lda color0,y
 sta decoded
 .elseif quadrant = 1
 lda color1,y
 ora decoded
 sta decoded
 .elseif quadrant = 2
 lda color2,y
 ora decoded
 sta decoded
 .else
 lda color3,y
 ora decoded
 .endif
.endmacro


chooseColors:
 ldx room
 lda deckTint,x
 beq :+
 ; A blue deck may contain neutral stair tiles. The first stamp
 ; can reach eight rows below the horizon. Any second stamp records
 ; its actual end row. A gray deck and steel risers both vote zero.
 ldy vRamp
 beq :+
 lda stairExtent
 bne @extend
 lda #8
@extend:
 clc
 adc viewMid
 cmp tintEnd
 bcc @other
 sta tintEnd
@other:
 cmp rightEnd
 bcc @blue
 sta rightEnd
 jmp @blue
: ldx paintOffset
 cmp #0
 bne @blue
 jsr grayPair
 jsr nextTint
 jmp grayPair
@blue:
 ldx paintOffset
 jsr bluePair
 jsr nextTint
 jmp bluePair
nextTint:
 lda rightStart
 sta tintStart
 lda rightEnd
 sta tintEnd
 txa
 ora #32
 tax
 rts

; Only skip an entire attribute row if all eight samples per byte
; lie outside the wall and shutter range. Quadrants below the last
; pair still use the two status colors for this half of the image.
.macro tintRow R,D
 .local detail,done
 .if .defined(INSTRUMENTS) .and R=6
 ; In this layout all four quadrants belong to the dashboard.
 .repeat 4,C
 lda hudPalette+2*C,x
 sta tintGrid+R*4+C,x
 .endrepeat
 .exitmacro
 .endif
 .if R<3
 lda tintStart
 cmp #4*R+3
 bcc detail
.ifdef VAULT
 lda #$55
.else
 lda #0
.endif
 .repeat 4,C
 sta tintGrid+R*4+C,x
 .endrepeat
 jmp done
 .elseif R>3
 lda tintEnd
 cmp #4*R
 bcs detail
 .if R<6
 lda #$aa*D
 .repeat 4,C
 sta tintGrid+R*4+C,x
 .endrepeat
 .else
 .repeat 4,C
 lda hudPalette+2*C,x
 .if D
 ora #$0a
 .endif
 sta tintGrid+R*4+C,x
 .endrepeat
 .endif
 jmp done
 .endif
detail:
 .repeat 4,C
 vote C*4,4*R-1,0,D
 vote C*4+2,4*R-1,1,D
 .if R < 6
 vote C*4,4*R+1,2,D
 vote C*4+2,4*R+1,3,D
 .else
 lda hudPalette+2*C,x
 ora decoded
 .endif
 sta tintGrid+R*4+C,x
 .endrepeat
done:
.endmacro

; Two sets of color tables bake the deck bit into the existing loads.
; Keep the quadrant rule identical for both halves of both CPU buffers.
.repeat 2,D
 .if D=0
grayPair:
 .else
bluePair:
 .endif
 .repeat 7,R
 tintRow R,D
 .endrepeat
 rts
.endrepeat

; Four health/ammo/armor/kill blocks, repeated for both CPU buffers.
hudPalette:
.repeat 2
 .ifdef INSTRUMENTS
 .byte $aa,0,0,0,$55,0,0,0
 .else
 .byte $00,0,$00,0,$50,0,$50,0
 .endif
 .res 24,0
 .ifdef INSTRUMENTS
 .byte $ff,0,0,0,0,0,$55,0
 .else
 .byte $a0,0,$a0,0,$f0,0,$f0,0
 .endif
 .res 24,0
.endrepeat


.ifdef VAULT
deckTint: .res 13,32
.else
deckTint: .byte 0,32,0,32,0,0,32,0,32,32,0,0,32
.endif
.include "tint.inc"
