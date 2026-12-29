; The y coordinates are tile rows in the drawing page (23 or 25 visible rows).
; No code here touches PPU registers or the DMA page waiting to be shown.
; Record a lamp and up to two shadow positions before crossing into the
; stamp bank. The sprite pass reuses the same arctangent table afterwards.
.segment "OBJECT"
lampX=$20
lampY=$21
beamPtr=$22
sampleID=$24
beaconCol=$25
beaconRow=$26
haloStart=$27
floorRow=$6068
sourceCol=$606c
rangeZ=$6070
roofRow=$6074


; Lamps are centered on existing ceiling fittings, in world coordinates.
; Index zero is the title screen.
railX: .byte 0,60,36,60,60,60,84,36,36,84,36,60,84
railY: .byte 0,60,36,60,36,36,60,60,36,36,60,36,60
locateLights:
 lda #19
 jsr switch8
 ldx room
 lda railX,x
 sta lampX
 sta objectX
 lda railY,x
 ldy lightSetting
 beq :+
 ; 36 and 60 are fixture centers on opposite sides of the axis.
 eor #24
: sta lampY
 sta objectY
 lda #0
 sta sampleID
 sta rangeZ
 sta rangeZ+1
 sta rangeZ+2
 jsr aimLight
@guard:
 ldx sampleID
 inc sampleID
 lda enemyHp,x
 beq @next
 lda enemyZ,x
 lsr a
 lsr a
 clc
 adc #>penumbra0
 sta beamPtr+1
 lda #0
 sta beamPtr
 lda enemyX,x
 sec
 sbc lampX
 tay
 lda (beamPtr),y
 clc
 adc enemyX,x
 cmp length
 bcc :+
 lda enemyX,x
: sta objectX
 lda enemyY,x
 sec
 sbc lampY
 tay
 lda (beamPtr),y
 clc
 adc enemyY,x
 cmp lowY
 bcc @edge
 cmp highY
 bcc :+
@edge:
 lda enemyY,x
: sta objectY
 jsr aimLight
@next:
 lda sampleID
 cmp #2
 bcc @guard
 rts

aimLight:
 ldx sampleID
 jsr heading
 lda bearing
 clc
 adc #36
 cmp #73
 bcc :+
 rts
: tay
 ldx sampleID
 lda lightSlope,y
 sta sourceCol,x
 lda depthBank,y
 sta beamPtr+1
 lda depthGroup,y
 sta beamPtr
 ; Estimate distance as max(dx,dy) + min(dx,dy)/2, then apply a
 ; cosine correction to get depth along the viewing direction.
 lda mx
 cmp my
 bcc :+
 lsr my
 clc
 adc my
 jmp @forward
: lsr a
 clc
 adc my
@forward:
 lsr a
 tay
 lda (beamPtr),y
 sta rangeZ,x
 ; Project the receiver at its own floor height, including a moving
 ; platform or a higher step. Only the lamp also illuminates the roof.
 ldy objectY
 lda feetZ
 lsr a
 lsr a
 sec
 sbc #5
 sbc heightMap,y
 tay
 lda actorFootLow,y
 sta beamPtr
 lda actorFootHigh,y
 sta beamPtr+1
 ldy rangeZ,x
 lda (beamPtr),y
 clc
 adc viewMid
 sta floorRow,x
 cpx #0
 bne @done
.ifdef VAULT
 lda feetZ
 sec
 sbc #32
 .repeat 4
 asl a
 .endrepeat
 clc
 adc rangeZ
 tay
 lda viewMid
 sec
 sbc ceilingZ-1,y
.else
 ; The ceiling grid samples a reflected plane 16 units from
 ; the eye. Use that same projection at every camera elevation.
 lda viewMid
 sec
 sbc ceilingOffset-1,y
.endif
 sta roofRow
@done:
 rts

.include "lightdata.inc"
.ifdef VAULT
.include "beacon.inc"
.endif

.segment "EXTRA"
; Each nametable tile is either a wall/step (<144) or part of a
; horizontal surface. Paint the already shaded surfaces in place.
; Edge checks work for negative origins by unsigned wraparound.
.macro lightPixel pattern
 .local lit,skip,high
 .ifnblank pattern
 .if pattern
 cpy #25
 bcs skip
 lda (outPtr),y
.ifdef VAULT
 ; Only rewrite exposed plane or pool tiles. Silhouettes, steps,
 ; lintels and the doors behind them remain opaque.
 .if pattern>=240
 cmp #237
 bne skip
 .elseif pattern>=172
 cmp #238
 bne skip
 .else
 cmp #172
 bcc skip
 cmp #203
 bcs high
 and #3
 cmp #3
 bne lit
 beq skip
high:
 cmp #234
 bcc skip
 cmp #237
 beq skip
 cmp #239
 bcs skip
 .endif
.else
 cmp #144
 bcc skip
 cmp #241
 bcs skip
.endif
lit:
 lda #pattern
 sta (outPtr),y
skip:
 .endif
 .endif
.endmacro

.macro postLight a0,a1,a2,a3,a4
 .local next
 cpx #32
 .ifdef VAULT
 bcc :+
 jmp next
:
 .else
 bcs next
 .endif
 lda screenLo,x
 ora paintOffset
 sta outPtr
 lda screenHi,x
 sta outPtr+1
 ldy haloStart
 lightPixel a0
 .ifnblank a1
 iny
 lightPixel a1
 .endif
 .ifnblank a2
 iny
 lightPixel a2
 .endif
 .ifnblank a3
 iny
 lightPixel a3
 .endif
 .ifnblank a4
 iny
 lightPixel a4
 .endif
next:
 inx
.endmacro

shadeRoom:
 lda rangeZ
 beq @shadows
 lda sourceCol
 sta beaconCol
 jsr fitLamp
 lda sourceCol
 sta beaconCol
 lda floorRow
 cmp #27
 bcs @shadows
 sta beaconRow
 jsr drawPool
@shadows:
 ldx #1
 jsr @one
 ldx #2
@one:
 lda rangeZ,x
 beq @finished
 lda floorRow,x
 cmp #26
 bcs @finished
 sta beaconRow
 lda sourceCol,x
 sta beaconCol
 lda rangeZ,x
 cmp #17
 bcs :+
 jmp umbraNear
: cmp #34
 bcs :+
 jmp umbraMid
: jmp umbraFar
@finished:
 rts
 ; Pick the actual painted fitting nearest to the projected lamp.
 ; Intersections use the camera's three-unit grid phase. Their rounded
 ; column can differ from the object projection by an 8-pixel cell.
fitLamp:
.ifdef VAULT
 lda roofRow
 cmp #23
 bcs @no
 sta beaconRow
 ldx beaconCol
 cpx #32
 bcs @no
 lda screenLo,x
 ora paintOffset
 sta outPtr
 lda screenHi,x
 sta outPtr+1
 ldy beaconRow
 lda (outPtr),y
 cmp #237
 bne @no
 lda rangeZ
 cmp #30
 bcs :+
 jmp glowNear
: jmp glowFar
@no:
 rts
.else
 lda roofRow
 clc
 adc #2
 cmp #19
 bcs @no
 ldy #0
@candidate:
 lda sourceCol
 clc
 adc dxCell,y
 cmp #32
 bcs @next
 tax
 lda screenLo,x
 ora paintOffset
 sta outPtr
 lda screenHi,x
 sta outPtr+1
 sty haloStart
 lda roofRow
 clc
 adc dyCell,y
 cmp viewMid
 bcs @next
 tay
 lda (outPtr),y
 cmp #241
 bcs @hit
 ldy haloStart
@next:
 iny
 cpy #9
 bcc @candidate
@no:
 rts
@hit:
 sty beaconRow
 stx beaconCol
 ; The lamp housing already occupies the center of the glow. A
 ; slimmer ceiling halo leaves the full falloff for the open floor.
 lda rangeZ
 cmp #28
 bcs :+
 jmp poolMid
: jmp poolFar
.endif
drawPool:
 lda rangeZ
 cmp #22
 bcs :+
 jmp poolNear
: cmp #35
 bcs :+
 jmp poolMid
: jmp poolFar

dxCell: .byte 0,0,0,255,1,255,1,255,1
dyCell: .byte 0,255,1,0,0,255,255,1,1
.include "lightcode.inc"
.ifdef VAULT
.include "vaultglow.inc"
.endif
