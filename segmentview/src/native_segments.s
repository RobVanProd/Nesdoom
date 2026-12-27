; V34 bounded physical source SEG / portal replacement renderer.
; Native 2A03 actual subcell camera, geometry-only conservative per-cell
; angular candidate bounds, projected line-local U/depth, real source
; front-to-back portal clipping, shared source material strip tables.
; Replaces old render AND expand; no original view cache read in this
; renderer. Bounded first-gate source cells. Original gameplay separate.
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
; Renderer-private formerly ray-cache/display scratch; no actors,
; pickups, OAM or persistent world state overwritten.
listPtr=$20
listBank=$22
listN=$23
relYaw=$24
subX=$25
subY=$26
yawL=$27
yawH=$28
startSec=$29
idxLo=$2a
ptr=$2b
dPtr=$2d
nLo=$2f
nHi=$30
tLo=$31
tHi=$32
beginCol=$33
endCol=$34
curCol=$35
dbank=$36
relL=$37
relH=$38
negative=$39
hitL=$3a
hitH=$3b
depthCode=$3c
texU=$3d
scratch=$3e
scratch2=$3f
clipLo=$0400
clipHi=$0420
curSec=$0440
rec=$0460
spanLo=$0480
spanHi=$0481
oldLo=$0482
oldHi=$0483
topV=$0484
botV=$0485
cls=$0486
prof=$0487
remaining=$0488
jump=$0489
normalCode=$048b
radialCode=$048c
lastClipLo=$048d
lastClipHi=$048e
heightArg=$048f
groupSucceeded=$0495
nativeAccepted=$0490
nativeCandidates=$0491
nativePortal=$0492
nativeUnsupported=$0493
nativeFinished=$0494
debugLineLo=$0495
lastFX=$0496
lastFY=$0497
closedCount=$0498
recBank=$0499
recBaseLo=$049a
recBaseHi=$049b
localCell=$049c
recIdx=$049d
fastDepthBand=$049e
fastGroups=$049f
; actual native selector data: rows0..7 $0700, rows8..14 $0300,
; rows15..17 original display bottom buffers $04a0,$04c0,$04e0.
; Fixed low bank is the replacement code. High bank switches data.
.proc draw
 ; Exact real pose reuse, never coarse cell/phase reuse.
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
 sta closedCount
 sta fastGroups
 sta nativeAccepted
 sta nativeCandidates
 sta nativePortal
 sta nativeUnsupported
 sta cacheHits
 sta cachedRays
 sta fallbackRays
 sta viewReuse
 lda #32
 sta dirtyCount
 sta rays
 lda px
 sta lastViewX
 lda py
 sta lastViewY
 lda yaw
 sta lastViewYaw
 lda doors
 sta lastViewDoors
 ; Geometry proof region 24 original world cells. Out of scope is
 ; explicitly flagged, rendered as plane fallback, not a full map.
 lda px
 sec
 sbc #71
 cmp #6
 bcc :+
 jmp unsupported
:
 sta idxLo
 lda py
 sec
 sbc #13
 cmp #4
 bcc :+
 jmp unsupported
:
 asl a
 sta scratch
 asl a
 clc
 adc scratch
 adc idxLo
 sta idxLo ; local cell id 0..23
 sta localCell
 lda px
 cmp #73
 bcc @sec3
 bne @sec0
 lda fx
 bmi @sec0
 lda #4
 bne @start
@sec3: lda #3
 bne @start
@sec0: lda #0
@start:
 sta startSec
 ldx #31
@init:
 lda startSec
 sta curSec,x
 lda #0
 sta clipLo,x
 sta rayMeta,x
 sta fastFlag,x
 lda #18
 sta clipHi,x
 dex
 bpl @init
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
 lda yaw
 asl a
 sta yawL
 lda #0
 rol a
 sta yawH
 lda yaw
 and #15
 asl a
 sta relYaw
 ; 384 geometry list pointers: local cell*16 + coarse yaw bucket.
 lda idxLo
 lsr a
 lsr a
 lsr a
 lsr a
 sta scratch
 lda idxLo
 asl a
 asl a
 asl a
 asl a
 sta idxLo
 lda yaw
 lsr a
 lsr a
 lsr a
 lsr a
 ora idxLo
 tay
 lda #CONSTBANK | $80
 sta $5115
 ldx localCell
 lda $a800,x
 sta recBank
 lda $a820,x
 sta recBaseLo
 lda $a840,x
 sta recBaseHi
 lda #0
 sta ptr
 lda scratch
 clc
 adc #$a0
 sta ptr+1
 lda (ptr),y
 sta listBank
 inc ptr+1
 inc ptr+1
 lda (ptr),y
 sta listPtr
 inc ptr+1
 inc ptr+1
 lda (ptr),y
 sta listPtr+1
 inc ptr+1
 inc ptr+1
 lda (ptr),y
 sta listN
 bne :+
 jmp @finish
:
@record:
 lda listBank
 ora #$80
 sta $5115
 ; Geometry list entries are only [local physical SEG record, angular
 ; min, angular max]. Cull at current exact yaw before record copy.
 ldy #0
 lda (listPtr),y
 sta recIdx
 iny
 lda (listPtr),y
 sec
 sbc relYaw
 eor #$80
 tax
 lda startColLUT,x
 sta beginCol
 ldy #2
 lda (listPtr),y
 sec
 sbc relYaw
 eor #$80
 tax
 lda endColLUT,x
 sta endCol
 cmp beginCol
 bcc @skiprec
 beq @skiprec
 ; Resolve factored one physical transform record in this world cell.
 lda recIdx
 lsr a
 lsr a
 lsr a
 sta scratch
 lda recIdx
 asl a
 asl a
 asl a
 asl a
 asl a
 clc
 adc recBaseLo
 sta ptr
 lda recBaseHi
 adc scratch
 sta ptr+1
 lda recBank
 ora #$80
 sta $5115
 ldy #0
 lda (ptr),y
 sta rec
 ; Skip before copying the rest if no still-open ray can enter
 ; this source-facing sector in the projected angular envelope.
 ldx beginCol
@try:
 lda curSec,x
 cmp rec
 bne :+
 lda clipLo,x
 cmp clipHi,x
 bcc @copystart
:
 inx
 cpx endCol
 bcc @try
@skiprec:
 jmp @nextrecord
@copystart:
 ldy #28
@copy:
 lda (ptr),y
 sta rec,y
 dey
 bne @copy
 inc nativeCandidates
 jsr transform
 bcc @nextrecord
 ; D bank and local distance page. 16 distance tables / 8 KiB.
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
 jsr clipGroup
 bcs :+
 jmp @nextrecord
:
 jsr tryOpaqueGroup
 bcc :+
 lda closedCount
 cmp #32
 bne @groupdone
 jmp @finish
@groupdone:
 jmp @nextrecord
:
 jsr tryTransparentGroup
 bcc :+
 jmp @nextrecord
:
 lda beginCol
 sta curCol
@column:
 ldx curCol
 lda curSec,x
 cmp rec
 bne @nextcol
 lda clipLo,x
 cmp clipHi,x
 bcs @nextcol
 jsr project
 bcc @nextcol
 inc nativeAccepted
 jsr portal
 lda closedCount
 cmp #32
 bne :+
 jmp @finish
:
@nextcol:
 inc curCol
 lda curCol
 cmp endCol
 bcc @column
@nextrecord:
 clc
 lda listPtr
 adc #3
 sta listPtr
 bcc :+
 inc listPtr+1
:
 dec listN
 beq @finish
 jmp @record
@finish:
 lda closedCount
 cmp #32
 bne :+
 sta nativeFinished
 rts
:
 ; Any residual unclipped region is source-sector plane, as in the
 ; scalar oracle. A missing segment remains visible as a geometry
 ; error, not silently drawn from the previous renderer.
 lda #0
 sta nativeFinished
 sta curCol
@remain:
 ldx curCol
 lda clipLo,x
 cmp clipHi,x
 bcs @closed
 sta spanLo
 lda clipHi,x
 cmp #9
 bcc :+
 lda #9
: sta spanHi
 lda spanLo
 cmp spanHi
 bcs :+
 ldy curSec,x
 lda ceilClass,y
 jsr fillPlane
:
 ldx curCol
 lda clipLo,x
 cmp #9
 bcs :+
 lda #9
: sta spanLo
 lda clipHi,x
 sta spanHi
 lda spanLo
 cmp spanHi
 bcs @resume
 ldy curSec,x
 lda floorClass,y
 jsr fillFloor
 jmp @resume
@closed: inc nativeFinished
@resume:
 inc curCol
 lda curCol
 cmp #32
 bcc @remain
 rts
.endproc

; Outside the bounded geometry list use a clearly unqualified source
; plane-only fallback. World/game state remains original; no sampled
; image or old view cache substitution.
.proc unsupported
 inc nativeUnsupported
 ldx #31
 lda #0
: sta curSec,x
 sta clipLo,x
 sta rayMeta,x
 sta fastFlag,x
 lda #18
 sta clipHi,x
 lda #0
 dex
 bpl :-
 lda #0
 sta curCol
@col:
 lda #0
 sta spanLo
 lda #9
 sta spanHi
 lda ceilClass
 jsr fillPlane
 lda #9
 sta spanLo
 lda #18
 sta spanHi
 lda floorClass
 jsr fillFloor
 inc curCol
 lda curCol
 cmp #32
 bcc @col
 rts
.endproc

; Conservative angular envelope is only broad phase. Shrink its
; first/last ray to real finite source hit and current open sector.
; Any interior ray still gets normal independent scalar/group checks.
.proc clipGroup
@first:
 ldx beginCol
 cpx endCol
 bcs @fail
 lda curSec,x
 cmp rec
 bne @skip
 lda clipLo,x
 cmp clipHi,x
 bcs @skip
 stx curCol
 jsr project
 bcs @last
@skip:
 inc beginCol
 jmp @first
@last:
 lda endCol
 sec
 sbc #1
 tax
 cpx beginCol
 bcc @fail
 lda curSec,x
 cmp rec
 bne @trim
 lda clipLo,x
 cmp clipHi,x
 bcs @trim
 stx curCol
 jsr project
 bcs @pass
@trim:
 dec endCol
 jmp @last
@pass:
 sec
 rts
@fail:
 clc
 rts
.endproc

; Source open portal with no visible surface/plane in the entire
; currently clipped interval. Check real finite endpoints and
; conservative projected height bounds. Only advance source sector.
; This avoids repeated world U and material work on invisible portal
; traversals, without hiding visible geometry.
.proc tryTransparentGroup
 lda endCol
 sec
 sbc beginCol
 cmp #4
 bcs :+
 clc
 rts
:
 lda rec+1
 cmp #255
 bne :+
 clc
 rts
:
 lda rec+7
 beq @ordinary
 and doors
 bne :+
 clc
 rts
: lda rec+6
 jmp @nxt
@ordinary:
 lda rec+5
 cmp rec+4
 bne @nxt
 clc
 rts
@nxt:
 sta botV ; next physical ceiling height index
 lda beginCol
 sta curCol
 jsr project
 bcs :+
 clc
 rts
:
 lda depthCode
 sta lastClipLo
 lda endCol
 sec
 sbc #1
 sta curCol
 jsr project
 bcs :+
 clc
 rts
:
 lda depthCode
 cmp lastClipLo
 bcs :+
 ldx lastClipLo
 sta lastClipLo
 txa
:
 cmp #63
 bcs :+
 clc
 adc #1
:
 sta lastClipHi
 lda lastClipLo
 beq :+
 dec lastClipLo
:
 lda rec+26
 and doors
 beq :+
 lda rec+27
 jmp :++
: lda rec+3
: sta normalCode ; this record no longer needs original normal code
 lda #0
 sta topV
 lda #18
 sta oldHi
 ; Worst source top/bottom on conservative endpoint depth range.
 lda lastClipLo
 sta depthCode
 jsr @bounds
 lda lastClipHi
 sta depthCode
 jsr @bounds
 ldx beginCol
@check:
 lda curSec,x
 cmp rec
 bne @fail
 lda clipLo,x
 cmp clipHi,x
 bcs @fail
 cmp topV
 bcc @fail
 lda clipHi,x
 cmp oldHi
 bcc :+
 beq :+
 jmp @fail
:
 inx
 cpx endCol
 bcc @check
 ldx beginCol
@advance:
 lda rec+1
 sta curSec,x
 inc nativeAccepted
 inc nativePortal
 inx
 cpx endCol
 bcc @advance
 inc fastGroups
 sec
 rts
@fail:
 clc
 rts
@bounds:
 lda normalCode
 jsr projectedHeight
 cmp topV
 bcc :+
 sta topV
: lda botV
 jsr projectedHeight
 cmp topV
 bcc :+
 sta topV
: lda rec+2
 jsr projectedHeight
 cmp oldHi
 bcs :+
 sta oldHi
: lda rec+4
 jsr projectedHeight
 cmp oldHi
 bcs :+
 sta oldHi
: rts
.endproc

; Full source opaque wall group. Both extreme screen rays must hit
; the same finite source SEG, every covered ray has the whole unclipped
; 18-row aperture, and worst endpoint depth has full wall heights.
; Per-column depth band is computed from the actual projected range.
; World U still varies at each actual half-angle/actual subcell position.
; Physical proof region, not per-view art. Mixed portals use scalar.
.proc tryOpaqueGroup
 lda #0
 sta groupSucceeded
 lda endCol
 sec
 sbc beginCol
 cmp #4
 bcs :+
 clc
 rts
:
 lda rec+1
 cmp #255
 beq @solid
 lda rec+7
 beq :+
 and doors
 beq @solid
 clc
 rts
:
 lda rec+5
 cmp rec+4
 beq @solid
 clc
 rts
@solid:
 ldx beginCol
@check:
 lda curSec,x
 cmp rec
 bne @fail0
 lda clipLo,x
 bne @fail0
 lda clipHi,x
 cmp #18
 bne @fail0
 inx
 cpx endCol
 bcc @check
 lda beginCol
 sta curCol
 jsr project
 bcc @fail0
 lda depthCode
 sta lastClipLo
 lda endCol
 sec
 sbc #1
 sta curCol
 jsr project
 bcc @fail0
 lda depthCode
 cmp lastClipLo
 bcs :+
 lda lastClipLo
:
 ; Conservative +1 depth code prevents endpoint rounding from
 ; opening a ceiling/floor row.
 cmp #63
 bcs :+
 clc
 adc #1
:
 sta depthCode
 lda rec+26
 and doors
 beq :+
 lda rec+27
 jmp :++
: lda rec+3
: jsr projectedHeight
 cmp #0
 bne @fail0
 lda rec+2
 jsr projectedHeight
 cmp #18
 beq @go
@fail0:
 clc
 rts
@go:
 lda rec+8
 sta cls
 tax
 lda phaseLo,x
 sta scratch
 lda phaseHi,x
 sta scratch2
 lda yawL
 sec
 sbc rec+14
 sta relL ; signed low byte valid in full proved angular interval
 lda tLo
 clc
 adc rec+22
 sta texU
 lda cls
 clc
 adc #ARTBASE | $80
 sta fastDepthBand ; source material bank, unchanged across group
 lda dbank
 sta $5115
 ldx beginCol
@uv:
 stx curCol
 lda rayHalf,x
 clc
 adc relL
 bmi @neg
 tay
 lda (dPtr),y
 clc
 adc texU
 jmp @phase
@neg:
 eor #$ff
 clc
 adc #1
 tay
 lda texU
 sec
 sbc (dPtr),y
@phase:
 sta hitL
 inc dPtr+1
 lda (dPtr),y
 sta radialCode
 dec dPtr+1
 ; Correct radial source range to actual forward perspective depth.
 txa
 cmp #16
 bcc :+
 eor #31
: sta relH
 and #3
 asl a
 asl a
 asl a
 asl a
 asl a
 asl a
 sta ptr
 lda relH
 lsr a
 lsr a
 clc
 adc #>depthCorrection
 sta ptr+1
 ldy radialCode
 lda (ptr),y
 tay
 lda artDepth,y
 sta prof
 ldy hitL
 lda (scratch),y
 ora prof
 ldx curCol
 sta fastProfile,x
 lda fastDepthBand
 sta fastClass,x
 lda #1
 sta fastFlag,x
 lda #18
 sta clipLo,x
 inc closedCount
 inc nativeAccepted
 inx
 cpx endCol
 bcc @uv
 lda fastDepthBand
 sta $5115
 ldx beginCol
@bottom:
 ldy fastProfile,x
 lda $af00,y
 sta $04a0,x
 lda $b000,y
 sta $04c0,x
 lda $b100,y
 sta $04e0,x
 inx
 cpx endCol
 bcc @bottom
 inc fastGroups
 inc groupSucceeded
 sec
 rts
.endproc

; Factorized world line-local actual coordinate from center transform
; constants plus signed source-world subcell displacement. No phase
; view selection. Orientations use actual physical SEG tangent.
.proc transform
 lda rec+16
 sta nLo
 lda rec+17
 sta nHi
 lda rec+18
 sta tLo
 lda rec+19
 sta tHi
 lda #CONSTBANK | $80
 sta $5115
 ldx rec+13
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
 lda nHi
 bmi @invalid
 ora nLo
 beq @invalid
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
 jmp @result
@mid1:
 lda nLo
 lsr a
 lsr a
 clc
 adc #128
 jmp @result
@near:
 lda nLo
 lsr a
 jmp @result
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
 sta scratch2
 lda scratch
 lsr a
 lsr a
 lsr a
 lsr a
 clc
 adc scratch2
 clc
 adc #224
 bcc @result
@max:
 lda #255
@result:
 ; Zero normal distance quantization would produce no projection.
 ; Clamp nearest positive physical distance to source 2u table.
 bne :+
 lda #1
: sta normalCode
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
 sta scratch
 clc
 adc tLo
 sta tLo
 lda tHi
 ldx scratch
 bpl :+
 adc #$ff
 jmp :++
: adc #0
: sta tHi
 rts
.endproc

; One real projected physical section at current screen column.
; Factored distance/angle coefficient LUT, not screen view cache.
.proc project
 ldx curCol
 lda rayHalf,x
 sta scratch
 clc
 adc yawL
 sta relL
 lda yawH
 ldx scratch
 bpl :+
 adc #$ff
 jmp :++
: adc #0
: sta relH
 lda relL
 sec
 sbc rec+14
 sta relL
 lda relH
 sbc rec+15
 and #1
 sta relH
 lda #0
 sta negative
 lda relH
 beq @plus
 lda relL
 bmi :+
 jmp @invalid
: eor #$ff
 clc
 adc #1
 inc negative
 jmp @mag
@plus:
 lda relL
@mag:
 cmp #128
 bcc :+
 jmp @invalid
: tay
 lda dbank
 sta $5115
 lda (dPtr),y
 sta hitL
 tya
 ora #$80
 tay
 lda (dPtr),y
 sta hitH
 tya
 and #$7f
 tay
 inc dPtr+1
 lda (dPtr),y
 sta radialCode
 dec dPtr+1
 lda negative
 beq @add
 lda tLo
 sec
 sbc hitL
 sta hitL
 lda tHi
 sbc hitH
 sta hitH
 jmp @finite
@add:
 lda tLo
 clc
 adc hitL
 sta hitL
 lda tHi
 adc hitH
 sta hitH
@finite:
 bmi @invalid
 cmp rec+21
 bcc @good
 bne @invalid
 lda hitL
 cmp rec+20
 bcc @good
 bne @invalid
@good:
 lda hitL
 clc
 adc rec+22
 sta texU
 ; Correct radial range to camera forward depth at actual column.
 lda curCol
 cmp #16
 bcc :+
 eor #31
: sta scratch
 and #3
 asl a
 asl a
 asl a
 asl a
 asl a
 asl a
 sta ptr
 lda scratch
 lsr a
 lsr a
 clc
 adc #>depthCorrection
 sta ptr+1
 ldy radialCode
 lda (ptr),y
 sta depthCode
 sec
 rts
@invalid:
 clc
 rts
.endproc
; A = source height index. Real depth code mapped to projected row
; boundary from the physical eye height. 64 entries per height.
.proc projectedHeight
 sta heightArg
 and #3
 asl a
 asl a
 asl a
 asl a
 asl a
 asl a
 sta ptr
 lda heightArg
 lsr a
 lsr a
 clc
 adc #>heightProjection
 sta ptr+1
 ldy depthCode
 lda (ptr),y
 rts
.endproc
; Clamp A to current open row interval [oldLo,oldHi].
.proc clamp
 cmp oldLo
 bcs :+
 lda oldLo
 rts
: cmp oldHi
 bcc :+
 lda oldHi
: rts
.endproc

; Native front-to-back source vertical portal clipping.
.proc portal
 ldx curCol
 lda clipLo,x
 sta oldLo
 lda clipHi,x
 sta oldHi
 lda rec+26 ; own dynamic door bit
 and doors
 beq :+
 lda rec+27
 jmp :++
: lda rec+3
: jsr projectedHeight
 jsr clamp
 sta topV
 lda rec+2
 jsr projectedHeight
 jsr clamp
 cmp topV
 bcs :+
 lda topV
: sta botV
 ; If one actual physical solid face covers the whole view column,
 ; publish its true material strip directly; do not write the same
 ; 15 upper selector bytes twice through CPU RAM.
 lda oldLo
 bne @compose
 lda oldHi
 cmp #18
 bne @compose
 lda topV
 bne @compose
 lda botV
 cmp #18
 bne @compose
 lda rec+1
 cmp #255
 beq @fast
 lda rec+7
 beq :+
 and doors
 beq @fast
 jmp @compose
: lda rec+5
 cmp rec+4
 bne @compose
@fast:
 lda rec+8
 jsr fastWall
 ldx curCol
 lda #18
 sta clipLo,x
 inc closedCount
 rts
@compose:
 ; Source ceiling before front wall/portal and source floor below.
 lda oldLo
 sta spanLo
 lda topV
 sta spanHi
 lda rec+12
 jsr fillPlane
 lda botV
 sta spanLo
 lda oldHi
 sta spanHi
 lda rec+11
 jsr fillFloor
 ldx curCol
 lda topV
 sta clipLo,x
 sta oldLo
 lda botV
 sta clipHi,x
 sta oldHi
 cmp oldLo
 bne :+
 inc closedCount
 rts
: lda rec+1
 cmp #255
 beq @solid
 lda rec+7
 beq @notDoor
 and doors
 beq @solid
 lda rec+6
 jmp @upper
@notDoor:
 lda rec+5
 cmp rec+4
 beq @solid
@upper:
 jsr projectedHeight
 jsr clamp
 sta topV
 lda rec+4
 jsr projectedHeight
 jsr clamp
 cmp topV
 bcs :+
 lda topV
: sta botV
 ; Physical upper and lower portal faces. Leave the opening and
 ; advance source sector for this actual ray.
 lda oldLo
 sta spanLo
 lda topV
 sta spanHi
 lda rec+9
 jsr fillWall
 lda botV
 sta spanLo
 lda oldHi
 sta spanHi
 lda rec+10
 jsr fillWall
 ldx curCol
 lda topV
 sta clipLo,x
 lda botV
 sta clipHi,x
 lda rec+1
 sta curSec,x
 inc nativePortal
 lda topV
 cmp botV
 bne :+
 inc closedCount
: rts
@solid:
 lda oldLo
 sta spanLo
 lda oldHi
 sta spanHi
 lda rec+8
 jsr fillWall
 ldx curCol
 lda clipHi,x
 sta clipLo,x
 inc closedCount
@done:
 rts
.endproc

; A = actual original physical material selector class. Whole scene
; RGB uses the existing native CHR codebook; source U/depth picks wall
; strip only. No arbitrary prerecorded camera-image data.
 .proc wallProfile
 sta cls
 ldx cls
 lda texU
 and artMask,x
 ldy artShift,x
 bmi @left
 beq @phase
@shift:
 lsr a
 dey
 bne @shift
 jmp @phase
@left:
 asl a
@phase:
 ldx depthCode
 ora artDepth,x
 sta prof
 rts
.endproc
.proc fastWall
 jsr wallProfile
 ldy curCol
 lda cls
 clc
 adc #ARTBASE | $80
 sta fastClass,y
 sta $5115
 lda prof
 sta fastProfile,y
 tax
 lda #1
 sta fastFlag,y
 ; Last 3 rows keep original floor/HUD-compatible storage.
 lda $af00,x
 sta $04a0,y
 lda $b000,x
 sta $04c0,y
 lda $b100,x
 sta $04e0,y
 rts
.endproc
.proc fillWall
 pha
 lda spanHi
 sec
 sbc spanLo
 beq @none
 bcc @none
 pla
 jsr wallProfile
 jmp fillActual
@none:
 pla
 rts
.endproc

.proc fillFloor
 sta cls
 lda spanHi
 cmp spanLo
 bcc @none
 beq @none
 ldx curCol
 lda spanLo
 cmp #17
 bcs @r17
 lda spanHi
 cmp #17
 bcc @r17
 lda rayMeta,x
 ora #$10
 sta rayMeta,x
@r17:
 lda spanHi
 cmp #18
 bcc @fill
 lda spanLo
 cmp #18
 bcs @fill
 lda rayMeta,x
 ora #$20
 sta rayMeta,x
@fill:
 lda cls
 jmp fillPlane
@none:rts
.endproc
.proc fillPlane
 sta cls
 lda spanHi
 sec
 sbc spanLo
 beq @none
 bcc @none
 lda #0
 sta prof
 jmp fillActual
@none:rts
.endproc
.proc fillActual
 lda spanHi
 sec
 sbc spanLo
 sta remaining
 lda cls
 clc
 adc #ARTBASE | $80
 sta $5115
 ldx spanLo
 lda fillJumpLo,x
 sta jump
 lda fillJumpHi,x
 sta jump+1
 ldx prof
 ldy curCol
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
.include "tables.inc"
