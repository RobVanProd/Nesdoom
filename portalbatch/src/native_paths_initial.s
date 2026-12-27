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
 inx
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
 tay
@copy:
 lda (ptr),y
 sta programRAM-1,y
 dey
 bne @copy
 lda #0
 sta spanLo
 sta runCursor
@run:
 ldx runCursor
 lda programRAM,x
 sta spanHi
 inx
 lda programRAM,x
 inx
 stx runCursor
 cmp #128
 bcc @wall
 and #127
 cmp #NPLANE
 bcc :+
 lda #0
: jsr planeGroup
 jmp @next
@wall:
 jsr wallGroup
@next:
 lda spanHi
 sta spanLo
 dec runLeft
 bne @run
 rts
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
 lda groupStart
 sta curCol
@each:
 ldy curCol
 ldx fastProfile,y
 jsr fillInterval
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
 jsr transform
 bcs :+
 ; Explicit invalid topology anchor/physical line marker. Native visual
 ; error visible and evaluated; not silently old art fallback.
 inc nativeUnsupported
:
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
 lda nHi
 bmi @invalid
 sec
 rts
@invalid:
 clc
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
; Native fixed span row-copy. Only program's actual visible rows are
; composed, not every visited portal. Long opaque strips publish
; directly from material bank during actual PPU upload.
.proc fillInterval
 lda spanHi
 sec
 sbc spanLo
 sta remaining
 stx prof
 ldx spanLo
 lda fillJumpLo,x
 sta jump
 lda fillJumpHi,x
 sta jump+1
 ldx prof
 jmp (jump)
.endproc
.macro ROW R,ADDR
.ident(.sprintf("fill%d",R)):
 lda $a000+R*256,x
 sta ADDR,y
 dec remaining
 bne :+
 rts
:
.endmacro
.repeat 8,R
 ROW R,$0700+32*R
.endrepeat
.repeat 7,R
 ROW R+8,$0300+32*R
.endrepeat
.repeat 3,R
 ROW R+15,$04a0+32*R
.endrepeat
 rts
fillJumpLo:
.repeat 18,R
 .byte <.ident(.sprintf("fill%d",R))
.endrepeat
fillJumpHi:
.repeat 18,R
 .byte >.ident(.sprintf("fill%d",R))
.endrepeat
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
