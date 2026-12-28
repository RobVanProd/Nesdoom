; Only draw full sky tiles that are exposed above a wall. Half tiles at a
; boundary share the same packed upper/lower codes as the other surfaces.
skyStrip:
 lda #31
 sta $8001
 lda yaw
 lsr a
 clc
 adc col
 and #31
 sta decoded
 lsr a
 lsr a
 lsr a
 ora #$9c
 sta texturePtr+1
 lda decoded
 asl a
 asl a
 asl a
 asl a
 asl a
 clc
 adc #10
 sec
 sbc pitch
 sta texturePtr
 lda clipMax
 lsr a
 sta nextClip
 lda clipMin
 lsr a
 tay
 bcc @full
 lda (columnPtr),y
 and #$f0
 ora #4
 sta (columnPtr),y
 iny
@full:
 cpy nextClip
 bcs @end
: lda (texturePtr),y
 sta (columnPtr),y
 iny
 cpy nextClip
 bcc :-
@end:
 lda clipMax
 and #1
 beq :+
 lda (columnPtr),y
 and #$0f
 ora #$40
 sta (columnPtr),y
: lda #2
 sta $8001
 rts

; The overlay pass executes from PRG bank 12 at $8000. The interrupt
; handlers stay fixed and restore any temporarily switched banks.
ground:
 lda #12
 jsr switch8
 jsr lightCeiling
 jsr projectDeck
 jsr selectRoof
 lda #4
 jsr switch8
 jsr projectRoof
 lda #13
 jsr switchA
 ldx paintOffset
 jsr chooseColors
 txa
 ora #32
 tax
 jmp chooseColors

; Resolve material votes from all four tiles sharing a 16 x 16 palette.
; X selects a half of one of the two pictures in work RAM. The first
; two quadrants share a row with the blank strip above the playfield.
.macro vote first, row, quadrant
 .if row < 0
 ldy columns+128*(first),x
 lda tileVote,y
 ldy columns+128*(first+1),x
 .else
 ldy columns+128*(first)+row,x
 lda tileVote,y
 ldy columns+128*(first+1)+row,x
 ora tileVote,y
 ldy columns+128*(first)+row+1,x
 ora tileVote,y
 ldy columns+128*(first+1)+row+1,x
 .endif
 ora tileVote,y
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

.segment "COLORS"
chooseColors:
 .repeat 7,R
 .repeat 4,C
 vote C*4,4*R-1,0
 vote C*4+2,4*R-1,1
 .if R < 6
 vote C*4,4*R+1,2
 vote C*4+2,4*R+1,3
 .else
 ; Preserve the two status palettes in the lower quadrants.
 lda hudPalette+2*C,x
 ora decoded
 .endif
 sta tintGrid+R*4+C,x
 .endrepeat
 .endrepeat
 rts

; Four health/ammo/armor/kill blocks, repeated for both CPU buffers.
hudPalette:
.repeat 2
 .byte $f0,0,$f0,0,$50,0,$50,0
 .res 24,0
 .byte $a0,0,$a0,0,$00,0,$00,0
 .res 24,0
.endrepeat

.segment "SURFACES"
.include "lights.inc"
.include "floors.inc"
.segment "COLORS"
.include "roof.inc"

.segment "CODE"
