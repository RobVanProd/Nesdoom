; Reflect the joint at the horizon. Test every destination against
; the actual sky, lights and walls before painting on a ceiling.
projectRoof:
 drawLines 1, roofBank, roofPages, roofVertical, roofAlong, roofAcross, roofReverse

acrossLine roofAcross,0,1,roofStep,0,roofBeam
acrossLine roofReverse,1,1,roofStep,0,roofBack

; At a cardinal bearing the crosswise beam has one address
; and one tile pattern across the whole width.
roofLevel:
 ldy deckEntry
 lda (ptr),y
 cmp #255
 bcc :+
 rts
: eor #255
 adc deckOrigin
 tax
 ldy #0
 lda (ptr),y
 tay
 lda roofBeam,y
 tay
 .repeat 32,C
 lda columns+128*(C .mod 16)+32*(C/16),x
 cmp #CEILING
 bne :+
 tya
 sta columns+128*(C .mod 16)+32*(C/16),x
:
 .endrepeat
 rts

roofAlong:
 drawPosts 1, roofRight, roofLeft

; Both switched code banks begin at $8000. Keep the three
; signed bearing tables page-aligned for indexed reads.
.res (-( * - chooseColors)) & $ff, $ff
.include "roof-tables.inc"
