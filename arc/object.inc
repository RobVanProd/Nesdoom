; Projection and sprite scheduling. The bottom of the screen belongs
; to the launcher. The reticle occupies one slot on a line, the border
; another. Two sentries share the other six, including transparent rows.
.include "actor.inc"

drawSprites:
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
 lda #0
 sta oamPtr
 sta viscount
 lda #actorBytes
 sta oamidx
 ldx pendingOam
 lda #$ff
 cpx #2
 bne @hideB
 .repeat 32,I
 sta $200+actorBytes+I*4
 .endrepeat
 jmp @ready
@hideB:
 .repeat 32,I
 sta $700+actorBytes+I*4
 .endrepeat
@ready:
 sta target
 sta onScreen
 sta onScreen+4
 sta frontDist
 lda #19
 jsr switch8
 ldx #1
@units:
 stx mob
 lda enemyHp,x
 ora enemyFlash,x
 beq @skip
 lda enemyX,x
 sta objectX
 lda enemyY,x
 sta objectY
 jsr heading
 jsr project
@skip:
 ldx mob
 dex
 bpl @units
 jsr direction
 lda arrowAim
 sta absX
 lda objective
 sta cellID
 lda motion
 sta absY
 lda underFire
 sta absY+1
 jsr units
 jsr hands
 jsr cursor
 jsr indicator
 jmp status

; Four quadrants share an acute-angle table.
heading:
 lda objectY
 sec
 sbc py
 sta mdy
 jsr absacc
 sta my
 tay
 lda arctanLo,y
 sta aimPtr
 lda arctanHi,y
 sta aimPtr+1
 lda objectX
 sec
 sbc px
 sta mdx
 jsr absacc
 sta mx
 lsr a
 tay
 lda (aimPtr),y
 bit mdx
 bpl :+
 sta orient
 lda #128
 sec
 sbc orient
: bit mdy
 bpl :+
 eor #255
 clc
 adc #1
: sec
 sbc yaw
 sta bearing
 rts

project:
 lda mx
 cmp my
 bcc :+
 ldy my
 jmp @range
: lda my
 ldy mx
@range:
 sta dist
 tya
 lsr a
 clc
 adc dist
 sta dist
 ldx mob
 sta unitRange,x
 lda bearing
 sta unitBearing,x
 clc
 adc #30
 cmp #61
 bcc :+
 rts
: tay
 lda screenFoot+1,y
 sta unitSX,x
 lda enemyHp,x
 beq @display
 lda dist
 cmp frontDist
 bcs @display
 cmp #36
 bcs :+
 lda #7
 bne @sight
: lda #5
@sight:
 sta aimAssist
 lda bearing
 jsr absacc
 cmp aimAssist
 bcs @display
 lda dist
 sta frontDist
 stx target
@display:
 inc viscount
 lda feetZ
 sec
 sbc #20
 sec
 sbc enemyZ,x
 lsr a
 lsr a
 tay
 lda dist
 cmp #144
 bcc :+
 lda #143
: lsr a
 lsr a
 clc
 adc heightBase,y
 tay
 lda pitch
 asl a
 asl a
 asl a
 clc
 adc #103
 clc
 adc yMove,y
 sta unitSY,x
 rts

units:
 ; Lower OAM indices win sprite-on-sprite collisions. Draw the
 ; selected unit first. With no lock, give priority to the nearer one.
 ldx target
 bpl @ordered
 ldx #1
 lda unitRange
 cmp unitRange+1
 bcs @ordered
 dex
@ordered:
 jsr @one
 lda mob
 eor #1
 tax
@one:
 stx mob
 lda enemyHp,x
 ora enemyFlash,x
 beq @skip
 lda unitBearing,x
 clc
 adc #30
 cmp #61
 bcs @skip
 jmp drawUnit
@skip:
 rts

drawUnit:
 ldy #0
 lda unitRange,x
 cmp #70
 bcs @size
 iny
 cmp #39
 bcs @size
 lda viscount
 cmp #1
 bne @size
 iny
@size:
.ifndef COMPACT
 ; Every unit owns one switchable 1 KiB page of 8x16 pairs.
 ; Slot zero starts at sprite pattern $81, slot one at $c1.
 lda enemyHp,x
 bne @live
 ldy #1
 lda enemyKind,x
 ora #14
 sta actorBank,x
 lda enemyFlash,x
 tay
 lda burstFrame,y
 ora slotStart,x
 sta basetile
 ldy #1
 lda #2
 bne @ink
@live:
 sty txIndex
 lda spriteStart,y
 ora slotStart,x
 sta basetile
 lda enemyFlash,x
 beq @flight
 lda #7
 bne @pose
@flight:
 lda enemyWind,x
 beq @patrol
 tay
 lda chargeFrame,y
 bne @pose
@patrol:
 lda timeLo
 lsr a
 lsr a
 eor enemyFace,x
 and #3
@pose:
 ldy room
 ora bayFleet,y
 ldy enemyKind,x
 ora chassisOffset,y
 sta actorBank,x
 ldy txIndex
.else
 lda enemyHp,x
 bne @live
 ldy #1
 lda #177
 sta basetile
 lda #2
 bne @ink
@live:
 lda spriteStart,y
 ldx mob
 sta basetile
 lda enemyKind,x
 beq :+
 lda basetile
 clc
 adc #52
 sta basetile
:
.endif
 lda enemyFlash,x
 beq @danger
 lda #1
 bne @ink
@danger:
 lda enemyWind,x
 beq @type
 lda timeLo
 and #2
 beq @type
 lda #2
 bne @ink
@type:
 lda enemyKind,x
 clc
 adc #2
@ink:
 sta unitInk
 lda spriteWidth,y
 sta mwidth
 lda unitSX,x
 sec
 sbc halfWidth,y
 bcc @limit
 cmp #8
 bcs :+
@limit:
 lda #8
: cmp farEdge,y
 bcc :+
 lda farEdge,y
: sta startX
 lda unitSY,x
 sec
 sbc halfHeight,y
 bcc @top
 cmp #31
 bcs :+
@top:
 lda #31
: cmp lowEdge,y
 bcc :+
 lda lowEdge,y
: sta unitY
 txa
 asl a
 asl a
 tay
 txa
 sta onScreen,y
 lda enemyZ,x
 clc
 adc #32
 sta onScreen+1,y
 lda unitSX,x
 sta onScreen+2,y
 lda unitY
 sta onScreen+3,y

 ; The base tile is odd. Step by two for the PPU's 8x16 pairs.
 ; Pack coordinates by row and column so every piece needs four
 ; stores, with no pointer increment or loop branch between them.
 ldx oamidx
 lda mwidth
 cmp #6
 beq @large
 cmp #3
 beq @medium
 lda pendingOam
 cmp #2
 bne :+
 jmp smallA
: jmp smallB
@medium:
 lda pendingOam
 cmp #2
 bne :+
 jmp mediumA
: jmp mediumB
@large:
 lda pendingOam
 cmp #2
 bne :+
 jmp largeA
: jmp largeB

.macro spriteGrid dst, w, h
 .local count
 count=w*h
 lda unitInk
 .repeat count,I
 sta dst+4*I+2,x
 .endrepeat
 clc
 lda basetile
 .repeat count,I
 .if I
 adc #2
 .endif
 sta dst+4*I+1,x
 .endrepeat
 ; Top, bottom and right edges are clamped before this expansion.
 lda unitY
 .repeat h,R
 .if R
 adc #16
 .endif
 .repeat w,C
 sta dst+4*(R*w+C),x
 .endrepeat
 .endrepeat
 lda startX
 .repeat w,C
 .if C
 adc #8
 .endif
 .repeat h,R
 sta dst+4*(R*w+C)+3,x
 .endrepeat
 .endrepeat
 txa
 adc #4*count
 sta oamidx
 rts
.endmacro

smallA: spriteGrid $200,2,1
smallB: spriteGrid $700,2,1
mediumA: spriteGrid $200,3,2
mediumB: spriteGrid $700,3,2
.ifdef COMPACT
largeA: spriteGrid $200,6,3
largeB: spriteGrid $700,6,3
.else
largeA: spriteGrid $200,6,4
largeB: spriteGrid $700,6,4
.endif


.ifdef COMPACT
spriteStart: .byte 73,77,89
spriteWidth: .byte 2,3,6
halfWidth: .byte 8,12,24
halfHeight: .byte 8,16,24
farEdge: .byte 232,224,200
lowEdge: .byte 139,123,107
.else
slotStart: .byte $81,$c1
spriteStart: .byte 0,4,16
halfHeight: .byte 8,16,32
.ifdef INSTRUMENTS
lowEdge: .byte 126,110,78
.else
lowEdge: .byte 139,123,91
.endif
burstFrame: .byte 48,48,36,24,12,0
chargeFrame: .byte 0,6,6,6,6,6,5,5,5,5,5,5,4,4,4,4,4
bayFleet: .byte 0,16,32,16,32,16,32,32,16,32,16,16,32
chassisOffset: .byte 0,8
spriteWidth: .byte 2,3,6
halfWidth: .byte 8,12,24
farEdge: .byte 232,224,200
.endif

; A two-icon compass points to a live guard, then to a breaker, then
; to the openable east gate. The prompt changes to B within use range.
direction:
 lda unitCount
 beq @relay
 ldx #0
 lda enemyHp
 bne :+
 inx
: lda unitBearing,x
 sta arrowAim
 lda #55
 sta objective
 lda #2
 sta pingIcon
 lda underFire
 beq @done
 lda #59
 sta objective
@done:
 rts
@relay:
 lda #0
 sta pingIcon
 lda activeRelay
 bne @gate
 lda #49
 sta objective
 lda power
 sta objectX
 lda powerDir
 bne :+
 lda lowY
 jmp @test
: lda highY
 jmp @test
@gate:
 lda #51
 sta objective
 lda length
 sta objectX
 lda #48
@test:
 sta objectY
 jsr heading
 lda bearing
 sta arrowAim
 lda activeRelay
 bne @exit
 lda nextWave
 bne @done
 lda ramp
 beq :+
 lda feetZ
 cmp #44
 bne @done
: lda mx
 cmp #16
 bcs @done
 lda my
 cmp #16
 bcs @done
 bcc @b
@exit:
 lda mx
 cmp #25
 bcs @done
 lda my
 cmp #12
 bcs @done
@b:
 lda #61
 sta objective
 rts

 ; The launcher is fixed on screen and excluded from scroll correction.
 ; Remember its last pose separately in each CPU-side DMA page. Never
 ; write the page awaiting DMA. The pause map invalidates its page.
hands:
 lda stride
 lsr a
 and #15
 tax
 lda cool
 cmp #3
 txa
 bcc :+
 ora #16
: ora #128
 ldy pendingOam
 cmp gunPose,y
 bne :+
 rts
: sta gunPose,y
 lda bobStep,x
 clc
 adc #108
 sta weaponX
 ; A negative X bob sets carry. Keep the launcher above scanline
 ; 192 (or 208 with the single-row panel) even at the lowest point.
.ifdef INSTRUMENTS
 ; Leave no gap between the grip and the bezel. Keep the lateral sway.
 lda #143
.else
 txa
 and #3
 clc
 adc #156
.endif
 sta weaponY
 cpy #2
 bne :+
 jmp handsA
: jmp handsB

.macro launcher page
 .local base, normal, lower
 base=page+56
 lda weaponY
 clc
 .repeat 3,R
 .if R
 adc #16
 .endif
 .repeat 5,C
 sta base+4*(R*5+C)
 .endrepeat
 .endrepeat
 lda weaponX
 .repeat 5,C
 .if C
 adc #8
 .endif
 .repeat 3,R
 sta base+4*(R*5+C)+3
 .endrepeat
 .endrepeat
 lda cool
 cmp #3
 bcc normal
 lda #2
 .repeat 5,C
 sta base+4*C+2
 .endrepeat
 .repeat 5,C
 lda #35+C*2
 sta base+4*C+1
 .endrepeat
 jmp lower
normal:
 lda #1
 .repeat 5,C
 sta base+4*C+2
 .endrepeat
 .repeat 5,C
 lda #5+C*2
 sta base+4*C+1
 .endrepeat
.ifdef LIGHTING
 lda #3
 sta base+10
.endif
lower:
 lda #1
 .repeat 10,I
 .if I<>2
 sta base+22+4*I
 .endif
 .endrepeat
 lda #3
 sta base+30
.ifdef LIGHTING
 sta base+50
 lda #2
 sta base+46
 sta base+54
.endif
 .repeat 10,I
 lda #15+2*I
 sta base+21+4*I
 .endrepeat
 rts
.endmacro
handsA: launcher $200
handsB: launcher $700


cursor:
 ldy #116
 lda pitch
 asl a
 asl a
 asl a
 clc
 adc #96
 sta (oamPtr),y
 iny
 ldx #1
 lda hitflash
 bne @hit
 lda target
 cmp #255
 bne @on
 lda #45
 bne @point
@hit:
 ldx #2
 bne @hot
@on:
 ldx #0
@hot:
 lda #47
@point:
 sta (oamPtr),y
 iny
 txa
 sta (oamPtr),y
 iny
 lda #125
 sta (oamPtr),y
 rts

indicator:
 ldy #120
 lda #11
 sta (oamPtr),y
 iny
 lda objective
 sta (oamPtr),y
 iny
 lda pingIcon
 sta (oamPtr),y
 iny
 lda #118
 sta (oamPtr),y
 iny
 lda #11
 sta (oamPtr),y
 iny
 ldx pingIcon
 lda arrowAim
 jsr absacc
 cmp #10
 bcs @side
 lda #53
 bne @arrow
@side:
 lda arrowAim
 bpl :+
 txa
 ora #64
 tax
: lda #57
@arrow:
 sta (oamPtr),y
 iny
 txa
 sta (oamPtr),y
 iny
 lda #129
 sta (oamPtr),y
 rts

.macro number pos,i
 ldx pos
 lda digitA,x
 sta queuedDigits+i
 lda digitB,x
 sta queuedDigits+i+1
.endmacro
status:
 number hp,0
 number ammo,2
 number room,4
 number frags,6
 rts
