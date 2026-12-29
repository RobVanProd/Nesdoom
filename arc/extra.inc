; The upper 128 patterns on the HUD CHR page contain the field guide.
; This pass writes the same 32 x 25 buffer and shares the normal IRQ path.
dashboardView:
 lda #3
 sta proof
 ldx paintOffset
 jsr eraseHalf
 txa
 ora #32
 tax
 jsr eraseHalf
 lda #13
 sta proof
 jsr report
 lda #12
 sta proof
 ldx paintOffset
 ldy #0
: lda reportAttr,y
 sta tintGrid,x
 lda reportAttr+32,y
 sta tintGrid+32,x
 inx
 iny
 cpy #28
 bne :-
 lda #9
 sta proof
: lda queued
 bne :-
 lda #10
 sta proof
 lda visibleOam
 eor #5
 sta pendingOam
 sta oamPtr+1
 tax
 lda #0
 sta gunPose,x
 sta oamPtr
 lda #$ff
 sta onScreen
 sta onScreen+4
 ldy #56
: sta (oamPtr),y
 iny
 iny
 iny
 iny
 bne :-
 lda #actorBytes
 sta oamidx
 rts
eraseHalf:
 lda #0
 .repeat 16,C
 .repeat 25,R
 sta columns+128*C+R,x
 .endrepeat
 .endrepeat
 rts

; The text page is independent of the 3-D view. Fixed heading lines
; are zero-padded, so spaces can use the blank tile.
.macro printAt column,row,text
 ldx #column
 ldy #row
 lda #<text
 sta mapPtr
 lda #>text
 sta mapPtr+1
 jsr line
.endmacro
put:
 pha
 lda screenLo,x
 ora paintOffset
 sta outPtr
 lda screenHi,x
 sta outPtr+1
 pla
 sta (outPtr),y
 rts
line:
 sty saveRow
 ldy #0
: lda (mapPtr),y
 cmp #255
 beq @done
 sty temp2
 ldy saveRow
 jsr put
 ldy temp2
 inx
 iny
 bne :-
@done:
 rts

.ifdef INSTRUMENTS
legendRow=20
.else
legendRow=21
.endif
report:
 lda mode
 cmp #2
 bne :+
 printAt 6,1,won
 jmp @network
: cmp #3
 bne :+
 printAt 6,1,down
 jmp @network
: printAt 4,1,relayNet
@network:
 ldx #2
 ldy #2
: lda #168
 jsr put
 inx
 cpx #30
 bcc :-
 lda #1
 sta mob
@node:
 ldy mob
 ldx nodeColumn-1,y
 lda nodeRow-1,y
 tay
 lda mob
 cmp room
 bne :+
 dex
 lda #166
 jsr put
 inx
: lda mob
 cmp #10
 bcs :+
 lda #154
 bne :++
: lda #155
: jsr put
 inx
 lda mob
 cmp #10
 bcc :+
 sbc #10
: clc
 adc #154
 jsr put
 ldx mob
 lda switchMask,x
 beq :+
 lda #170
 bne :++
: lda #176
: ldx mob
 pha
 lda nodeColumn-1,x
 clc
 adc #2
 tax
 pla
 jsr put
 inc mob
 lda mob
 cmp #BAYS+1
 bcc @node
 jsr diagram
 printAt 18,10,stats
 lda unitCount
 clc
 adc #154
 ldy #10
 ldx #27
 jsr put
 printAt 18,12,heightTxt
 lda feetZ
 sec
 sbc #32
 cmp #10
 bcc :+
 sbc #10
 pha
 ldx #26
 ldy #12
 lda #155
 jsr put
 pla
: clc
 adc #154
 ldx #27
 ldy #12
 jsr put
 lda activeRelay
 beq :+
 printAt 18,14,doorTxt
 jmp @legend
: lda ramp
 cmp #3
 bcc :+
 printAt 18,14,ride
 jmp @legend
: printAt 18,14,relayTxt
@legend:
 printAt 18,16,you
 printAt 18,18,contact
 lda mode
 cmp #2
 bne :+
 printAt 4,legendRow,restored
 printAt 6,legendRow+2,replay
 rts
: cmp #3
 bne :+
 printAt 4,legendRow,dodging
 printAt 5,legendRow+2,retry
 rts
: printAt 3,legendRow,tutorial
.ifdef LIGHTING
 lda lightSetting
 bne :+
 printAt 6,5,lampOne
 jmp @volume
: cmp #2
 bne :+
 printAt 6,5,lampOff
 jmp @volume
: printAt 6,5,lampTwo
@volume:
.endif
 lda muted
 beq :+
 printAt 4,legendRow+2,soundOff
 rts
: printAt 4,legendRow+2,soundOn
 rts

; A top-down locator diagram. North is up, east is the exit.
diagram:
 ldy #10
@row:
 ldx #2
: lda #169
 cpy #10
 beq @edge
 cpy #18
 beq @edge
 cpx #2
 beq @edge
 cpx #15
 bne @tile
@edge:
 lda #177
@tile:
 jsr put
 inx
 cpx #16
 bcc :-
 iny
 cpy #19
 bcc @row
 ldy #14
 ldx #2
 lda #173
 jsr put
 ldx #15
 jsr put
 lda power
 jsr locateX
 ldy #10
 lda powerDir
 beq :+
 ldy #18
: lda #174
 jsr put
 ldx #1
@unit:
 stx mob
 lda enemyHp,x
 beq :+
 lda enemyY,x
 pha
 lda enemyX,x
 jsr locateX
 pla
 jsr locateY
 lda #172
 jsr put
: ldx mob
 dex
 bpl @unit
 lda px
 jsr locateX
 lda py
 jsr locateY
 lda #171
 jmp put

locateX:
 sta temp
 lda length
 cmp #96
 bcc @short
 bne @long
 lda temp
 lsr a
 lsr a
 lsr a
 jmp @add
@short:
 ldy #6
 bne @scale
@long:
 ldy #10
@scale:
 sty temp2
 ldx #0
 lda temp
: sec
 sbc temp2
 bcc :+
 inx
 bne :-
: txa
@add:
 clc
 adc #3
 tax
 rts
locateY:
 sec
 sbc lowY
 sta temp
 lda highY
 sec
 sbc lowY
 lsr a
 lsr a
 lsr a
 clc
 adc #1
 sta temp2
 ldy #11
 lda temp
: sec
 sbc temp2
 bcc :+
 iny
 cpy #17
 bcc :-
: rts
nodeColumn:.byte 3,8,13,18,23,28,3,8,13,18,23,28
nodeRow:.byte 4,4,4,4,4,4,7,7,7,7,7,7
reportAttr:
.repeat 2,H
 .byte $55,$55,$55,$55
 .byte $aa,$aa,$aa,$aa
 .byte $ff,$ff,$ff,$ff
 .if H
 .byte 0,0,0,0, 0,0,0,0
 .byte $aa,$aa,$aa,$aa
 .ifdef INSTRUMENTS
 .byte $ff,0,$00,$55
 .else
 .byte $a0,$a0,$f0,$f0
 .endif
 .else
 .byte $aa,$aa,$aa,$aa, $aa,$aa,$aa,$aa
 .byte $aa,$aa,$aa,$aa
 .ifdef INSTRUMENTS
 .byte $aa,0,$55,0
 .else
 .byte $00,$00,$50,$50
 .endif
 .endif
 .res 4,0
.endrepeat
.pushcharmap
.include "status.inc"
relayNet:.byte "ARC FAULT  /  POWER GRID",255
won:.byte "ARC FAULT  /  ONLINE",255
down:.byte "ARC FAULT  /  SIGNAL LOST",255
stats:.byte "GUARDS",255
heightTxt:.byte "FLOOR",255
doorTxt:.byte "B AT EXIT",255
relayTxt:.byte "B AT RELAY",255
ride:.byte "TAKE LIFT",255
you:.byte 171," YOU  ",172," BOT",255
contact:.byte 174," RELAY",255
restored:.byte "ALL 12 RELAYS ACTIVATED",255
replay:.byte "START TO PLAY AGAIN",255
retry:.byte "START TO RETRY THIS BAY",255
dodging:.byte "MOVE AT THE WARNING TONE",255
tutorial:.byte "CLEAR BOTS THEN B AT RELAY",255
.ifdef LIGHTING
lampOne:.byte "B LAMP 1    SELECT+B",255
lampTwo:.byte "B LAMP 2    SELECT+B",255
lampOff:.byte "B LAMP OFF  SELECT+B",255
.endif
soundOff:.byte "A SOUND OFF   START PLAY",255
soundOn:.byte "A SOUND ON    START PLAY",255
.popcharmap
