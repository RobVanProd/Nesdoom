; V36 hardware-first shared complete native columns.
; Stock MMC5, no frame atlas. Source geometry path program chosen at
; disclosed 8-unit anchor, exact native yaw, door state; visible rows
; selected by world-conditioned direct recipe. Actual line transforms use the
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
 ; Persistent native full-column IDs and exact dirty detection. Upper
; source strip is never materialized in CPU RAM, only direct upload.
raySpan=$0540
stepKey=$0580
prevShape=$05a0
prevHigh=$05c0
dirtyFlag=$a0 ; overwrites processed geometric refs after grouping
cacheNlo=$0400
cacheNhi=$0431
cacheTan=$0462
localCell=$0640
cellRecBank=$0641
cellRecLo=$0642
cellRecHi=$0643
groupStart=$0644
groupEnd=$0645
curCol=$0646
currentFace=$0647
recipeBank=$0648
minD=$0649
maxD=$064a
phaseShift=$064b
recordCount=$064c
floorMask=$064d
relativeIndex=$064e
normalLogV=$064f
currentIDLo=$0650
currentIDHi=$0651
lastBottomBank=$0652
profileCode=$0653
primaryPhase=$0654
nativeCandidates=$0655
nativeAccepted=$0656
nativeClamps=$0657
nativeFinished=$0658
facePrepared=$0659
angleTag=$065a
radialLogV=$065b
rayCacheHits=$065c
rayCacheMisses=$065d
rayCacheIndex=$0660
cacheIDLo=$0300
cacheIDHi=$0380
cacheTagBand=$0700
cacheRadialLog=$0780
translationValid=$0684
cacheIndex=$065e
cacheBand=$065f
nativeUnsupported=$0493
lastFX=$0496
lastFY=$0497
mapLoPtr=$31
mapHiPtr=$3d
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
 lda #0
 sta translationValid
 lda px
 cmp lastViewX
 bne @invalidate
 lda py
 cmp lastViewY
 bne @invalidate
 lda fx
 cmp lastFX
 bne @invalidate
 lda fy
 cmp lastFY
 bne @invalidate
 lda doors
 cmp lastViewDoors
 beq @keep
@invalidate:
 lda #255
 ldx #127
@clearRays:
 sta cacheIDHi,x
 dex
 bpl @clearRays
 lda #255
 ldx #NFACE-1
@clearCache:
 sta cacheNhi,x
 dex
 bpl @clearCache
@keep:
 lda fx
 sta lastFX
 lda fy
 sta lastFY
 lda #0
 sta nativeAccepted
 sta nativeCandidates
 sta nativeUnsupported
 sta nativeFinished
 sta cacheHits
 sta fallbackRays
 sta nativeClamps
 sta rayCacheHits
 sta rayCacheMisses
 sta dirtyCount
 sta viewReuse
 lda #32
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
 ; RLE select all 32 actual source physical recipe addresses.
 ; No runtime portal-list intersections or material view samples.
 lda #255
 sta lastHalf
 ldx #0
@decode:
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
 ; Exact complete-column cache. Same actual world xyz/door AND
 ; same absolute physical half-angle AND same forward art-depth
 ; band means the complete native selected column ID is identical.
 ; Cache stores only live computed IDs, radial log and angular tag;
 ; no source image/table or screen coordinate is stored. 512B RAM.
 lda angleH
 lsr a
 lda #0
 ror a
 sta angleTag ; high half-turn bit -> bit7
 lda angleL
 and #$80
 lsr a
 ora angleTag
 sta angleTag ; actual high2 absolute half-angle bits
 lda angleL
 and #$7f
 tay
 sty cacheIndex
 lda cacheIDHi,y
 cmp #255
 beq @miss
 lda cacheTagBand,y
 and #$c0
 cmp angleTag
 bne @miss
 lda cacheRadialLog,y
 clc
 adc rayCosLog,x
 tay
 lda logDepth,y
 lsr a
 lsr a
 lsr a
 lsr a
 sta cacheBand
 ldy cacheIndex
 lda cacheTagBand,y
 and #15
 cmp cacheBand
 bne @miss
 ; Exact complete native column hit; no recipe/bank/profile lookup.
 lda cacheIDLo,y
 sta currentIDLo
 lda cacheIDHi,y
 sta currentIDHi
 lda cacheTagBand,y
 and #$30
 sta floorMask
 tya
 sta rayCacheIndex,x
 inc rayCacheHits
 jsr acceptColumn
 jmp @nextdecode
@miss:
 inc rayCacheMisses
 ldy cacheIndex
 tya
 ora #$80
 sta rayCacheIndex,x
 lda angleTag
 sta cacheTagBand,y
 lda #255
 sta cacheIDHi,y ; mark invalid until actual physical calculation
 lda angleH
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
@nextdecode:
 inx
 cpx #32
 beq :+
 jmp @decode
:
 lda #0
 sta groupStart
@group:
 ldx groupStart
 lda rayCacheIndex,x
 bmi @groupmiss
 inx
 stx groupStart
 cpx #32
 bcc @group
 jmp @finishedGroups
@groupmiss:
 lda programsLo,x
 sta progL
 lda programsHi,x
 sta progH
 inx
@findEnd:
 cpx #32
 beq @endfound
 lda rayCacheIndex,x
 bpl @endfound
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
 jsr selectGroup
 lda groupEnd
 sta groupStart
 cmp #32
 bcc @group
@finishedGroups:
 jsr expandBottom
 lda #32
 sta nativeFinished
 lda dirtyCount
 bne :+
 lda #1
 sta viewReuse
:
 rts
.endproc
.proc unsupported
 ; Clear unqualified region to explicit diagnostic first column.
 inc nativeUnsupported
 ldx #31
 lda #0
@c: sta raySpan,x
 sta stepKey,x
 sta rayMeta,x
 sta prevShape,x
 sta prevHigh,x
 lda #1
 sta dirtyFlag,x
 lda #0
 dex
 bpl @c
 lda #32
 sta dirtyCount
 jsr expandBottom
 rts
.endproc
; Geometric run carries direct physical recipe record address. No extra
; directory bank or per-wall run materialization. One native wall
; coordinate key (actual source line U/depth) per mixed source column.
.proc selectGroup
 lda progH
 lsr a
 ora #$80
 sta recipeBank
 sta $5115
 lda progH
 and #1
 asl a
 asl a
 asl a
 asl a
 sta scratch
 lda progL
 lsr a
 lsr a
 lsr a
 lsr a
 clc
 adc scratch
 adc #$a0
 sta ptr+1
 lda progL
 asl a
 asl a
 asl a
 asl a
 sta ptr
 ldy #0
 lda (ptr),y
 sta currentFace
 iny
 lda (ptr),y
 sta minD
 iny
 lda (ptr),y
 sta maxD
 iny
 lda (ptr),y
 sta phaseShift
 iny
 lda (ptr),y
 sta recordCount
 iny
 lda (ptr),y
 sta floorMask
 lda ptr
 clc
 adc #6
 sta mapLoPtr
 lda ptr+1
 adc #0
 sta mapLoPtr+1
 lda recordCount
 bne @small
 lda mapLoPtr
 sta mapHiPtr
 lda mapLoPtr+1
 clc
 adc #1
 sta mapHiPtr+1
 jmp @prepare
@small:
 clc
 adc mapLoPtr
 sta mapHiPtr
 lda mapLoPtr+1
 adc #0
 sta mapHiPtr+1
@prepare:
 lda #0
 sta facePrepared
 ldx groupStart
@col:
 stx curCol
 lda currentFace
 cmp #255
 bne :+
 jmp @zero
: lda facePrepared
 bne @needProfile
 jsr transformCached
 lda recipeBank
 sta $5115
 lda #1
 sta facePrepared
@needProfile:
 ldx curCol
 jsr physicalRadial
 ldx curCol
 lda radialLogV
 clc
 adc rayCosLog,x
 tay
 lda logDepth,y
 pha
 lsr a
 lsr a
 lsr a
 lsr a
 sta cacheBand
 pla
 ora primaryPhase
 ; Use actual world U/depth within stored physical recipe range.
 ; Count missing depth coverage, never silently pretend continuous
 ; original source visibility outside the quantized program.
 sta profileCode
 and #15
 sta primaryPhase
 lda profileCode
 and #$f0
 cmp minD
 bcs :+
 lda minD
 inc nativeClamps
:
 cmp maxD
 bcc :+
 beq :+
 lda maxD
 inc nativeClamps
:
 sec
 sbc minD
 ora primaryPhase
 ldy phaseShift
 beq @lookup
: lsr a
 dey
 bne :-
 jmp @lookup
@zero:
 lda #0
 sta radialLogV
 sta cacheBand
@lookup:
 tay
 lda (mapLoPtr),y
 sta currentIDLo
 lda (mapHiPtr),y
 sta currentIDHi
 ldx curCol
 lda rayCacheIndex,x
 and #$7f
 tay
 lda cacheTagBand,y
 and #$c0
 ora floorMask
 ora cacheBand
 sta cacheTagBand,y
 lda radialLogV
 sta cacheRadialLog,y
 lda currentIDLo
 sta cacheIDLo,y
 lda currentIDHi
 sta cacheIDHi,y
 jsr acceptColumn
 inx
 cpx groupEnd
 bcs :+
 jmp @col
: rts
.endproc
.proc acceptColumn
 lda floorMask
 sta rayMeta,x
 lda currentIDLo
 sta raySpan,x
 cmp prevShape,x
 bne @dirty
 lda currentIDHi
 sta stepKey,x
 cmp prevHigh,x
 bne @dirty
 lda #0
 sta dirtyFlag,x
 inc cacheHits
 jmp @advance
@dirty:
 lda currentIDLo
 sta prevShape,x
 lda currentIDHi
 sta stepKey,x
 sta prevHigh,x
 lda #1
 sta dirtyFlag,x
 inc dirtyCount
@advance:
 inc nativeAccepted
 rts
.endproc
; Actual physical projection via documented MMC5 unsigned 8x8
; combinational multiplier ($5205/$5206). The signed Q8 tangent
; product's byte at bit8 = hi(nLo*tanLo)+lo(nLo*tanHi)+lo(nHi*tanLo).
; Adding product low bit7 implements round-to-nearest, ties +inf.
; All bytes derived from actual current source line normal/tangent and
; live absolute ray. Only compact source coefficient LUTs in code bank.
.proc physicalRadial
 lda relative
 clc
 adc rayHalf,x
 tay
 sty relativeIndex
 lda nLo
 sta $5205
 lda tanLo,y
 sta $5206
 lda $5205
 asl a
 lda $5206
 adc #0
 sta texU
 lda tanHi,y
 sta $5206
 lda $5205
 clc
 adc texU
 sta texU
 lda nHi
 beq @lowOnly
 sta $5205
 lda tanLo,y
 sta $5206
 lda $5205
 clc
 adc texU
 sta texU
@lowOnly:
 lda texU
 clc
 adc tLo
 tay
 lda (phasePtr),y
 sta primaryPhase
 ldy relativeIndex
 lda secLog,y
 clc
 adc normalLogV
 bcc :+
 lda #255
:
 sta radialLogV
 rts
.endproc
; Shared source line transform across different geometric aperture
; programs. Current position is actual subcell, not anchor position.
.proc transformCached
 ldx currentFace
 lda cacheNhi,x
 cmp #255
 bne @cached
 jsr transform
 ldx currentFace
 lda nHi
 sta cacheNhi,x
 lda nLo
 sta cacheNlo,x
 lda tLo
 sta cacheTan,x
 jmp @params
@cached:
 sta nHi
 lda cacheNlo,x
 sta nLo
 lda cacheTan,x
 sta tLo
@params:
 lda yawL
 sec
 sbc faceAngle,x
 sta relative
 lda phaseLo,x
 sta phasePtr
 lda phaseHi,x
 sta phasePtr+1
 ; Compact log-domain source depth band. Native physical normal range
 ; retains V35's nonuniform bins; actual U uses unquantized integer N.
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
 sta texU
 lda scratch
 lsr a
 lsr a
 lsr a
 lsr a
 clc
 adc texU
 clc
 adc #224
 bcc @code
@max:
 lda #255
@code:
 bne :+
 lda #1
: tax
 lda normalLog,x
 sta normalLogV
 rts
.endproc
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
 ldy #6
 lda (ptr),y
 tax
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
 lda nHi
 bmi @invalid
 ora nLo
 bne @ok
@invalid:
 inc nativeUnsupported
 lda #0
 sta nHi
 lda #1
 sta nLo
@ok:rts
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
 clc
 adc tLo
 sta tLo
 rts
.endproc
; No upper selector RAM copy. Only 3 bottom rows need native buffer
; for the original phase-floor updater. Exact dirty full-column ID
; means neither upper strip nor bottom base needs re-materialization.
.proc expandBottom
 lda #255
 sta lastBottomBank
 ldx #0
@col:
 lda dirtyFlag,x
 beq @next
 ldy stepKey,x
 lda bottomBank,y
 cmp lastBottomBank
 beq :+
 sta lastBottomBank
 ora #$80
 sta $5115
:
 lda bottomPage,y
 sta ptr+1
 lda #0
 sta ptr
 ldy raySpan,x
 lda (ptr),y
 sta $04a0,x
 inc ptr+1
 lda (ptr),y
 sta $04c0,x
 inc ptr+1
 lda (ptr),y
 sta $04e0,x
@next:
 inx
 cpx #32
 bcc @col
 rts
.endproc
.include "tables.inc"
