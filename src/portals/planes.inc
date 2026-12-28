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
; attribute row also covers the unused 16-pixel upper border.
.macro vote first, row, quadrant
 ldy columns+128*(first)+row,x
 lda tileVote,y
 ldy columns+128*(first+1)+row,x
 ora tileVote,y
 ldy columns+128*(first)+row+1,x
 ora tileVote,y
 ldy columns+128*(first+1)+row+1,x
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
 .if row > 0
 ora decoded
 .endif
 sta decoded
 .else
 lda color3,y
 ora decoded
 .endif
.endmacro

.segment "COLORS"
chooseColors:
 .repeat 6,R
 .repeat 4,C
 .if R > 0
 vote C*4,4*R-2,0
 vote C*4+2,4*R-2,1
 .endif
 vote C*4,4*R,2
 vote C*4+2,4*R,3
 sta tintGrid+R*4+C,x
 .endrepeat
 .endrepeat
 rts

.segment "SURFACES"
.include "lights.inc"
.include "floors.inc"
.segment "COLORS"
.include "roof.inc"

.segment "CODE"
