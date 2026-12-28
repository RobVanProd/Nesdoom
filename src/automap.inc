; The map has its own tile image. Upload it through the same two halves,
; so no mid-screen switches, extra video memory or visible writes are needed.
.ifdef SECTORS
drawMap:
 ldx #31
@next:
 lda screenLo,x
 ora paintOffset
 sta columnPtr
 lda screenHi,x
 sta columnPtr+1
 ldy #0
 lda #0
 sta (columnPtr),y
 iny
 .repeat 22,R
 lda mapScreen+32*R,x
 sta (columnPtr),y
 iny
 .endrepeat
 lda #0
 sta (columnPtr),y
 iny
 sta (columnPtr),y
 dex
 bmi :+
 jmp @next
: ldx paintOffset
 lda #0
 .repeat 28,I
 sta tintGrid+I,x
 sta tintGrid+I+32,x
 .endrepeat
 rts
.else
drawMap:
 ldx #31
: .repeat 22,R
 lda mapScreen+32*R,x
 sta viewh+32*R,x
 .endrepeat
 dex
 bmi :+
 jmp :-
: ldx #7
 lda #0
: sta colors,x
 sta upperColors,x
 sta lowerColors,x
 dex
 bpl :-
 rts
.endif

; Keep the timing sprite in place. Slot 7 remains hidden so
; the first view after Start will restore the gun and reticle template.
mapSprites:
.ifdef SECTORS
 lda #255
 sta oam+4
 sta oam+8
.endif
 ; This path is so short the previous hit can still be set on PAL.
 ; Wait for pre-render to clear it before looking for the next hit.
.ifndef SECTORS
: bit $2002
 bvs :-
.endif
 lda #$ff
 ldx #28
: sta oam,x
 inx
 inx
 inx
 inx
 bne :-
 lda yaw
 clc
 adc #16
 lsr a
 lsr a
 lsr a
 lsr a
 lsr a
 tax
 lda arrows,x
 sta oam+33
 lda flip,x
 sta oam+34
 ldx px
 lda mapX,x
 sec
 sbc #4
 sta oam+35
 ldx py
 lda mapY,x
 sec
 sbc #9
 sta oam+32
 ; Exit cross, then the closed door bars.
 lda a:mapX+EXITX
 sec
 sbc #4
 sta oam+39
 lda a:mapY+EXITY
 sec
 sbc #7
 sta oam+36
 lda #HIT
 sta oam+37
 lda #1
 sta oam+38
 ldx #0
 ldy #40
@door:
 lda bits,x
 and doors
 bne @next
 lda doorY,x
 sec
 sbc #9
 sta oam,y
 lda #DOOR_ICON
 sta oam+1,y
 lda #3
 sta oam+2,y
 lda doorX,x
 sec
 sbc #4
 sta oam+3,y
@next:
 iny
 iny
 iny
 iny
 inx
 cpx #DOOR_COUNT
 bne @door
 rts

arrows: .byte ARROW,ARROW_DIAG,ARROW_UP,ARROW_DIAG,ARROW,ARROW_DIAG,ARROW_UP,ARROW_DIAG
flip:   .byte $03,$83,$83,$c3,$43,$43,$03,$03
