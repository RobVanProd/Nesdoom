; All sprites use 8x16 mode. OAM entry zero lives on the lower HUD rule.
; It has exactly one opaque pixel, behind the background at (80,221).
; Keep scanline 222 free of sprites. The hit delays PPUMASK until the
; evaluation window, with secondary OAM still pointing to row zero. This
; prevents OAM corruption on re-enable, even with variable polling phase.
hideSprites:
 lda #$ff
 .repeat 64,I
 sta oam+4*I
 .endrepeat
 ldx #sizeofStatic-1
: lda staticOam,x
 sta oam,x
 dex
 bpl :-
.ifdef SECTORS
 .repeat 11,I
 lda #GUTTER
 sta oam+4*(25+I)+1
 lda #2
 sta oam+4*(25+I)+2
 lda #248
 sta oam+4*(25+I)+3
 .endrepeat
.endif
 rts

.ifdef SECTORS
; The PPU clips the left eight pixels. Eleven 8x16 sprites clip the
; right eight to keep the other nametable out of the picture. They
; stop above the HUD. The bottom gun row has two transparent cells
; that can be omitted where it meets the portrait.
trim:
 lda #255
 sta oam+72
 sta oam+88
 .repeat 11,I
 lda #15+16*I
 sta oam+4*(25+I)
 .endrepeat
 rts
.endif

; All fixed slots come from one template. Change only the gun tiles and
; flash positions on firing. A sector page also reserves the right
; gutter ahead of all world sprites in OAM priority order.
staticOam:
 .byte 205,MARKER,$20,80
 .repeat 6,I
 .byte 189+16*(I/3),PORTRAIT+I*2,0,116+8*(I .mod 3)
 .endrepeat
 .byte 99,SIGHT,3,124
 .repeat 15,I
 .if .defined(SECTORS) .and (I >= 10)
 ; The bottom row is the firing hand, which uses the portrait palette.
 .byte 175,PISTOL+I*2,0,108+8*(I .mod 5)
 .else
 .byte 143+16*(I/5),PISTOL+I*2,2,108+8*(I .mod 5)
 .endif
 .endrepeat
 .byte 255,FLASH,3,120,255,FLASH+2,3,128
sizeofStatic=*-staticOam
.ifdef SECTORS
worldOam=sizeofStatic+11*4
.assert worldOam=actorBytes, error, "world OAM base"
.else
worldOam=sizeofStatic
.endif

sprites:
 lda #$ff
 .repeat 18,I
 sta oam+worldOam+I*4
 .endrepeat
 lda #worldOam
 sta oamidx
 lda #$ff
 sta target
 sta nearest
 lda #0
 sta viscount
 jsr expression
 lda mode
 cmp #1
 beq :+
 lda #$ff
 .repeat 18,I
 sta oam+28+I*4
 .endrepeat
 rts
: ; Restore the gun only on the page-flip refresh, never midway
 ; through a still-visible game-over picture.
 lda oam+28
 cmp #$ff
 bne :+
 ; Resume from the map or a restart. The gun code below regenerates
 ; tile numbers and X. Only Y and the map's six attributes need repair.
 lda #99
 sta oam+28
 lda #2
 .repeat 6,I
 sta oam+34+4*I
 .endrepeat
 .repeat 3,R
 lda #143+16*R
 .repeat 5,I
 sta oam+32+20*R+4*I
 .endrepeat
 .endrepeat
:
.ifdef SECTORS
 jsr sectorActors
.else
 lda attackclk
 beq :+
 dec attackclk
: lda px
 asl a
 asl a
 sta phaseU
 lda vx8
 lsr a
 ora phaseU
 sta phaseU
 lda py
 asl a
 asl a
 sta phaseV
 lda vy8
 lsr a
 ora phaseV
 sta phaseV
 ldx #0
mobloop:
 stx mob
 lda alive,x
 bne :+
 jmp mobnext
: sec
 lda enX,x
 sbc px
 jsr absacc
 cmp #9
 bcc :+
 jmp mobnext
: sec
 lda enY,x
 sbc py
 jsr absacc
 cmp #9
 bcc :+
 jmp mobnext
: lda enQX,x
 sec
 sbc phaseU
 sta sxsign
 jsr absacc
 cmp #32
 bcc :+
 jmp mobnext
: sta mdx
 lda enQY,x
 sec
 sbc phaseV
 sta sysign
 jsr absacc
 cmp #32
 bcc :+
 jmp mobnext
: sta mdy
 cmp mdx
 bcs :+
 lda mdx
: sta dist
 lda mdy
 lsr a
 lsr a
 lsr a
 clc
 adc #>polar
 sta htptr+1
 lda mdy
 and #7
 asl a
 asl a
 asl a
 asl a
 asl a
 ora mdx
 tay
 lda (htptr),y
 ldx sxsign
 bpl :+
 eor #$ff
 clc
 adc #129
: ldx sysign
 bpl :+
 eor #$ff
 clc
 adc #1
: sec
 sbc yaw
 sta bearing
 jsr absacc
 cmp #24
 bcc :+
 jmp mobnext
: lda bearing
 clc
 adc #23
 tax
 lda projX,x
 sta screenx
 lsr a
 lsr a
 lsr a
 tax
 lda zbuf,x
 clc
 adc #2
 cmp dist
 bcs :+
 jmp mobnext
: lda viscount
 cmp #2
 bcc :+
 jmp mobnext
: lda bearing
 jsr absacc
 cmp #4
 bcs :+
 lda dist
 cmp nearest
 bcs :+
 sta nearest
 lda mob
 sta target
: lda dist
 cmp #18
 bcs @draw
 lda attackclk
 bne @draw
 lda #3
 sta fxRequest
 lda #45
 sta attackclk
 lda hp
 sec
 sbc #4
 bcs :+
 lda #0
: sta hp
 bne @draw
 lda #6
 sta fxRequest
 lda #3
 sta mode
@draw:
 ldx mob
 lda enType,x
 tax
 lda #1
 sta mflags
 ; One 4-wide and one 3-wide actor leave the reticle its eighth slot.
 lda dist
 cmp #16
 bcs @medium
 lda viscount
 bne @medium
 lda #4
 sta mwidth
 lda #3
 sta mheight
 lda #87
 sta my
 lda bigMob,x
 jmp @place
@medium:
 cmp #25
 bcs @small
 lda #3
 sta mwidth
 lda #2
 sta mheight
 lda #93
 sta my
 lda medMob,x
 jmp @place
@small:
 lda #2
 sta mwidth
 lda #1
 sta mheight
 lda #98
 sta my
 lda #SMALL
@place:
 sta basetile
 inc viscount
 lda mwidth
 asl a
 asl a
 sta temps
 lda screenx
 sec
 sbc temps
 sta mx
 jsr meta
mobnext:
 ldx mob
 inx
 cpx #ENCOUNT
 beq @gun
 jmp mobloop
@gun:
.endif
 ldx #SIGHT
 lda hitflash
 beq :+
 dec hitflash
 ldx #HIT
: stx oam+29
 ; Horizontal sway follows walking. No motion on a stationary camera.
 ldx #108
 lda fx
 cmp lastFX
 bne @motion
 lda fy
 cmp lastFY
 beq @position
@motion:
 lda fx
 sta lastFX
 lda fy
 sta lastFY
 inc bob
 lda bob
 and #15
 tax
 lda sway,x
 tax
@position:
 txa
 clc
 .repeat 5,I
 sta oam+35+4*I
 sta oam+55+4*I
 sta oam+75+4*I
 adc #8
 .endrepeat
 lda cool
 cmp #9
 bcc @idle
 .ifdef SECTORS
 ldx #143
 .else
 ldx #135
 .endif
 lda #RECOIL
 bne @show
@idle:
 ldx #$ff
 lda #PISTOL
@show:
 stx oam+92
 stx oam+96
 clc
 .repeat 15,I
 sta oam+33+I*4
 adc #2
 .endrepeat
 rts

sway: .byte 108,109,110,111,111,111,110,109,108,107,106,105,105,105,106,107

.ifdef SECTORS
; Both DMA pages are persistent. Paint the current expression on
; the one we just acquired, even when the injury is several views old.
expression:
 lda hp
 cmp lastHP
 sta lastHP
 bcs @age
 lda #10
 sta hurt
 bne portrait
@age:
 lda hp
 beq portrait
 lda hurt
 beq portrait
 dec hurt
portrait:
 lda hurt
 beq @normal
 ldx #5
 ldy #20
: lda hurtTiles,x
 sta oam+5,y
 tya
 sec
 sbc #4
 tay
 dex
 bpl :-
 rts
@normal:
 .repeat 6,I
 lda #PORTRAIT+I*2
 sta oam+5+I*4
 .endrepeat
 rts

.else
expression:
 lda hp
 cmp lastHP
 sta lastHP
 bcs @age
 lda #10
 sta hurt
 ldx #5
 ldy #20
: lda hurtTiles,x
 sta oam+5,y
 tya
 sec
 sbc #4
 tay
 dex
 bpl :-
 rts
@age:
 lda hp
 beq @done
 lda hurt
 beq @done
 dec hurt
 bne @done
 .repeat 6,I
 lda #PORTRAIT+I*2
 sta oam+5+I*4
 .endrepeat
@done:
 rts

.endif

; Consecutive pairs of CHR tiles form a rectangular 8x16 metasprite.
meta:
 ldx oamidx
@row:
 ldy #0
 lda mx
 sta temps
@cell:
 lda my
 sta oam,x
 lda basetile
 sta oam+1,x
 inc basetile
 inc basetile
 lda mflags
 sta oam+2,x
 lda temps
 sta oam+3,x
 clc
 adc #8
 sta temps
 inx
 inx
 inx
 inx
 iny
 cpy mwidth
 bne @cell
 lda my
 clc
 adc #16
 sta my
 dec mheight
 bne @row
 stx oamidx
 rts

statusLeft:
 ldy #0
 ldx ammo
 jsr statusNumber
 ldx hp
 jmp statusNumber
statusRight:
 ldy #4
 ldx frags
 jsr statusNumber
 ldx #0
.ifdef SECTORS
 lda useLine
 beq @icon
 ldx #4
 cmp #5
 bne @icon
 ldx #8
.else
 lda hitwall+16
 cmp #$c0
 bcc @exit
 lda zbuf+16
 cmp #11
 bcs @exit
 ldx #4
 bne @icon
@exit:
 lda px
 sec
 sbc #EXITX
 jsr absacc
 cmp #3
 bcs @icon
 lda py
 sec
 sbc #EXITY
 jsr absacc
 cmp #3
 bcs @icon
 ldx #8
.endif
@icon:
 lda icons,x
 sta digits+6
 lda icons+1,x
 sta digits+7
 lda icons+2,x
 sta digits+14
 lda icons+3,x
 sta digits+15
 rts
statusNumber:
 lda tens,x
 sta digits,y
 clc
 adc #1
 sta digits+8,y
 iny
 lda ones,x
 sta digits,y
 clc
 adc #1
 sta digits+8,y
 iny
 rts

.ifndef SECTORS
; Only the current half is changed before its corresponding transfer.
message:
 lda mode
 cmp #2
 bcs :+
 rts
: ldx half
@next:
 lda #0
 sta viewh+8*32,x
 sta viewh+10*32,x
 sta viewh+12*32,x
 lda restartText,x
 sta viewh+11*32,x
 lda mode
 cmp #2
 beq :+
 lda deadText,x
 jmp @put
: lda winText,x
@put:
 sta viewh+9*32,x
 inx
 cpx endCol
 bne @next
 rts
.endif
