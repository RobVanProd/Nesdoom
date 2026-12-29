; Primary ray pass. A closed bay has four boundary planes. With one
; interlock up, an additional X plane can be visible through its aperture.
; A ray through the aperture never traverses a third chamber.
.include "trig.inc"

; Classify the four relative heights once per view.
crossMap=$20
crossing: .byte $83,$82,$81,0,1,2,3

; Quadrant order is SE, SW, NE, NW. The X and Y distances, trims
; and first side-wall angle are constant across each quarter-turn.
; The second group describes a chamber beyond an open interlock.
firstSide=wallInk
xRange=firstSide+8
yRange=firstSide+16
sideTrim=firstSide+24
sideHeight=doorU
sideWidth=doorU+8
originX=doorU+16
gateEnd=doorU+24
gateBegin=doorU+28
endPtr=$30
farPtr=$32
sideSign=$37
switchKind=$38
gateQuad=$39
remoteSwitch=$3a
gateLog=$3b
rayEntry=$3c
coverBegin=$32
coverEnd=$33
coverLimit=$35
coverBytes=$37
coverFirst=$38

; One column of the wall atlas has 768 bytes of strip data, followed
; by two groups of 96 thresholds. Each threshold is the first acute
; angle whose rounded tangent would place a ray beyond the side wall.
.macro wallCorner idx,base
 stx xRange+idx+base
 stx xRange+idx+base+2
 lda limitBank,x
 sta $8001
 lda limitLo,x
 sta tPtr
 lda limitHi,x
 sta tPtr+1
 ldy yRange+base
 dey
 lda (tPtr),y
 sta firstSide+idx+base
 ldy yRange+base+2
 lda (tPtr),y
 sta firstSide+idx+base+2
.endmacro

; X indexes the ray angle and Y is the distance along the selected
; axis. The logarithmic correction gives a perpendicular depth bin.
.macro primaryDepth correction
 lda logDist,y
 clc
 adc correction,x
 bcc :+
 lda #255
 clc
: ldx colRight
 adc rayAdjust,x
.ifdef VAULT
 sta rayAbs,x
.endif
 tay
 lda qClamp,y
 sta wallDepth,x
.endmacro

.macro textureEnd ptr,switch
 ldy bayTheme,x
 lda endLo,y
 sta ptr
 lda endHi,y
 clc
 adc #>endTexture
 sta ptr+1
 lda switchMask,x
 beq :+
 lda #3
 bne :++
: lda #6
: sta switch
.endmacro

.if .defined(LIGHTING) .and .not .defined(NO_REUSE)
; Ray results stay in internal RAM until the next cast. The camera
; moves in finer steps than the ray origin, so several views can share
; the same intersections. Repaint everything, including the lighting,
; enemies, pitch and HUD. Any active interlock invalidates reuse.
rayKey=$6078
.macro matchKey variable,key
 lda variable
 cmp rayKey+key
 bne recast
.endmacro
.macro keepKey variable,key
 lda variable
 sta rayKey+key
.endmacro
geometry:
 lda gateEdge
 bne throughDoor
 matchKey px,1
 matchKey py,2
 matchKey room,3
 matchKey feetZ,4
 matchKey liftZ,5
 ldx room
 lda switchMask,x
 cmp rayKey+6
 bne recast
 ; coverBegin..coverFirst and riseKey alias sprite scratch, so
 ; restore them each time. No other cached registers are assumed.
 lda #0
 sta visits
 sta floorType
 sta passages
 lda #32
 sta spanCount
 lda ramp
 sta vRamp
 lda yaw
 cmp rayKey
 beq :+
 sta rayKey
 jsr spin
 jmp elevation
: lda vRamp
 beq @flat
 cmp #3
 bcc @steps
 lda liftZ
 beq @flat
@steps:
 jmp reloadBands
@flat:
 rts
throughDoor:
 lda #0
 sta rayKey+3
 jsr cast
 jmp elevation
recast:
 keepKey yaw,0
 keepKey px,1
 keepKey py,2
 keepKey room,3
 keepKey feetZ,4
 keepKey liftZ,5
 ldx room
 lda switchMask,x
 sta rayKey+6
 ; Nonzero tags. Clearing the entry indexed by each new epoch sweeps
 ; every possible heading before an epoch can recur, including wrap.
 ldx rayKey+7
 inx
 bne :+
 inx
: stx rayKey+7
 lda #0
 sta tagged,x
 sta tagged
 jsr cast
 jmp elevation
.include "turn.inc"
.endif

cast:
 lda #44
 sec
 sbc feetZ
 lsr a
 lsr a
 tax
 .repeat 4,I
 lda crossing+I,x
 sta crossMap+I
 .endrepeat
 lda #6
 sta bankSelect
 sta $8000
 lda ramp
 sta vRamp
 lda #0
 sta floorType
 lda gateEdge
 beq @local
 ldy otherRoom
 lda bayProfile,y
 cmp #3
 bcs @local
 sta floorType
 cmp #0
 beq @local
 sta vRamp
@local:
 lda #0
 sta visits
 sta spanCount
 sta passages

 lda highY
 sec
 sbc py
 sta yRange
 sta yRange+1
 lda py
 sec
 sbc lowY
 sta yRange+2
 sta yRange+3
 lda length
 sec
 sbc px
 tax
 wallCorner 0,0
 ldx px
 wallCorner 1,0
 ldy highY
 dey
 lda heightMap,y
 sta sideHeight
 sta sideHeight+1
 ldy lowY
 lda heightMap,y
 sta sideHeight+2
 sta sideHeight+3
 ldx room
 lda wing,x
 sta sideTrim+2
 sta sideTrim+3
 ora #8
 sta sideTrim
 sta sideTrim+1
 lda px
 .repeat 4,I
 sta originX+I
 .endrepeat
 lda length
 .repeat 4,I
 sta sideWidth+I
 .endrepeat
 textureEnd endPtr,switchKind
 lda #255
 .repeat 32,I
 sta doorDepth+I
 .endrepeat
 lda #<closedRay
 sta rayEntry
 lda #>closedRay
 sta rayEntry+1
 lda gatePos
 beq :+
 lda gateEdge
 beq :+
 jsr prepareRemote
 bcc :+
 lda #<windowRay
 sta rayEntry
 lda #>windowRay
 sta rayEntry+1
: lda #0
 sta tPtr
 ldx #31
 jmp (rayEntry)
closedRay:
 stx colRight
 lda yaw
 clc
 adc rayDelta,x
 tax
 lda angleAbs,x
 ldy quadrant,x
 jmp chooseFace
windowRay:
 stx colRight
 lda yaw
 clc
 adc rayDelta,x
 tax
 lda angleAbs,x
 ldy quadrant,x
 ; The interval is empty when the gate is closed. Otherwise its
 ; endpoints use the same rounded tangent as the surrounding face.
 cmp gateEnd,y
 bcs chooseFace
 cmp gateBegin,y
 bcc chooseFace
 inc passages
 lda gateLog
 beq @open
 clc
 adc invX,x
 bcc :+
 lda #255
: clc
 ldy colRight
 adc rayAdjust,y
 tay
 lda qClamp,y
 ldy colRight
 sta doorDepth,y
@open:
 lda quadrant,x
 ora #4
 tay
 lda angleAbs,x
chooseFace:
 cmp firstSide,y
 bcs localSide

 ; Exactly one plane remains, in the destination or the current bay.
 sty sideSign
 lda bankX,x
 sta $8001
 lda pageXDir,x
 sta tPtr+1
 lda xRange,y
 tay
 cpx #128
 bcs @north
 lda py
 adc (tPtr),y
 bcc @hit
@north:
 lda py
 sbc (tPtr),y
@hit:
 sta wallY
 primaryDepth invX
 lda wallY
 sta wallU,x
 tay
 lda sideSign
 cmp #4
 bcs @far
 lda (endPtr),y
 sta wallKind,x
 lda heightMap,y
 tay
 jmp storeHeight
@far:
 lda (farPtr),y
 sta wallKind,x
 jsr farHeight
 tay
 jmp storeHeight

localSide:
 sty sideSign
 lda bankY,x
 sta $8001
 lda pageYDir,x
 sta tPtr+1
 lda yRange,y
 sta edgeDist
 tya
 lsr a
 lda originX,y
 ldy edgeDist
 bcs @west
 adc (tPtr),y
 jmp @clamp
@west:
 sbc (tPtr),y
 bcs @clamp
 lda #0
@clamp:
 ldy sideSign
 cmp sideWidth,y
 bcc :+
 lda sideWidth,y
: sta edgeX
 ldy edgeDist
 primaryDepth invY
 lda edgeX
 clc
 adc #12
 sta wallU,x
 ldy edgeX
 lda sideBlock,y
 ldy sideSign
 ora sideTrim,y
 tay
 lda sides,y
 cmp #6
 bne :+
 lda switchKind
 ldy sideSign
 cpy #4
 bcc :+
 lda remoteSwitch
: sta wallKind,x
 ldy sideSign
 lda sideHeight,y
 tay
storeHeight:
 lda bandOffset,y
 ora wallDepth,x
 sta wallBase,x
 lda crossMap,y
 sta crossCount,x
nextRay:
 dex
 bmi :+
 jmp (rayEntry)
: lda #32
 sta spanCount
 rts

farHeight:
 lda floorType
 beq @done
 cmp #2
 bne :+
 sty temp
 lda #95
 sec
 sbc temp
 tay
: lda platformHeight,y
@done:
 rts

prepareRemote:
 tax
 dex
 stx gateQuad
 lda #0
 .repeat 4,I
 sta gateEnd+I
 .endrepeat
 ; A gate is exactly the integer interval 36 <= Y < 60. Classify
 ; the rays entering that interval before sampling either chamber.
 ; A camera outside the jambs sees only the north or south half.
 ldy xRange,x
 lda limitBank,y
 sta $8001
 lda limitLo,y
 sta tPtr
 lda limitHi,y
 sta tPtr+1
 lda py
 cmp #60
 bcs @below
 lda #59
 sec
 sbc py
 tay
 lda (tPtr),y
 sta gateEnd,x
 lda py
 cmp #36
 bcs @inside
 lda #35
 sec
 sbc py
 tay
 lda (tPtr),y
 sta gateBegin,x
 jmp @bounds
@below:
 sbc #60
 tay
 lda (tPtr),y
 sta gateBegin+2,x
 jmp @north
@inside:
 lda #0
 sta gateBegin,x
 sta gateBegin+2,x
@north:
 lda py
 sec
 sbc #36
 tay
 lda (tPtr),y
 sta gateEnd+2,x
@bounds:
 ; Convert the two unsigned angle ranges to one signed interval
 ; around the gate normal. If the field of view cannot touch it,
 ; stay on the short ray path and avoid preparing a second room.
 lda py
 cmp #36
 bcs :+
 lda gateBegin,x
 jmp @start
: lda #1
 sec
 sbc gateEnd+2,x
@start:
 sta temp
 lda py
 cmp #60
 bcs :+
 lda gateEnd,x
 jmp @end
: lda #1
 sbc gateBegin+2,x
@end:
 sec
 sbc temp
 clc
 adc #2*maxRay
 sta temp2
 lda yaw
 cpx #0
 beq :+
 lda #128
 sec
 sbc yaw
: clc
 adc #maxRay
 sec
 sbc temp
 cmp temp2
 bcc :+
 clc
 rts
: ldx otherRoom
 textureEnd farPtr,remoteSwitch
 lda wing,x
 sta sideTrim+6
 sta sideTrim+7
 ora #8
 sta sideTrim+4
 sta sideTrim+5
 lda otherWidth
 .repeat 4,I
 sta sideWidth+4+I
 .endrepeat
 lda baySouth,x
 tay
 dey
 jsr farHeight
 sta sideHeight+4
 sta sideHeight+5
 ldy bayNorth,x
 jsr farHeight
 sta sideHeight+6
 sta sideHeight+7
 ; A ray entering the aperture is inside both chambers at the gate.
 ; Only the boundary it is approaching can be crossed from there.
 lda baySouth,x
 sec
 sbc py
 bcc :+
 bne :++
: lda #1
: sta yRange+4
 sta yRange+5
 lda py
 sec
 sbc bayNorth,x
 bcs :+
 lda #0
: sta yRange+6
 sta yRange+7
 ldy gateQuad
 lda px
 cpy #1
 bcs @west
 sec
 sbc length
 jmp @center
@west:
 clc
 adc otherWidth
@center:
 .repeat 4,I
 sta originX+4+I
 .endrepeat
 ; A fully open gate has no overlay. logDist is always positive,
 ; so zero can select that case without projecting the aperture.
 lda gatePos
 cmp #16
 bne :+
 lda #0
 beq :++
: ldx xRange,y
 lda logDist,x
: sta gateLog
 lda xRange,y
 clc
 adc otherWidth
 tax
 wallCorner 0,4
 lda xRange+4
 sta xRange+5
 sta xRange+7
 lda firstSide+4
 sta firstSide+5
 lda firstSide+6
 sta firstSide+7
 sec
 rts
; Offset the rear height by +12 so a height delta never underflows.
bandOffset: .byte 96,64,32,0
platformHeight:
 .repeat 96,I
 .byte (I<32)+(I<24)+(I<16)
 .endrepeat

; A projected slope is derived from the angle of the ray relative
; to the camera. No bank contains a visible frame.
elevation:
 lda vRamp
 bne :+
 rts
: cmp #3
 bcc :+
 lda liftZ
 bne :+
 rts
: lda #23
 sta $8001
 lda yaw
 lsr a
 lsr a
 lsr a
 ora #$80
 sta anglePtr+1
 lda yaw
 .repeat 5
 asl a
 .endrepeat
 sta anglePtr
 .repeat 32,I
 ldy #I
 lda (anglePtr),y
 sta slopeV+I
 .endrepeat
reloadBands:
 lda py
 ldx vRamp
 cpx #2
 beq :+
 cpx #4
 bne :++
:
 lda #95
 sec
 sbc py
: sta riseKey
 cpx #3
 bcc :+
 clc
 adc #96
: tay
 lda bandStart,y
 sta coverBegin
 lda bandEnd,y
 sta coverEnd
 lda bandLimit,y
 sta coverLimit
 lda bandRows,y
 sta coverBytes
 lda bandFirst,y
 sta coverFirst
 rts
