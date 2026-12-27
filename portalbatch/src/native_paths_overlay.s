; V35 native shared geometric portal-span programs, live physical U/depth.
; Stock MMC5, no frame atlas. Source geometry path program chosen at
; disclosed 8-unit anchor, exact native yaw, door state; visible rows
; batched by geometric program. Actual source line transforms use the
; actual current subcell and physical line angle. Previous code untouched.
.setcpu "6502"
.segment "CODE"
.include "config.inc"
px=$0a
fx=$0b
py=$0c
fy=$0d
yaw=$0e
doors=$12
rays=$17
rayMeta=$0560
fastClass=$0540
fastProfile=$0580
fastFlag=$05c0
cachedRays=$ee
fallbackRays=$ef
cacheHits=$8f
dirtyCount=$8e
viewReuse=$f5
lastViewX=$f1
lastViewY=$f2
lastViewYaw=$f3
lastViewDoors=$f4
; Same originally retired renderer RAM as V34.
listPtr=$20
idxLo=$22
idxHi=$23
yawL=$24
yawH=$25
subX=$26
subY=$27
angleL=$28
angleH=$29
lastHalf=$2a
runY=$2b
runEnd=$2c
progL=$2d
progH=$2e
ptr=$2f
dPtr=$31
nLo=$33
nHi=$34
tLo=$35
tHi=$36
relative=$37
normalCode=$38
dbank=$39
texU=$3a
phasePtr=$3b
corrPtr=$3d
scratch=$3f
programsLo=$a0
programsHi=$c0
localCell=$0400
cellRecBank=$0401
cellRecLo=$0402
cellRecHi=$0403
groupStart=$0404
groupEnd=$0405
curCol=$0406
currentFace=$0407
currentArt=$0408
spanLo=$0409
spanHi=$040a
runLeft=$040b
runCursor=$040c
programRAM=$0410
remaining=$0430
jump=$0431
prof=$0433
lastFX=$0496
lastFY=$0497
nativeAccepted=$0490
nativeCandidates=$0491
nativePortal=$0492
nativeUnsupported=$0493
nativeFinished=$0494
fastGroups=$049f
cacheNorm=$0434
cacheTan=$0640
planeIDs=$05a0
.proc draw
 lda px
 cmp lastViewX
 bne @new
 lda py
 cmp lastViewY
 bne @new
 lda yaw
 cmp lastViewYaw
 bne @new
 lda doors
 cmp lastViewDoors
 bne @new
 lda fx
 cmp lastFX
 bne @new
 lda fy
 cmp lastFY
 bne @new
 lda #1
 sta viewReuse
 lda #0
 sta dirtyCount
 rts
@new:
 lda fx
 sta lastFX
 lda fy
 sta lastFY
 lda #0
 sta nativeAccepted
 sta nativeCandidates
 sta nativePortal
 sta nativeUnsupported
 sta nativeFinished
 sta fastGroups
 sta cacheHits
 sta fallbackRays
 sta viewReuse
 lda #32
 sta dirtyCount
 sta rays
 sta cachedRays
 ldx #NFACE-1
 lda #0
@clearCache:
 sta cacheNorm,x
 dex
 bpl @clearCache
 lda px
 sta lastViewX
 lda py
 sta lastViewY
 lda yaw
 sta lastViewYaw
 lda doors
 sta lastViewDoors
 lda px
 sec
 sbc #71
 cmp #6
 bcc :+
 jmp unsupported
:
 sta scratch
 lda py
 sec
 sbc #13
 cmp #4
 bcc :+
 jmp unsupported
:
 asl a
 sta localCell
 asl a
 clc
 adc localCell
 adc scratch
 sta localCell
 tax
 lda cellBank,x
 sta cellRecBank
 lda cellLo,x
 sta cellRecLo
 lda cellHi,x
 sta cellRecHi
 ; Actual material projection uses whole-unit camera within source cell.
 lda fx
 lsr a
 lsr a
 lsr a
 sta subX
 lda fy
 lsr a
 lsr a
 lsr a
 sta subY
 jsr oldPlaneRow
 ; Geometry anchor directory index = 4*(24*yanchor+xanchor)+2*door.
 ; x/y anchor within 32u cell are 8u spacing, never view/color bytes.
 lda px
 sec
 sbc #71
 asl a
 asl a
 sta scratch
 lda subX
 lsr a
 lsr a
 lsr a
 ora scratch
 asl a
 asl a
 sta idxLo
 lda #0
 sta idxHi
 lda py
 sec
 sbc #13
 asl a
 asl a
 sta scratch
 lda subY
 lsr a
 lsr a
 lsr a
 ora scratch
 ; yanchor*96 = yanchor*32 + yanchor*64.
 asl a
 asl a
 asl a
 asl a
 asl a
 sta scratch
 lda #0
 adc #0
 ; carry from fifth shift not enough: calculate high independently.
 lda py
 sec
 sbc #13
 asl a
 asl a
 sta ptr
 lda subY
 lsr a
 lsr a
 lsr a
 ora ptr
 pha
 lsr a
 lsr a
 lsr a
 sta idxHi ; (y*32)>>8
 lda scratch
 clc
 adc idxLo
 sta idxLo
 bcc :+
 inc idxHi
:
 pla
 pha
 asl a
 asl a
 asl a
 asl a
 asl a
 asl a
 clc
 adc idxLo
 sta idxLo
 bcc :+
 inc idxHi
:
 pla
 lsr a
 lsr a
 clc
 adc idxHi
 sta idxHi
 lda doors
 and #1
 asl a
 clc
 adc idxLo
 sta idxLo
 bcc :+
 inc idxHi
:
 lda yaw
 asl a
 sta yawL
 lda #0
 rol a
 sta yawH
 ; RLE select all 32 physical columns in increasing angular order.
 ; No runtime portal-list intersections or material view samples.
 lda #255
 sta lastHalf
 ldx #0
@decode:
 lda #0
 sta rayMeta,x
 sta fastFlag,x
 lda rayHalf,x
 sta scratch
 clc
 adc yawL
 sta angleL
 lda yawH
 ldy scratch
 bpl :+
 adc #$ff
 jmp :++
: adc #0
: and #1
 sta angleH
 cmp lastHalf
 bne @half
 lda angleL
 cmp runEnd
 bcc @store
 beq @store
 ldy runY
 iny
 iny
 iny
 jmp @scan
@half:
 sta lastHalf
 ; bank + three arrays of 1536 record pointers in directory bank.
 lda #ADIRBANK | $80
 sta $5115
 lda idxLo
 clc
 adc angleH
 sta ptr
 lda idxHi
 adc #$a0
 sta ptr+1
 ldy #0
 lda (ptr),y
 sta scratch
 lda ptr+1
 clc
 adc #6
 sta ptr+1
 lda (ptr),y
 sta listPtr
 lda ptr+1
 clc
 adc #6
 sta ptr+1
 lda (ptr),y
 sta listPtr+1
 lda scratch
 ora #$80
 sta $5115
 lda angleL
 lsr a
 lsr a
 lsr a
 lsr a
 tay
 lda (listPtr),y
 tay
@scan:
 lda (listPtr),y
 cmp angleL
 bcs @found
 iny
 iny
 iny
 bne @scan
@found:
 sta runEnd
 sty runY
 iny
 lda (listPtr),y
 sta progL
 iny
 lda (listPtr),y
 sta progH
@store:
 lda progL
 sta programsLo,x
 lda progH
 sta programsHi,x
 inx
 cpx #32
 beq :+
 jmp @decode
:
 lda #0
 sta groupStart
@group:
 ldx groupStart
 lda programsLo,x
 sta progL
 lda programsHi,x
 sta progH
 inx
@findEnd:
 cpx #32
 beq @endfound
 lda programsLo,x
 cmp progL
 bne @endfound
 lda programsHi,x
 cmp progH
 bne @endfound
 lda progH
 beq :+
 ldy groupStart
 lda planeIDs,x
 cmp planeIDs,y
 bne @endfound
: inx
 jmp @findEnd
@endfound:
 stx groupEnd
 inc nativeCandidates
 lda progH
 bne @mixed
 lda progL
 cmp #NFACE
 bcc :+
 jmp unsupported
:
 jsr opaqueGroup
 jmp @next
@mixed:
 jsr mixedGroup
@next:
 lda groupEnd
 sta groupStart
 cmp #32
 bcc @group
 lda #32
 sta nativeFinished
 rts
.endproc
 .proc oldPlaneRow
 ; Original V31G exact phase: center [12,20) in both axes, else
 ; quadrant. Its original absolute heading offset is retained.
 lda subX
 cmp #12
 bcc @quadrant
 cmp #20
 bcs @quadrant
 lda subY
 cmp #12
 bcc @quadrant
 cmp #20
 bcs @quadrant
 lda #0
 beq @phase
@quadrant:
 lda subY
 and #16
 lsr a
 lsr a
 lsr a
 sta scratch
 lda subX
 and #16
 lsr a
 lsr a
 lsr a
 lsr a
 clc
 adc scratch
 adc #1
@phase:
 asl a
 sta scratch
 lda doors
 and #1
 ora scratch
 sta scratch
 lda localCell
 asl a
 sta ptr
 asl a
 asl a
 clc
 adc ptr
 adc scratch
 tax
 lda gPlaneBank,x
 ora #$80
 sta $5115
 lda gPlanePage,x
 sta ptr+1
 lda #0
 sta ptr
 ldx #0
@ray:
 lda yaw
 clc
 adc gRayOff,x
 tay
 lda (ptr),y
 sta planeIDs,x
 inx
 cpx #32
 bcc @ray
 rts
.endproc
.proc unsupported
 inc nativeUnsupported
 lda #0
 sta groupStart
 lda #32
 sta groupEnd
 lda #0
 sta spanLo
 lda #18
 sta spanHi
 lda #0
 jsr planeGroup
 rts
.endproc
; Read one native source program once for each contiguous same geometry
; span. Source row runs carry only real source face or plane labels.
 .proc mixedGroup
 lda progH
 sec
 sbc #1
 clc
 adc #PDIRBASE | $80
 sta $5115
 ldx progL
 lda $a000,x
 ora #$80
 sta scratch
 lda $a100,x
 sta ptr
 lda $a200,x
 sta ptr+1
 lda scratch
 sta $5115
 ldy #0
 lda (ptr),y
 sta runLeft
 asl a
 clc
 adc runLeft
 clc
 adc #19
 tay
@copy:
 lda (ptr),y
 sta programRAM,y
 dey
 bpl @copy
 ; Resolve the separately factored G plane-only profile. Sparse
 ; binding count median2, no camera images or wall selectors stored.
 lda runLeft
 asl a
 clc
 adc runLeft
 clc
 adc #20
 tay
 lda (ptr),y
 tax
 lda groupStart
 tay
 lda planeIDs,y
 sta scratch
 lda runLeft
 asl a
 clc
 adc runLeft
 clc
 adc #20
 tay
@bind:
 iny
 lda (ptr),y
 cmp scratch
 beq @template
 iny
 iny
 dex
 bne @bind
 inc nativeUnsupported
 jmp @basebegin
@template:
 iny
 lda (ptr),y
 sta scratch
 iny
 lda (ptr),y
 clc
 adc #TEMPLATEBASE | $80
 sta $5115
 lda scratch
 lsr a
 lsr a
 lsr a
 clc
 adc #$a0
 sta ptr+1
 lda scratch
 asl a
 asl a
 asl a
 asl a
 asl a
 sta ptr
 ldy #18
@basetemplate:
 lda (ptr),y
 sta programRAM+1,y
 dey
 bpl @basetemplate
@basebegin:
 ; One plane-template pass per shared geometry program. All wall
 ; slots (zero placeholders) are replaced by native physical UV.
 ldx groupStart
@base:
 lda programRAM+1
 sta rayMeta,x
.repeat 18,R
 lda programRAM+2+R
 .if R<8
 sta $0700+R*32,x
 .elseif R<15
 sta $0300+(R-8)*32,x
 .else
 sta $04a0+(R-15)*32,x
 .endif
.endrepeat
 inx
 cpx groupEnd
 bcc @base
 lda runLeft
 beq @done
 lda #20
 sta runCursor
@run:
 ldx runCursor
 lda programRAM,x
 sta spanLo
 inx
 lda programRAM,x
 sta spanHi
 inx
 lda programRAM,x
 inx
 stx runCursor
 jsr wallGroup
 dec runLeft
 bne @run
@done:rts
.endproc
.proc opaqueGroup
 jsr profiles
 lda currentArt
 ora #$80
 sta $5115
 ldy groupStart
@pub:
 lda currentArt
 ora #$80
 sta fastClass,y
 lda #1
 sta fastFlag,y
 ldx fastProfile,y
 lda $af00,x
 sta $04a0,y
 lda $b000,x
 sta $04c0,y
 lda $b100,x
 sta $04e0,y
 iny
 cpy groupEnd
 bcc @pub
 inc fastGroups
 rts
.endproc
.proc wallGroup
 jsr profiles
 lda currentArt
 ora #$80
 sta $5115
 jsr setInterval
 lda groupStart
 sta curCol
@each:
 ldy curCol
 ldx fastProfile,y
 jsr copySpan
 inc curCol
 lda curCol
 cmp groupEnd
 bcc @each
 rts
.endproc
.proc planeGroup
 sta currentFace
 tax
 lda planeFloor,x
 beq @plane
 ; Preserve original live bottom-row floor updater semantics.
 lda #0
 sta scratch
 lda spanLo
 cmp #16
 bcc @f16
 beq @f16
 jmp @f17
@f16:
 lda spanHi
 cmp #17
 bcc @f17
 lda #$10
 sta scratch
@f17:
 lda spanHi
 cmp #18
 bcc @bits
 lda scratch
 ora #$20
 sta scratch
@bits:
 ldy groupStart
@bitloop:
 lda rayMeta,y
 ora scratch
 sta rayMeta,y
 iny
 cpy groupEnd
 bcc @bitloop
@plane:
 lda #PLANEBANK | $80
 sta $5115
 lda groupStart
 sta curCol
@each:
 ldy curCol
 ldx currentFace
 jsr fillInterval
 inc curCol
 lda curCol
 cmp groupEnd
 bcc @each
 rts
.endproc
; Compute source-relative U and forward perspective depth for every
; native screen ray in this physically visible group. One transform
; and one distance-bank switch per real line/group, no portal walk.
.proc profiles
 sta currentFace
 tax
 lda cacheNorm,x
 bne @cached
 jsr transform
 ldx currentFace
 lda normalCode
 sta cacheNorm,x
 lda tLo
 sta cacheTan,x
 bcs :+
 ; Explicit invalid topology anchor/physical line marker. Native visual
 ; error visible and evaluated; not silently old art fallback.
 inc nativeUnsupported
:
 jmp @ready
@cached:
 sta normalCode
 lda cacheTan,x
 sta tLo
 lda yawL
 sec
 sbc faceAngle,x
 sta relative
 lda faceArt,x
 sta currentArt
 lda phaseLo,x
 sta phasePtr
 lda phaseHi,x
 sta phasePtr+1
 jsr distancePointer
@ready:
 lda dbank
 sta $5115
 lda groupStart
 sta curCol
@uv:
 ldx curCol
 lda relative
 clc
 adc rayHalf,x
 bmi @negative
 tay
 lda (dPtr),y
 clc
 adc tLo
 jmp @phase
@negative:
 eor #$ff
 clc
 adc #1
 tay
 lda tLo
 sec
 sbc (dPtr),y
@phase:
 sta texU
 inc dPtr+1
 lda (dPtr),y
 tay
 dec dPtr+1
 lda corrLo,x
 sta corrPtr
 lda corrHi,x
 sta corrPtr+1
 lda (corrPtr),y
 sta scratch
 ldy texU
 lda (phasePtr),y
 ora scratch
 sta fastProfile,x
 inc nativeAccepted
 inc curCol
 lda curCol
 cmp groupEnd
 bcc @uv
 rts
.endproc
; Original physical line source normal/tangent transform. Actual
; current subcell, not the 8u visibility anchor, drives source U/depth.
.proc transform
 lda currentFace
 lsr a
 lsr a
 lsr a
 lsr a
 lsr a
 sta scratch
 lda currentFace
 asl a
 asl a
 asl a
 clc
 adc cellRecLo
 sta ptr
 lda scratch
 adc cellRecHi
 sta ptr+1
 lda cellRecBank
 ora #$80
 sta $5115
 ldy #0
 lda (ptr),y
 sta nLo
 iny
 lda (ptr),y
 sta nHi
 iny
 lda (ptr),y
 sta tLo
 iny
 lda (ptr),y
 sta tHi
 iny
 lda yawL
 sec
 sbc (ptr),y
 sta relative
 iny
 iny
 lda (ptr),y
 tax
 iny
 lda (ptr),y
 sta currentArt
 lda #CONSTBANK | $80
 sta $5115
 lda oriLo,x
 sta ptr
 lda oriHi,x
 sta ptr+1
 ldy subX
 lda (ptr),y
 jsr addN
 lda subY
 clc
 adc #32
 tay
 lda (ptr),y
 jsr addN
 lda subX
 clc
 adc #64
 tay
 lda (ptr),y
 jsr addT
 lda subY
 clc
 adc #96
 tay
 lda (ptr),y
 jsr addT
 ldx currentFace
 lda phaseLo,x
 sta phasePtr
 lda phaseHi,x
 sta phasePtr+1
 lda nHi
 bmi @nearclamp
 ora nLo
 beq @nearclamp
 lda nHi
 beq @near
 cmp #1
 beq @mid1
 cmp #2
 bne @far
 lda nLo
 bmi @far
 lsr a
 lsr a
 clc
 adc #192
 jmp @code
@mid1:
 lda nLo
 lsr a
 lsr a
 clc
 adc #128
 jmp @code
@near:
 lda nLo
 lsr a
 jmp @code
@far:
 lda nLo
 sec
 sbc #128
 sta scratch
 lda nHi
 sbc #2
 cmp #2
 bcs @max
 asl a
 asl a
 asl a
 asl a
 sta prof
 lda scratch
 lsr a
 lsr a
 lsr a
 lsr a
 clc
 adc prof
 clc
 adc #224
 bcc @code
@max:
 lda #255
 jmp @code
@nearclamp:
 lda #1
@code:
 bne :+
 lda #1
: sta normalCode
 jsr distancePointer
 lda nHi
 bmi @invalid
 sec
 rts
@invalid:
 clc
 rts
.endproc
.proc distancePointer
 lda normalCode
 lsr a
 lsr a
 lsr a
 lsr a
 clc
 adc #DBASE | $80
 sta dbank
 lda #0
 sta dPtr
 lda normalCode
 and #15
 asl a
 clc
 adc #$a0
 sta dPtr+1
 rts
.endproc
.proc addN
 sta scratch
 clc
 adc nLo
 sta nLo
 lda nHi
 ldx scratch
 bpl :+
 adc #$ff
 jmp :++
: adc #0
: sta nHi
 rts
.endproc
.proc addT
 ; Only low U byte is needed for power-of-two source texture widths.
 clc
 adc tLo
 sta tLo
 rts
.endproc
; Native fixed span row-copy, shared suffix per end row. No row
; counter or per-row branch. 171 interval entry points in 1.05 KiB.
.proc setInterval
 ldx spanHi
 lda triIndex,x
 clc
 adc spanLo
 tax
 lda fillJumpLo,x
 sta jump
 lda fillJumpHi,x
 sta jump+1
 rts
.endproc
.proc fillInterval
 stx prof
 jsr setInterval
 ldx prof
 jmp (jump)
.endproc
.proc copySpan
 jmp (jump)
.endproc
f1_0:
 lda $a000,x
 sta $0700,y
 rts
f2_0:
 lda $a000,x
 sta $0700,y
f2_1:
 lda $a100,x
 sta $0720,y
 rts
f3_0:
 lda $a000,x
 sta $0700,y
f3_1:
 lda $a100,x
 sta $0720,y
f3_2:
 lda $a200,x
 sta $0740,y
 rts
f4_0:
 lda $a000,x
 sta $0700,y
f4_1:
 lda $a100,x
 sta $0720,y
f4_2:
 lda $a200,x
 sta $0740,y
f4_3:
 lda $a300,x
 sta $0760,y
 rts
f5_0:
 lda $a000,x
 sta $0700,y
f5_1:
 lda $a100,x
 sta $0720,y
f5_2:
 lda $a200,x
 sta $0740,y
f5_3:
 lda $a300,x
 sta $0760,y
f5_4:
 lda $a400,x
 sta $0780,y
 rts
f6_0:
 lda $a000,x
 sta $0700,y
f6_1:
 lda $a100,x
 sta $0720,y
f6_2:
 lda $a200,x
 sta $0740,y
f6_3:
 lda $a300,x
 sta $0760,y
f6_4:
 lda $a400,x
 sta $0780,y
f6_5:
 lda $a500,x
 sta $07a0,y
 rts
f7_0:
 lda $a000,x
 sta $0700,y
f7_1:
 lda $a100,x
 sta $0720,y
f7_2:
 lda $a200,x
 sta $0740,y
f7_3:
 lda $a300,x
 sta $0760,y
f7_4:
 lda $a400,x
 sta $0780,y
f7_5:
 lda $a500,x
 sta $07a0,y
f7_6:
 lda $a600,x
 sta $07c0,y
 rts
f8_0:
 lda $a000,x
 sta $0700,y
f8_1:
 lda $a100,x
 sta $0720,y
f8_2:
 lda $a200,x
 sta $0740,y
f8_3:
 lda $a300,x
 sta $0760,y
f8_4:
 lda $a400,x
 sta $0780,y
f8_5:
 lda $a500,x
 sta $07a0,y
f8_6:
 lda $a600,x
 sta $07c0,y
f8_7:
 lda $a700,x
 sta $07e0,y
 rts
f9_0:
 lda $a000,x
 sta $0700,y
f9_1:
 lda $a100,x
 sta $0720,y
f9_2:
 lda $a200,x
 sta $0740,y
f9_3:
 lda $a300,x
 sta $0760,y
f9_4:
 lda $a400,x
 sta $0780,y
f9_5:
 lda $a500,x
 sta $07a0,y
f9_6:
 lda $a600,x
 sta $07c0,y
f9_7:
 lda $a700,x
 sta $07e0,y
f9_8:
 lda $a800,x
 sta $0300,y
 rts
f10_0:
 lda $a000,x
 sta $0700,y
f10_1:
 lda $a100,x
 sta $0720,y
f10_2:
 lda $a200,x
 sta $0740,y
f10_3:
 lda $a300,x
 sta $0760,y
f10_4:
 lda $a400,x
 sta $0780,y
f10_5:
 lda $a500,x
 sta $07a0,y
f10_6:
 lda $a600,x
 sta $07c0,y
f10_7:
 lda $a700,x
 sta $07e0,y
f10_8:
 lda $a800,x
 sta $0300,y
f10_9:
 lda $a900,x
 sta $0320,y
 rts
f11_0:
 lda $a000,x
 sta $0700,y
f11_1:
 lda $a100,x
 sta $0720,y
f11_2:
 lda $a200,x
 sta $0740,y
f11_3:
 lda $a300,x
 sta $0760,y
f11_4:
 lda $a400,x
 sta $0780,y
f11_5:
 lda $a500,x
 sta $07a0,y
f11_6:
 lda $a600,x
 sta $07c0,y
f11_7:
 lda $a700,x
 sta $07e0,y
f11_8:
 lda $a800,x
 sta $0300,y
f11_9:
 lda $a900,x
 sta $0320,y
f11_10:
 lda $aa00,x
 sta $0340,y
 rts
f12_0:
 lda $a000,x
 sta $0700,y
f12_1:
 lda $a100,x
 sta $0720,y
f12_2:
 lda $a200,x
 sta $0740,y
f12_3:
 lda $a300,x
 sta $0760,y
f12_4:
 lda $a400,x
 sta $0780,y
f12_5:
 lda $a500,x
 sta $07a0,y
f12_6:
 lda $a600,x
 sta $07c0,y
f12_7:
 lda $a700,x
 sta $07e0,y
f12_8:
 lda $a800,x
 sta $0300,y
f12_9:
 lda $a900,x
 sta $0320,y
f12_10:
 lda $aa00,x
 sta $0340,y
f12_11:
 lda $ab00,x
 sta $0360,y
 rts
f13_0:
 lda $a000,x
 sta $0700,y
f13_1:
 lda $a100,x
 sta $0720,y
f13_2:
 lda $a200,x
 sta $0740,y
f13_3:
 lda $a300,x
 sta $0760,y
f13_4:
 lda $a400,x
 sta $0780,y
f13_5:
 lda $a500,x
 sta $07a0,y
f13_6:
 lda $a600,x
 sta $07c0,y
f13_7:
 lda $a700,x
 sta $07e0,y
f13_8:
 lda $a800,x
 sta $0300,y
f13_9:
 lda $a900,x
 sta $0320,y
f13_10:
 lda $aa00,x
 sta $0340,y
f13_11:
 lda $ab00,x
 sta $0360,y
f13_12:
 lda $ac00,x
 sta $0380,y
 rts
f14_0:
 lda $a000,x
 sta $0700,y
f14_1:
 lda $a100,x
 sta $0720,y
f14_2:
 lda $a200,x
 sta $0740,y
f14_3:
 lda $a300,x
 sta $0760,y
f14_4:
 lda $a400,x
 sta $0780,y
f14_5:
 lda $a500,x
 sta $07a0,y
f14_6:
 lda $a600,x
 sta $07c0,y
f14_7:
 lda $a700,x
 sta $07e0,y
f14_8:
 lda $a800,x
 sta $0300,y
f14_9:
 lda $a900,x
 sta $0320,y
f14_10:
 lda $aa00,x
 sta $0340,y
f14_11:
 lda $ab00,x
 sta $0360,y
f14_12:
 lda $ac00,x
 sta $0380,y
f14_13:
 lda $ad00,x
 sta $03a0,y
 rts
f15_0:
 lda $a000,x
 sta $0700,y
f15_1:
 lda $a100,x
 sta $0720,y
f15_2:
 lda $a200,x
 sta $0740,y
f15_3:
 lda $a300,x
 sta $0760,y
f15_4:
 lda $a400,x
 sta $0780,y
f15_5:
 lda $a500,x
 sta $07a0,y
f15_6:
 lda $a600,x
 sta $07c0,y
f15_7:
 lda $a700,x
 sta $07e0,y
f15_8:
 lda $a800,x
 sta $0300,y
f15_9:
 lda $a900,x
 sta $0320,y
f15_10:
 lda $aa00,x
 sta $0340,y
f15_11:
 lda $ab00,x
 sta $0360,y
f15_12:
 lda $ac00,x
 sta $0380,y
f15_13:
 lda $ad00,x
 sta $03a0,y
f15_14:
 lda $ae00,x
 sta $03c0,y
 rts
f16_0:
 lda $a000,x
 sta $0700,y
f16_1:
 lda $a100,x
 sta $0720,y
f16_2:
 lda $a200,x
 sta $0740,y
f16_3:
 lda $a300,x
 sta $0760,y
f16_4:
 lda $a400,x
 sta $0780,y
f16_5:
 lda $a500,x
 sta $07a0,y
f16_6:
 lda $a600,x
 sta $07c0,y
f16_7:
 lda $a700,x
 sta $07e0,y
f16_8:
 lda $a800,x
 sta $0300,y
f16_9:
 lda $a900,x
 sta $0320,y
f16_10:
 lda $aa00,x
 sta $0340,y
f16_11:
 lda $ab00,x
 sta $0360,y
f16_12:
 lda $ac00,x
 sta $0380,y
f16_13:
 lda $ad00,x
 sta $03a0,y
f16_14:
 lda $ae00,x
 sta $03c0,y
f16_15:
 lda $af00,x
 sta $04a0,y
 rts
f17_0:
 lda $a000,x
 sta $0700,y
f17_1:
 lda $a100,x
 sta $0720,y
f17_2:
 lda $a200,x
 sta $0740,y
f17_3:
 lda $a300,x
 sta $0760,y
f17_4:
 lda $a400,x
 sta $0780,y
f17_5:
 lda $a500,x
 sta $07a0,y
f17_6:
 lda $a600,x
 sta $07c0,y
f17_7:
 lda $a700,x
 sta $07e0,y
f17_8:
 lda $a800,x
 sta $0300,y
f17_9:
 lda $a900,x
 sta $0320,y
f17_10:
 lda $aa00,x
 sta $0340,y
f17_11:
 lda $ab00,x
 sta $0360,y
f17_12:
 lda $ac00,x
 sta $0380,y
f17_13:
 lda $ad00,x
 sta $03a0,y
f17_14:
 lda $ae00,x
 sta $03c0,y
f17_15:
 lda $af00,x
 sta $04a0,y
f17_16:
 lda $b000,x
 sta $04c0,y
 rts
f18_0:
 lda $a000,x
 sta $0700,y
f18_1:
 lda $a100,x
 sta $0720,y
f18_2:
 lda $a200,x
 sta $0740,y
f18_3:
 lda $a300,x
 sta $0760,y
f18_4:
 lda $a400,x
 sta $0780,y
f18_5:
 lda $a500,x
 sta $07a0,y
f18_6:
 lda $a600,x
 sta $07c0,y
f18_7:
 lda $a700,x
 sta $07e0,y
f18_8:
 lda $a800,x
 sta $0300,y
f18_9:
 lda $a900,x
 sta $0320,y
f18_10:
 lda $aa00,x
 sta $0340,y
f18_11:
 lda $ab00,x
 sta $0360,y
f18_12:
 lda $ac00,x
 sta $0380,y
f18_13:
 lda $ad00,x
 sta $03a0,y
f18_14:
 lda $ae00,x
 sta $03c0,y
f18_15:
 lda $af00,x
 sta $04a0,y
f18_16:
 lda $b000,x
 sta $04c0,y
f18_17:
 lda $b100,x
 sta $04e0,y
 rts
triIndex:
 .byte 0,0,1,3,6,10,15,21,28,36,45,55,66,78,91,105,120,136,153
fillJumpLo:
 .byte <f1_0,<f2_0,<f2_1,<f3_0,<f3_1,<f3_2,<f4_0,<f4_1,<f4_2,<f4_3,<f5_0,<f5_1,<f5_2,<f5_3,<f5_4,<f6_0
 .byte <f6_1,<f6_2,<f6_3,<f6_4,<f6_5,<f7_0,<f7_1,<f7_2,<f7_3,<f7_4,<f7_5,<f7_6,<f8_0,<f8_1,<f8_2,<f8_3
 .byte <f8_4,<f8_5,<f8_6,<f8_7,<f9_0,<f9_1,<f9_2,<f9_3,<f9_4,<f9_5,<f9_6,<f9_7,<f9_8,<f10_0,<f10_1,<f10_2
 .byte <f10_3,<f10_4,<f10_5,<f10_6,<f10_7,<f10_8,<f10_9,<f11_0,<f11_1,<f11_2,<f11_3,<f11_4,<f11_5,<f11_6,<f11_7,<f11_8
 .byte <f11_9,<f11_10,<f12_0,<f12_1,<f12_2,<f12_3,<f12_4,<f12_5,<f12_6,<f12_7,<f12_8,<f12_9,<f12_10,<f12_11,<f13_0,<f13_1
 .byte <f13_2,<f13_3,<f13_4,<f13_5,<f13_6,<f13_7,<f13_8,<f13_9,<f13_10,<f13_11,<f13_12,<f14_0,<f14_1,<f14_2,<f14_3,<f14_4
 .byte <f14_5,<f14_6,<f14_7,<f14_8,<f14_9,<f14_10,<f14_11,<f14_12,<f14_13,<f15_0,<f15_1,<f15_2,<f15_3,<f15_4,<f15_5,<f15_6
 .byte <f15_7,<f15_8,<f15_9,<f15_10,<f15_11,<f15_12,<f15_13,<f15_14,<f16_0,<f16_1,<f16_2,<f16_3,<f16_4,<f16_5,<f16_6,<f16_7
 .byte <f16_8,<f16_9,<f16_10,<f16_11,<f16_12,<f16_13,<f16_14,<f16_15,<f17_0,<f17_1,<f17_2,<f17_3,<f17_4,<f17_5,<f17_6,<f17_7
 .byte <f17_8,<f17_9,<f17_10,<f17_11,<f17_12,<f17_13,<f17_14,<f17_15,<f17_16,<f18_0,<f18_1,<f18_2,<f18_3,<f18_4,<f18_5,<f18_6
 .byte <f18_7,<f18_8,<f18_9,<f18_10,<f18_11,<f18_12,<f18_13,<f18_14,<f18_15,<f18_16,<f18_17
fillJumpHi:
 .byte >f1_0,>f2_0,>f2_1,>f3_0,>f3_1,>f3_2,>f4_0,>f4_1,>f4_2,>f4_3,>f5_0,>f5_1,>f5_2,>f5_3,>f5_4,>f6_0
 .byte >f6_1,>f6_2,>f6_3,>f6_4,>f6_5,>f7_0,>f7_1,>f7_2,>f7_3,>f7_4,>f7_5,>f7_6,>f8_0,>f8_1,>f8_2,>f8_3
 .byte >f8_4,>f8_5,>f8_6,>f8_7,>f9_0,>f9_1,>f9_2,>f9_3,>f9_4,>f9_5,>f9_6,>f9_7,>f9_8,>f10_0,>f10_1,>f10_2
 .byte >f10_3,>f10_4,>f10_5,>f10_6,>f10_7,>f10_8,>f10_9,>f11_0,>f11_1,>f11_2,>f11_3,>f11_4,>f11_5,>f11_6,>f11_7,>f11_8
 .byte >f11_9,>f11_10,>f12_0,>f12_1,>f12_2,>f12_3,>f12_4,>f12_5,>f12_6,>f12_7,>f12_8,>f12_9,>f12_10,>f12_11,>f13_0,>f13_1
 .byte >f13_2,>f13_3,>f13_4,>f13_5,>f13_6,>f13_7,>f13_8,>f13_9,>f13_10,>f13_11,>f13_12,>f14_0,>f14_1,>f14_2,>f14_3,>f14_4
 .byte >f14_5,>f14_6,>f14_7,>f14_8,>f14_9,>f14_10,>f14_11,>f14_12,>f14_13,>f15_0,>f15_1,>f15_2,>f15_3,>f15_4,>f15_5,>f15_6
 .byte >f15_7,>f15_8,>f15_9,>f15_10,>f15_11,>f15_12,>f15_13,>f15_14,>f16_0,>f16_1,>f16_2,>f16_3,>f16_4,>f16_5,>f16_6,>f16_7
 .byte >f16_8,>f16_9,>f16_10,>f16_11,>f16_12,>f16_13,>f16_14,>f16_15,>f17_0,>f17_1,>f17_2,>f17_3,>f17_4,>f17_5,>f17_6,>f17_7
 .byte >f17_8,>f17_9,>f17_10,>f17_11,>f17_12,>f17_13,>f17_14,>f17_15,>f17_16,>f18_0,>f18_1,>f18_2,>f18_3,>f18_4,>f18_5,>f18_6
 .byte >f18_7,>f18_8,>f18_9,>f18_10,>f18_11,>f18_12,>f18_13,>f18_14,>f18_15,>f18_16,>f18_17
corrLo:
.repeat 32,R
 .if R<16
 .byte <(artCorrection+R*64)
 .else
 .byte <(artCorrection+(31-R)*64)
 .endif
.endrepeat
corrHi:
.repeat 32,R
 .if R<16
 .byte >(artCorrection+R*64)
 .else
 .byte >(artCorrection+(31-R)*64)
 .endif
.endrepeat
.include "tables.inc"
