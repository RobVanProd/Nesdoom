testFail:
 ldx #28
 lda #$16                  ; red
testResult:
 ; Leave the gameplay loop and draw a static PASS or FAIL at TV scale.
 sta testColor
 ldy #0
 sty $2000
 sty $2001
 sty $4015
 bit $2002
 lda #$3f
 sta $2006
 sty $2006
 lda #$0f
 sta $2007
 lda testColor
 sta $2007
 sta $2007
 sta $2007
 jsr leavePalette
 lda #$20
 sta $2006
 sty $2006
 lda #4
 sta testTime
 lda #0
: sta $2007
 iny
 bne :-
 dec testTime
 bne :-
 lda #$21
 sta $2006
 lda #$60
 sta $2006
 lda #28
 sta testTime
@byte:
 lda testText,x
 sta testRow
 inx
 ldy #8
@bit:
 lda #0
 asl testRow
 bcc :+
 lda #TEST_INK
: sta $2007
 dey
 bne @bit
 dec testTime
 bne @byte
 bit $2002
: bit $2002
 bpl :-
 sty $2005
 sty $2005
 lda #$0a
 sta $2001
@hold:
 jmp @hold
