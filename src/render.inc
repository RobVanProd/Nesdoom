; World address = world + 64*x + y. The low two X bits and the
; entire Y coordinate live in Y. No page operation for a Y crossing.
setupCamera:
 ldx px
 lda colh,x
 sta startPage
 lda coll,x
 ora py
 sta startIndex
 lda fx
 lsr a
 lsr a
 lsr a
 lsr a
 lsr a
 sta vx8
 eor #$ff
 clc
 adc #9
 sta depthX
 lda vx8
 clc
 adc #>phases
 sta xphase+1
 lda fy
 lsr a
 lsr a
 lsr a
 lsr a
 lsr a
 sta vy8
 eor #$ff
 clc
 adc #9
 sta depthY
 lda vy8
 clc
 adc #>phases
 sta yphase+1
 lda #0
 sta xphase
 sta yphase
 sta rowptr
 sta htptr
 sta rays
 sta col
 lda startPage
 sta rowptr+1
 ldy startIndex
 lda (rowptr),y
 bpl :+
 lda #0                     ; standing in an open door
: sta zone
 and #$18
 sta ceilingMode
 lda #$ff
 sta upperMask
 lda zone
 and #$50                   ; SKY1 and ceiling lights use the silver palette
 beq :+
 lda #0
 sta upperMask
: lda zone
 and #32
 sta poolOffset
 beq :+
 lda #<slimeLut
 ldy #>slimeLut
 bne :++
: lda #<floorlut
 ldy #>floorlut
: sta surface
 sty surface+1
 lda zone
 and #64
 beq @indoor
 lda yaw
 lsr a
 clc
 adc #16
 and #31
 bpl @phase
@indoor:
 lda #$80
@phase:
 sta skyPhase
 rts

renderHalf:
 ; Compute one extra ray on the first refresh. Enemies need the full
 ; depth buffer, so the second refresh carries more sprite work.
 lda #17
 ldx half
 beq :+
 lda #32
: sta endCol
renderColumn:
 ldx col
 clc
 lda yaw
 adc rayoff,x
 sta rdir
 tay
 lda slope,y
 sta sl
 ; The second coordinate is a quarter-turn of the same phase table.
 tya
 clc
 adc #64
 tay
 lda (yphase),y
 ldy rdir
 clc
 adc (xphase),y
 sta err
 lda startPage
 sta rowptr+1
 ldy startIndex
 ldx #raylimit
 lda rdir
 bmi @north
 cmp #64
 bcs @sw
 jmp dqSE
@sw: jmp dqSW
@north:
 cmp #192
 bcs @ne
 jmp dqNW
@ne: jmp dqNE

.macro castRay label, east, south
.local loop,vert,xcell,xhit,yhit,advance
label:
loop:
 lda err
 clc
 adc sl
 sta err
 bcs vert
 tya
 .if east
 adc #64
 tay
 bcc xcell
 inc rowptr+1
 .else
 sbc #63                   ; carry is clear, so subtract 64
 tay
 bcs xcell
 dec rowptr+1
 .endif
xcell:
 lda (rowptr),y
 bmi xhit
advance:
 dex
 bne loop
 jmp horizon
vert:
 .if south
 iny
 .else
 dey
 .endif
 lda (rowptr),y
 bmi yhit
 dex
 bne loop
 jmp horizon
xhit:
 cmp #$c0
 bcc :+
 stx rayleft
 and #7
 tax
 lda bits,x
 and doors
 ldx rayleft
 cmp #0
 bne advance
 lda (rowptr),y
: stx rayleft
 ldx col
 sta hitwall,x
 lda #0
 sta ang
 .if east
 lda vx8
 .else
 lda depthX
 .endif
 sta tf
 jmp rayDepth
yhit:
 cmp #$c0
 bcc :+
 stx rayleft
 and #7
 tax
 lda bits,x
 and doors
 ldx rayleft
 cmp #0
 bne advance
 lda (rowptr),y
: stx rayleft
 ldx col
 sta hitwall,x
 lda #8
 sta ang
 .if south
 lda vy8
 .else
 lda depthY
 .endif
 sta tf
 jmp rayDepth
.endmacro
castRay dqSE,1,1
castRay dqSW,0,1
castRay dqNW,0,0
castRay dqNE,1,0

horizon:
 ldx col
 lda #$80
 sta hitwall,x
 lda #$7f
 sta zbuf,x
 lda #0
 sta shades,x
 lda #2
 jmp drawColumn

rayDepth:
 tya
 and #63
 sec
 sbc py
 bpl :+
 eor #$ff
 adc #1
: sta dy
 lda #raylimit+1
 sec
 sbc rayleft
 cmp maxsteps
 bcc :+
 sta maxsteps
: sec
 sbc dy
 sta dx
 cmp dy
 bcs :+
 lda dy
: asl a
 asl a
 sta zbuf,x
 ; A closed door's low bits encode its switch, never its surface.
 lda hitwall,x
 cmp #$c0
 bcc :+
 lda #3
: and #7
 ora ang
 tay
 lda shadeTable,y
 sta shades,x
 lda materialTable,y
 sta mat
 ; At an X crossing the remaining error spans [slope,256).
 ; At a Y crossing it spans [0,slope). Split at each midpoint
 ; to attach the two texture strips to world space.
 ldy rdir
 lda ang
 bne @alongY
 sec
 lda sl
 ror a
 cmp err
 bcc :+
 inc mat
: lda absx,y
 ldy dx
 jmp @project
@alongY:
 lda sl
 lsr a
 cmp err
 bcs :+
 inc mat
: lda absy,y
 ldy dy
@project:
 clc
 adc #>height
 sta htptr+1
 tya
 asl a
 asl a
 asl a
 sec
 sbc tf
 tay
 lda (htptr),y
 ora correctionRow,x
 tay
 lda correctedHeight,y
 ldy mat
 ora stripBase,y
drawColumn:
 tay
 lda skyPhase
 bmi @regular
 sty profileKey
 ; Replace whole pairs of unobstructed ceiling rows, preserving partial
 ; wall tiles. A duplicated 32-column SKY1 strip wraps without a branch.
 clc
 adc col
 tay
 lda profileKey
 and #31
 cmp #29
 bcs @restore0
 sta heightId
 lda sky0,y
 sta viewh,x
 lda sky1,y
 sta viewh+32,x
 lda heightId
 cmp #26
 bcs @restore2
 lda sky2,y
 sta viewh+64,x
 lda sky3,y
 sta viewh+96,x
 lda heightId
 cmp #19
 bcs @restore4
 lda sky4,y
 sta viewh+128,x
 lda sky5,y
 sta viewh+160,x
 lda heightId
 cmp #11
 bcs @restore6
 lda sky6,y
 sta viewh+192,x
 lda sky7,y
 sta viewh+224,x
 jmp @restore8
 .repeat 4,I
 .ident(.sprintf("@restore%d",2*I+2)):
 ldy profileKey
 jmp .ident(.sprintf("@row%d",2*I+2))
 .endrepeat
@restore0:
 ldy profileKey
@regular:
 .repeat 4,I
 .ident(.sprintf("@row%d",I*2)):
 .repeat 2,J
 lda profiles+(I*2+J)*256,y
 sta viewh+(I*2+J)*32,x
 .endrepeat
 .endrepeat
@row8:
 .repeat 14,I
 lda profiles+(I+8)*256,y
 sta viewh+(I+8)*32,x
 .endrepeat
 inc col
 lda col
 cmp endCol
 beq :+
 jmp renderColumn
: sta rays
 ; Always send sixteen floor columns. Ray 16 was already cast but
 ; its floor samples travel with the second half.
 lda half
 clc
 adc #16
 sta endCol
 jsr ground
 ; Horizontal pairs share a PPU palette. The wall on the right of a
 ; pair supplies its color, with the same value above and below.
 ldx half
 ldy attrOffset
 .repeat 4,I
 lda shades+1+I*4,x
 asl a
 asl a
 ora shades+3+I*4,x
 tax
 lda packedPal,x
 sta colors+I,y
 and upperMask
 sta upperColors+I,y
 lda colors+I,y
 ldx poolOffset
 beq :+
 lda #$ff
: sta lowerColors+I,y
 ldx half
 .endrepeat
 jmp message

shadeTable: .byte 1,1,3,2, 3,3,0,2, 0,1,3,2, 0,3,0,3
materialTable: .byte 0,2,4,6, 0,2,4,4, 0,2,4,6, 0,2,4,4
stripBase: .byte 0,32,64,96,128,160,192,224
packedPal: .repeat 16,I
 .byte ((I/4) + (I .mod 4)*4)*17
.endrepeat

ground:
.macro groundRow R,U,V,D,E,saveU,saveV
.local resume,start,loop,next
 ldy yaw
 lda D,y
 sta floD
 lda E,y
 sta floE
 ldx half
 bne resume
 clc
 lda U,y
 adc fx
 sta floU
 clc
 lda V,y
 adc fy
 sta floV
 jmp start
resume:
 lda saveU
 sta floU
 lda saveV
 sta floV
start:
loop:
 lda viewh+32*R,x
 cmp #FLOOR
 bcc next
 lda floV
 and #$f0
 ldy floU
 ora shiftr4,y
 tay
 lda (surface),y
 sta viewh+32*R,x
 .if R=20
 bit zone
 bvs next
 lda ceilingMode
 beq :+
 cmp #16
 lda #DARK_PANEL
 bcc :++
 lda #LIGHT_PANEL
 bcs :++
: lda ceilingLut,y
: sta viewh+32,x
 .endif
next:
 clc
 lda floU
 adc floD
 sta floU
 clc
 lda floV
 adc floE
 sta floV
 inx
 cpx endCol
 bne loop
 lda floU
 sta saveU
 lda floV
 sta saveV
.endmacro
 groundRow 19,floor0U,floor0V,floor0D,floor0E,$80,$81
 groundRow 20,floor1U,floor1V,floor1D,floor1E,$82,$83
 groundRow 21,floor2U,floor2V,floor2D,floor2E,$84,$85
 rts
