; Reflect the joint at the horizon. Test every destination against
; the actual sky, lights and walls before painting on a ceiling.
projectRoof:
 drawLines 1, roofBank, roofVertical, roofAlong, roofAcross, roofReverse

.macro beam C,S,style
.local skip
 ldy #S
 lda (ptr),y
 cmp deckBound
 bcs skip
 tay
 lda roofAddress,y
 adc deckRow
 tax
 lda columns+128*((C) .mod 16)+32*((C)/16),x
 cmp #CEILING
 bne skip
 lda style,y
 sta columns+128*((C) .mod 16)+32*((C)/16),x
skip:
.endmacro

roofAcross:
 .repeat 32,C
 beam C,C,roofBeam
 .endrepeat
 rts

roofReverse:
 .repeat 32,C
 beam 31-C,C,roofBack
 .endrepeat
 rts

roofAlong:
 drawPosts 1, roofRight, roofLeft

roofAddress: .repeat 184,I
 .byte 255-I/8
.endrepeat
.include "roof-tables.inc"
