; V37C exact physical scalar transfer with independent MMC5 C000.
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
pathBank=$0660
coldMode=$0661
lastQuarter=$0662
fixedHigh=$0663
depMode=$0664
preparedFace=$0665
localAngle=$0666
geomQuarter=$0667
cacheEntryHi=$0668
uPtr=$38
uHiPtr=$2d
; NMI/IRQ have been relocated byte-exact into fixed E000. The
; actual source physical U coefficient bank may remain mapped in
; C000 independently of the visibility/material map at A000.
.proc entry
 jsr draw
 lda #$fe
 sta $5116
 rts
.endproc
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
 sta coldMode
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
 lda #1
 sta coldMode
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
 ; Decoded geometric intervals directly drive real 32 screen columns.
 ; No first gather pass, no second group dispatch pass. Cold movement
 ; and door transitions do not pay warm cache probes. Exact warm cache
 ; invalidates on any actual world coordinate or door change.
 lda #255
 sta lastQuarter
 sta preparedFace
 ldx #0
@ray:
 stx curCol
 lda rayHalf,x
 clc
 adc yawL
 sta angleL
 lda yawH
 adc raySign,x
 and #1
 sta angleH
 lda angleL
 asl a
 lda angleH
 rol a
 sta geomQuarter
 tay
 lda quarterTag,y
 sta angleTag
 lda angleL
 and #127
 sta localAngle
 tay
 sty cacheIndex
 lda coldMode
 bne @coldMiss
 ; Warm actual complete ID cache. A compiled depth-invariant record
 ; carries bit7 in the cached high ID (real ID high < 128);
 ; same source ray and actual pose is then valid at all camera cosines.
 lda cacheIDHi,y
 cmp #255
 beq @warmMiss
 sta cacheEntryHi
 lda cacheTagBand,y
 and #$c0
 cmp angleTag
 bne @warmMiss
 lda cacheEntryHi
 bmi @hit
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
 bne @warmMiss
@hit:
 lda cacheIDLo,y
 sta currentIDLo
 lda cacheEntryHi
 and #127
 sta currentIDHi
 lda cacheTagBand,y
 and #$30
 sta floorMask
 inc rayCacheHits
 jsr acceptColumn
 jmp @next
@warmMiss:
 inc rayCacheMisses
 jmp @miss
@coldMiss:
 inc rayCacheMisses
@miss:
 jsr getInterval
 ldx curCol
 lda depMode
 beq @constant
 cmp #1
 beq @u
 cmp #2
 beq @depth
 ; Actual continuous source U and depth, with compact record-relative
 ; interval index rather than a 256-entry pose/view profile table.
 jsr physicalU
 jsr physicalDepth
 ora primaryPhase
 tay
 jmp @lookup
@depth:
 jsr physicalDepth
 lsr a
 lsr a
 lsr a
 lsr a
 tay
 jmp @lookup
@u:
 jsr physicalU
 ldy primaryPhase
 jmp @lookup
@constant:
 ldy #0
@lookup:
 lda (mapLoPtr),y
 sta currentIDLo
 lda fixedHigh
 cmp #255
 bne @high
 lda (mapHiPtr),y
@high:
 sta currentIDHi
 lda coldMode
 bne @accept
 ; Only warm-miss fills angular cache; cold first view spends zero
 ; cache-fill overhead and leaves all warm tags invalid.
 ldy cacheIndex
 lda currentIDLo
 sta cacheIDLo,y
 lda depMode
 cmp #2
 bcc @invariant
 lda radialLogV
 sta cacheRadialLog,y
 lda angleTag
 ora floorMask
 ora cacheBand
 sta cacheTagBand,y
 lda currentIDHi
 jmp @storeHi
@invariant:
 lda angleTag
 ora floorMask
 sta cacheTagBand,y
 lda currentIDHi
 ora #128
@storeHi:
 sta cacheIDHi,y
@accept:
 ldx curCol
 jsr acceptColumn
@next:
 inx
 cpx #32
 beq :+
 jmp @ray
:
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
; Native direct pointer interval. 128-world-angle quadrants with
; 8-byte skip header and 4-byte fully compiled record pointer.
; Physical recipe lookup only at genuine visibility interval changes.
.proc getInterval
 lda geomQuarter
 cmp lastQuarter
 bne @quadrant
 lda localAngle
 cmp runEnd
 bcc @reuse
 beq @reuse
 lda pathBank
 sta $5115
 ldy runY
 iny
 iny
 iny
 iny
 jmp @scan
@reuse:
 rts
@quadrant:
 sta lastQuarter
 lda angleH
 clc
 adc #(ADIRBANK|$80)
 sta $5115
 lda geomQuarter
 and #1
 clc
 adc idxLo
 sta ptr
 lda idxHi
 adc #$a0
 sta ptr+1
 ldy #0
 lda (ptr),y
 sta pathBank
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
 lda pathBank
 sta $5115
 lda localAngle
 lsr a
 lsr a
 lsr a
 lsr a
 tay
 lda (listPtr),y
 tay
@scan:
 lda (listPtr),y
 cmp localAngle
 bcs @found
 iny
 iny
 iny
 iny
 bne @scan
@found:
 sta runEnd
 sty runY
 iny
 lda (listPtr),y
 sta recipeBank
 iny
 lda (listPtr),y
 sta ptr
 iny
 lda (listPtr),y
 sta ptr+1
 lda recipeBank
 sta $5115
 inc nativeCandidates
 ; record has fully compiled material dependencies; optional constant
 ; high selector lets common one-group records omit entire high map.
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
 sta depMode
 iny
 lda (ptr),y
 sta floorMask
 iny
 lda (ptr),y
 sta fixedHigh
 iny
 lda (ptr),y
 sta recordCount
 lda ptr
 clc
 adc #8
 sta mapLoPtr
 lda ptr+1
 adc #0
 sta mapLoPtr+1
 lda fixedHigh
 cmp #255
 bne @prepare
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
 lda depMode
 beq @done
 lda currentFace
 cmp preparedFace
 beq @done
 sta preparedFace
 jsr transformCached
 lda recipeBank
 sta $5115
@done:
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
.proc physicalU
 lda relative
 clc
 adc rayHalf,x
 tay
 lda (uPtr),y
 clc
 adc (uHiPtr),y
 clc
 adc tLo
 tay
 lda (phasePtr),y
 sta primaryPhase
 rts
.endproc
; Same exact V36 depth arithmetic, only when compiled material
; depends on depth anywhere inside this physical source interval.
.proc physicalDepth
 lda relative
 clc
 adc rayHalf,x
 tay
 lda secLog,y
 clc
 adc normalLogV
 bcc :+
 lda #255
:
 sta radialLogV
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
 lda nLo
 lsr a
 lsr a
 lsr a
 lsr a
 lsr a
 clc
 adc #(LUTBASE|$80)
 sta $5116
 lda nLo
 and #31
 ora #$c0
 sta uPtr+1
 lda #0
 sta uPtr
 sta uHiPtr
 lda nHi
 clc
 adc #>highProduct
 sta uHiPtr+1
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
raySign:
 .byte $ff,$ff,$ff,$ff,$ff,$ff,$ff,$ff,$ff,$ff,$ff,$ff,$ff,$ff,$ff,$ff,$00,$00,$00,$00,$00,$00,$00,$00,$00,$00,$00,$00,$00,$00,$00,$00
quarterTag:
 .byte $00,$40,$80,$c0
.include "tables.inc"
