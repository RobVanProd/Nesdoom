; Only draw full sky tiles that are exposed above a wall. Half tiles at a
; boundary share the same packed upper/lower codes as the other surfaces.
skyStrip:
 lda #6
 sta bankSelect
 sta $8000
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
 ora #6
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
 ora #$60
 sta (columnPtr),y
: lda #2
 sta $8001
 rts

; Floor casting. Bank 31 is now mapped at $A000. Each table has
; 128 origins and 128 slopes. Use a quarter turn for the second axis.
; The camera holds eight times the map coordinate. Its low ten bits
; divided by four are the texture phase over a 128-unit repeat.
.macro cameraPhase whole,frac,output
 lda whole
 sta output
 lda frac
 lsr output
 ror a
 lsr output
 ror a
 sta output
.endmacro

ground:
 lda #31
 jsr switchA
 cameraPhase px,fx,camU
 cameraPhase py,fy,camV
 lda yaw
 lsr a
 sta phaseU
 sec
 sbc #32
 and #127
 sta phaseV
 lda #19
 sta textureRowIndex
 lda #0
 sta strptr
 lda zone
 and #32
 beq groundRow
 ldx #7
 lda #$ff
: sta lowerColors,x
 dex
 bpl :-
groundRow:
 lda textureRowIndex
 sec
 sbc pitch
 cmp #13
 bcs :+
 jmp groundNext
:
 clc
 adc #$a0-6
 sta strptr+1
 ldy phaseU
 lda (strptr),y
 clc
 adc camU
 sta floU
 tya
 ora #128
 tay
 lda (strptr),y
 sta floD
 ldy phaseV
 lda (strptr),y
 clc
 adc camV
 sta floV
 tya
 ora #128
 tay
 lda (strptr),y
 sta floE
 lda textureRowIndex
 ora paintOffset
 tax
groundHalf:
 ; X addresses the same row of each column. Repeat the straight-line
 ; loop once with the second half's 32-byte offset.
 .repeat 16,I
 lda columns+128*I,x
 cmp #$22
 beq :+
 cmp #$33
 bne :++++
: sta floorInk
 lda floV
 and #$f0
 sta decoded
 lda floU
 lsr a
 lsr a
 lsr a
 lsr a
 ora decoded
 tay
 lda floorInk
 cmp #$33
 beq :+
 lda $ba00,y
 jmp :++
: lda $bb00,y
: sta columns+128*I,x
: lda floU
 clc
 adc floD
 sta floU
 lda floV
 clc
 adc floE
 sta floV
 .endrepeat
 txa
 and #32
 bne groundNext
 txa
 ora #32
 tax
 jmp groundHalf
groundNext:
 inc textureRowIndex
 lda textureRowIndex
 cmp #22
 bcs :+
 jmp groundRow
: rts
