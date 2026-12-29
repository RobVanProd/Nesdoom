movingAcid=$c8
phaseBias=uMask
stripBias=phaseU
; Whole tile codes. On a mixed tile mask each nibble to three bits.
CEILING = $11
LIP = $22
NUKAGE = $33
RISER = $44
CARPET = $55
DECK = $99
GLOW = $aa
TREAD = $cc

; Each horizontal interval can have walls behind a lower ledge and
; under a higher ceiling. Keep the remaining vertical opening per column.
planeHiPtr = camLogX
planeLoPtr = negX
ceilingInk = phaseV
; All E1M1 surfaces are within 64 height steps of the eye. Saturate
; the difference to the nearest representable projection at each end.
.macro setPlane base, pointer, cached
 .ifblank cached
 ; Cold spans and actor centers look up just the heights used.
 ldy base,x
 lda (planeHiPtr),y
 sta pointer+1
 lda (planeLoPtr),y
 .elseif base = floorZ
 lda floorPages,x
 sta pointer+1
 lda floorRows,x
 .elseif base = ceilZ
 lda ceilingPages,x
 sta pointer+1
 lda ceilingRows,x
 .else
 .error "bad plane"
 .endif
 sta pointer
.endmacro

; Projection is monotone along either side of a portal. If a surface
; is already occluded, leave the aperture and adjoining tile alone.
; The depth comparison leaves carry clear on the common path.
; The optional actor test restores that same carry and A = depth.
; With the signed bias the initial row is in [-40,90], so BMI
; detects the part above the top of the screen without an SEC.
.macro firstRowAt pointer, above
 lda (pointer),y
 adc stripBias
 bmi above
.endmacro

.macro clipAbove pointer, done, firstPlane
 .ifblank firstPlane
 ldy qval
 lda (pointer),y
 sec
 sbc horizon
 bcc done
 .else
 tay
 firstRowAt pointer,done
 .endif
 cmp cutTop
 bcc done
 beq done
 cmp cutFloor
 bcc :+
 lda cutFloor
 cmp cutTop
 beq done
: sta clipMax
 ldy cutTop
 sty clipMin
 sta cutTop
.endmacro

.macro clipBelow pointer, done
 ldy qval
 lda (pointer),y
 sec
 sbc horizon
 bcc :+
 cmp cutFloor
 bcs done
 cmp cutTop
 bcs :++
: lda cutTop
 cmp cutFloor
 beq done
: sta clipMin
 ldy cutFloor
 sty clipMax
 sta cutFloor
.endmacro

; The four cardinal normals index two gaps at the ends of the
; attribute buffers and two bytes beyond the object bins.
axisU = tintGrid+$3c
.assert axisU+128 >= objectBin+ACTOR_COUNT .and axisU+192 < columns, error, "axis phases"
afterRange = slopedIndex
.macro tangentPhase origin, positive, negative
 lda origin
 sec
 rol a
 .repeat 4
 asl a
 .endrepeat
 sta axisU+positive
 ; The low five bits are always $10. Negate modulo 256 by
 ; complementing the three bits above that half-sample offset.
 eor #$e0
 sta axisU+negative
.endmacro

screenBase = wallPalette
.macro pointColumn
 lda screenBase,x
 sta columnPtr
 lda screenHi,x
 sta columnPtr+1
.endmacro

.macro projectedDepth
 txa
 tay
 lda (scalePtr),y
 clc
 adc distance
 bpl :+
 lda #127
:
.endmacro

; Scratch bytes shared with the actor pass.
previousTop = tf
previousBottom = ang
capMode = mdx
backwards = mdy
jumpTo = xphase
capJump = htptr
rimJump = vx8
runStart = yphase
lastTextureStrip = lightStep
textureColumn = dist

; Conservative upper bound on the number of rows exposed to lamps.
; A whole ceiling tile can also arise from two adjacent half tiles
; of the steel deck. Watch the mixed writes as well as full runs.
ceilingReach = textureRowIndex

; The smallest half-row where a deck or carpet fill can begin.
; Every complete tile has an upper half, so rounding this minimum
; up to the next tile row also covers pairs of separate carpet fills.
; The sector renderer uses tintGrid, leaving colors free as scratch.
floorReach = colors+4
.macro noteFloor
 cmp floorReach
 bcs :+
 sta floorReach
:
.endmacro

.macro noteHalf
 cmp #CEILING
 bne :+
 jsr markMixed
:
.endmacro
.macro noteRoof
 cpy ceilingReach
 bcc :+
 beq :+
 bit ceilingInk
 bmi :+
 sty ceilingReach
:
.endmacro

; The 128-entry projection rows depend on relative elevation only.
; Reset all sector pointers after an eye change. With a stationary
; eye only the four doors and two moving floors can invalidate rows.
.macro trackPlane heights, pages, rows
 ldy heights,x
 lda (planeHiPtr),y
 sta pages,x
 lda (planeLoPtr),y
 sta rows,x
.endmacro
preparePlanes:
 ldx #NS-1
: trackPlane floorZ,floorPages,floorRows
 trackPlane ceilZ,ceilingPages,ceilingRows
 dex
 bpl :-
 lda #0
 sta dirtyPlanes
 jmp clearSurfaces

refreshMovers:
 .repeat 4,I
 ldx doorIds+I
 trackPlane ceilZ,ceilingPages,ceilingRows
 .endrepeat
 ldx #59
 trackPlane floorZ,floorPages,floorRows
 ldx #70
 trackPlane floorZ,floorPages,floorRows
 lda #0
 sta dirtyPlanes
clearSurfaces:
 ldx spanCount
 beq @done
: dex
 sta surfaceBank,x
 cpx #0
 bne :-
@done:
 rts

; A turn fan can visit hundreds of planes at the same eye height.
; Instantiate the same dispatcher with both addressing modes. Walking
; and cold views load a few row pointers without constructing a table.
.macro prepareStrip cached
 lda normal,y
 sec
 sbc yaw
 sta angleKey
 tax
 lda scalePage,x
 sta scalePtr+1
 lda scaleByte,x
 sta scalePtr
 .ifnblank cached
parallelStrip:
 .endif
 lda termXL,y
 sta distance
 ; Descents and ceiling-only openings need just one pointer.
 ; Their class bytes all have bit 7 set. Storing one in sid keeps
 ; a partial update from matching a real sector in the two-plane cache.
 ldx fromSector,y
 lda skin,y
 cmp #192
 bcc @both
 cpx sid
 beq @single
 cmp #224
 bcs @roof
 cmp #208
 bcs @rise
 ; Static drops have a dry front edge in Hangar.
 sta sid
 lda sectorDeck,x
 sta floorInk
 setPlane floorZ,stepY0,cached
 jmp drawDescent
@roof:
 sta sid
 lda sectorRoof,x
 sta ceilingInk
 setPlane ceilZ,stepY1,cached
 .ifblank cached
 ldy pIndex
 .endif
 lda skin,y
@single:
 cmp #224
 bcc @floorReady
 cmp #240
 bcs :+
 jmp ceilingOnly
: ldx toSector,y
 jmp ceilingWall
@floorReady:
 cmp #208
 bcs @small
 jmp drawDescent
@rise:
 sta sid
 lda sectorDeck,x
 bne :+
 lda movingAcid
: sta floorInk
 setPlane floorZ,stepY0,cached
 .ifblank cached
 ldy pIndex
 .endif
@small:
 ldx toSector,y
 setPlane floorZ,stepY2,cached
 jmp smallSteps
@both:
 ; Adjacent spans often share the front sector. Its surface colors
 ; and projected heights remain valid until the front side changes.
 cpx sid
 beq :++
 stx sid
 lda sectorDeck,x
 bne :+
 lda movingAcid
: sta floorInk
 lda sectorRoof,x
 sta ceilingInk
 setPlane floorZ,stepY0,cached
 setPlane ceilZ,stepY1,cached
 .ifblank cached
 ldy pIndex
 .endif
 lda skin,y
: cmp #16
 bcs :+
 sta paintID
 lda toSector,y
 sta nextSector
 jmp markSolid
: cmp #32
 bcs :+
 jmp wideDrop
: ldx toSector,y
 stx nextSector
 cmp #64
 bcc :+
 jmp irregularStrip
:
 ; Both front surfaces and both faces of the narrowing portal are
 ; present. Keep the same front-to-back priority without retesting
 ; those material flags in every column.
 cmp #48
 and #15
 sta paintID
 lda #1
 bcc :+
 lda #4
: sta backDelta
 setPlane ceilZ,stepY3,cached
 setPlane floorZ,stepY2,cached
 jmp doubleStep
.endmacro

advanceStrip = sxsign
rasterize:
 lda fanActive
 bne @turning
 lda #<narrowStrip
 sta advanceStrip
 lda #>narrowStrip
 bne @mode
@turning:
 lda fanYaw
 sec
 sbc yaw
 clc
 adc #64
 sta fanPtr
 lda #>fanMap
 sta fanPtr+1
 lda #<turnStrip
 sta advanceStrip
 lda #>turnStrip
@mode:
 sta advanceStrip+1
 lda #>copyWall
 sta jumpTo+1
 lda #>rimWall
 sta rimJump+1
 lda #>capFloor
 sta capJump+1
 ; Bias both table pointers by the eye height once for this view.
 lda #>planeHigh
 sta planeHiPtr+1
 sta planeLoPtr+1
 lda #64
 sec
 sbc eyeZ
 sta planeHiPtr
 ora #128
 sta planeLoPtr
 ; Vertical texture phase wraps every sixteen height steps.
 clc
 adc #5
 sta phaseBias
 lda yaw
 lsr a
 sta skyPhase
 lda #10
 sec
 sbc pitch
 sta scrollY
 asl a
 sta horizon
 lda #0
 sec
 sbc horizon
 sta stripBias
 ; The whole strip pass keeps R6 selected. Switching between
 ; projection tables and a texture needs one data write.
 lda #3
 jsr switchA
 lda #2
 jsr switch8
 lda fanActive
 beq @ready
 lda eyeZ
 cmp lastElevation
 bne @reset
 lda dirtyPlanes
 beq @ready
 jsr refreshMovers
 jmp @ready
@reset:
 sta lastElevation
 jsr preparePlanes
@ready:
 lda #255
 sta sid
 sta lastTextureStrip
 sta pIndex
 lda #0
 sta useLine
 sta ceilingReach
 lda clock
 lsr a
 lsr a
 lsr a
 and #3
 tay
 lda ripples,y
 sta movingAcid
 tangentPhase qy,0,128
 tangentPhase qx,192,64
 ; Bake the current draw page into the low bytes of all columns.
 ; The floor overlay takes over this scratch array after rasterize.
 lda paintOffset
 .repeat 8,I
 sta screenBase+2*I
 .endrepeat
 eor #128
 .repeat 8,I
 sta screenBase+2*I+1
 .endrepeat
 eor #32
 .repeat 8,I
 sta screenBase+2*I+17
 .endrepeat
 eor #128
 .repeat 8,I
 sta screenBase+2*I+16
 .endrepeat
 ; The renderer seeds every aperture on every view. Straight-line
 ; stores avoid the counter and indexed stores in this hot loop.
 lda #0
 .repeat 32,I
 sta topClip+I
 .endrepeat
 lda #50
 sta floorReach
 .repeat 32,I
 sta bottomClip+I
 .endrepeat
 ; The heading is fixed for a whole picture. Choose a successor
 ; once. Keep the interval index live while discarding empty bins.
 jmp (advanceStrip)
narrowStrip:
 ldy pIndex
 iny
 cpy spanCount
 bcs finishedStrips
 sty pIndex
 ldx xLeft,y
 stx col
 lda xRight,y
 sta endCol
@prefix:
 lda topClip,x
 cmp bottomClip,x
 beq :+
 jmp coldStrip
: inx
 cpx endCol
 bcs narrowStrip
 stx col
 jmp @prefix
finishedStrips:
 jmp attributes
skipRange:
 lda afterRange,x
 tax
 cpx spanCount
 bcs finishedStrips
 bcc projectRange
repeatRange:
 stx pIndex
 ldx col
 iny
 bne checkStrip
 ; Marker $ff also promises an unchanged normal. The depth base
 ; can change but scalePtr and angleKey are still valid.
 lda topClip,x
 cmp bottomClip,x
 beq checkStrip
 ldy pIndex
 jmp parallelStrip
turnStrip:
 ldx pIndex
 inx
 cpx spanCount
 bcs finishedStrips
projectRange:
 ldy xLeft,x
 bmi repeatRange
 lda (fanPtr),y
 sta col
 ldy xRight,x
 lda (fanPtr),y
 cmp col
 beq skipRange
 sta endCol
 stx pIndex
 ldx col
checkStrip:
 ; Do not propagate a hidden-prefix test past a partially visible
 ; range. Only a completely closed interval can use its skip link.
@prefix:
 lda topClip,x
 cmp bottomClip,x
 bne @visible
 inx
 cpx endCol
 bcc :+
 ldx pIndex
 jmp skipRange
: stx col
 jmp @prefix
@visible:
 ldy pIndex
setupStrip:
 prepareStrip fast
coldStrip:
 prepareStrip
irregularStrip:
 cmp #80
 sta surface
 and #15
 sta paintID
 bcc movingPortal
 lda surface
 ; Select both sides from one byte. Bits 6/7 enable the front
 ; surfaces. All four plane heights are still read at run time.
 .repeat 4
 lsr a
 .endrepeat
 tay
 lda planeFloorDelta-5,y
 sta backDelta
 lda planeFaces-5,y
 sta faceBits
 and #1
 sta backCeil
 beq :+
 setPlane ceilZ,stepY3
: lda backDelta
 beq :+
 bmi :+
 setPlane floorZ,stepY2
: jmp frontPlanes

movingPortal:
 lda floorZ,x
 cmp ceilZ,x
 bcc :+
 jmp markSolid
: lda #0
 sta backCeil
 sta faceBits
 ldy sid
 lda planeType,y
 sta farShade
 ; Continuing through a portal with the same plane and material
 ; leaves no boundary to project on that side. Complete it later.
 lda planeType,x
 eor farShade
 sta surface
 ldy sid
 lda floorZ,x
 sec
 sbc floorZ,y
 sta backDelta
 beq strip_floorType
 bpl strip_rise
 jmp strip_paintFloor
strip_rise:
 setPlane floorZ,stepY2
 jmp strip_paintFloor
strip_floorType:
 lda surface
 and #38
 beq strip_ceiling
strip_paintFloor:
 lda #64
 sta faceBits
strip_ceiling:
 ldy sid
 lda ceilZ,x
 cmp ceilZ,y
 beq strip_ceilType
 bcs strip_paintCeil
 inc backCeil
 setPlane ceilZ,stepY3
 jmp strip_paintCeil
strip_ceilType:
 lda surface
 and #80
 beq :+
 jmp strip_paintCeil
: lda backDelta
 bpl :+
 jmp drawDescent
: bne @rise
 lda faceBits
 bne @plain
 jmp openPortal
@plain:
 jmp frontPlanes
@rise:
 cmp #4
 bcs @plain
 jmp smallSteps
strip_paintCeil:
 bit faceBits
 bvs @both
 lda backCeil
 bne :+
 jmp ceilingOnly
: jmp drawCeiling
@both:
 lda backDelta
 bpl :+
 lda backCeil
 bne :+
 jmp wideDrop
: lda faceBits
 ora #128
 sta faceBits
 jmp frontPlanes
markSolid:
 ; Only the solid wall silhouette depends on horizontal order.
 ; Every aperture and actor test is local to a single screen column.
 lda #0
 bit angleKey
 bpl :+
 ldy endCol
 dey
 ldx col
 dex
 stx endCol
 sty col
 lda #128
: sta backwards
 ldx paintID
 lda outline,x
 sta capMode
 lda #0
 sta previousTop
 lda #50
 sta previousBottom
 ldy pIndex
 jsr prepareTexture
 ldx col
 jmp enterSolid
frontPlanes:
 ldx col
enterColumn:
 lda topClip,x
 sta cutTop
 lda bottomClip,x
 cmp cutTop
 bne :+
 jmp skipColumn
: sta cutFloor
 pointColumn
 projectedDepth
 sta qval
 cmp actDepth,x
 bcc :+
 jsr testActor
 lda qval
 clc
:
 bit faceBits
 bpl strip_floor
 clipAbove stepY1, strip_floor, 1
 lda ceilingInk
 bne strip_ceil
 jsr skyStrip
 jmp strip_floor
strip_ceil:
 jsr fillBand
 noteRoof
strip_floor:
 bit faceBits
 bvc strip_close
 clipBelow stepY0, strip_close
 noteFloor
 lda backDelta
 bpl :+
 jsr floorEdge
 jmp strip_close
: lda floorInk
 jsr fillBand
strip_close:
 lda backCeil
 beq strip_lower
 clipAbove stepY3, strip_lower
 jsr relief
strip_lower:
 lda backDelta
 beq strip_pass
 bmi strip_pass
 clipBelow stepY2, strip_pass
 jsr drawStepFace
strip_pass:
 lda cutTop
 sta topClip,x
 lda cutFloor
 sta bottomClip,x
skipColumn:
 inx
 cpx endCol
 beq :+
 jmp enterColumn
: jmp (advanceStrip)

drawStepFace:
 ; The first half tile is a lip. For a short face write the lip
 ; and the adjacent solid color together, even on a tall step that
 ; only peeks through by a few pixels.
 lda backDelta
 cmp #4
 bcc strip_small
 tya
 sec
 sbc clipMin
 cmp #6
 bcc strip_tread
 lda paintID
 cmp #3
 beq @door
 ldy pIndex
 cpy lastTextureStrip
 beq :+
 sty lastTextureStrip
 stx textureColumn
 jsr prepareTexture
 ldx textureColumn
: jmp texturedStep
@door:
 jsr singleLip
 inc clipMin
 jmp texturedRelief
strip_tread:
 lda #TREAD
 jmp stepFace
strip_small:
 jmp smallFace

.macro paintBottomRim
 ldy previousBottom
 sta previousBottom
 cpy previousBottom
 rol a
 ora backwards
 tax
 ldy rimRow,x
 lda bottomRim,x
 sta (columnPtr),y
 sty nextClip
 ldx col
.endmacro

; A solid closes this column. Clip both faces against the old opening,
; then choose a plain wall or one with silhouette tiles.
enterSolid:
 pointColumn
 projectedDepth
 sta qval
 cmp actDepth,x
 bcc :+
 jsr testOpening
: tay
 firstRowAt stepY1,@top
 cmp topClip,x
 bcs :+
@top:
 lda topClip,x
: sta cutTop
 lda (stepY0),y
 sec
 sbc horizon
 bcc @closed
 cmp bottomClip,x
 bcc @partial
 ; The portal in front of us already reaches this wall. The carry
 ; from the clip survives the load and stores through the height
 ; subtraction. No floor write or tile-rounding test is necessary.
 lda bottomClip,x
 sta cutFloor
 sbc cutTop
 bcc @closed
 cmp #5
 bcc solidBand
 bit capMode
 bmi solidBand
 stx col
 lda cutFloor
 cmp #50
 bcc :+
 jmp noBottomRim
: paintBottomRim
 jmp capHead
@partial:
 sta cutFloor
 sec
 sbc cutTop
 bcc @closed
 cmp #5
 bcc solidBand
 bit capMode
 bmi solidBand
 jmp rimmedWall
@closed:
 ; If no wall is visible the ceiling still has first claim.
 lda cutTop
 cmp bottomClip,x
 bcc :+
 lda bottomClip,x
 sta cutTop
: sta cutFloor
solidBand:
 ; A closed opening always reaches this path, since the clipped wall
 ; cannot be taller than its opening.
 lda topClip,x
 cmp bottomClip,x
 beq skipSolid
 cmp cutTop
 beq solidGround
 sta clipMin
 lda cutTop
 sta clipMax
 lda ceilingInk
 beq @emptyRoof
 jsr fillBand
 noteRoof
 jmp solidGround
@emptyRoof:
 jsr skyStrip
solidGround:
 lda bottomClip,x
 cmp cutFloor
 beq solidTexture
 sta clipMax
 lda cutFloor
 sta clipMin
 noteFloor
 lda floorInk
 jsr fillBand
solidTexture:
 lda cutTop
 cmp cutFloor
 beq checkUse
 sta clipMin
 lda cutFloor
 sta clipMax
 jsr textured
checkUse:
 cpx #16
 beq checkCenter
skipSolid:
 lda backwards
 bne @reverse
 inx
 cpx endCol
 beq @done
 jmp enterSolid
@reverse:
 dex
 cpx endCol
 beq @done
 jmp enterSolid
@done:
 jmp (advanceStrip)
checkCenter:
 lda qval
 cmp #56
 bcs skipSolid
 lda paintID
 cmp #5
 bne :+
 lda #5
 sta useLine
: ldy #3
 lda nextSector
: cmp doorIds,y
 beq @found
 dey
 bpl :-
 jmp skipSolid
@found:
 iny
 sty useLine
 jmp skipSolid

testOpening:
 lda topClip,x
 sta cutTop
 lda bottomClip,x
 cmp cutTop
 beq :+
 sta cutFloor
 jsr testActor
: lda qval
 clc
 rts

noBottomRim:
 sta previousBottom
 lda #25
 sta nextClip
 jmp capHead

; Rim tiles occupy whole rows, even at a half-tile wall boundary.
; Write them once and exclude those rows from both adjacent spans.
rimmedWall:
 stx col
 lda cutFloor
 paintBottomRim
 iny
 lda bottomClip,x
 cmp #50
 bne @partial
 tya
 asl a
 noteFloor
 lda capFillFrom,y
 sta capJump
 lda floorInk
 jmp (capJump)
@partial:
 sta clipMax
 tya
 asl a
 cmp clipMax
 bcs @head
 noteFloor
 lda floorInk
 sta decoded
 jsr fillBandWhole
@head:
 jmp capHead

.include "descent.inc"

; A leading tread edge is always exactly one half tile.
singleLip:
 lda clipMin
 lsr a
 tay
 lda (columnPtr),y
 bcs @bottom
 and #$07
 ora #$20
 sta (columnPtr),y
 rts
@bottom:
 and #$70
 ora #$02
 sta (columnPtr),y
 rts

relief:
 lda clipMax
 sec
 sbc clipMin
 cmp #5
 bcs texturedRelief
 cmp #3
 bcs @plain
 cmp #2
 bcc @one
 lda clipMin
 lsr a
 tay
 bcs @split
 lda #TREAD
 sta (columnPtr),y
 rts
@split:
 lda (columnPtr),y
 and #$70
 ora #4
 sta (columnPtr),y
 iny
 jmp @upper
@one:
 lda clipMin
 lsr a
 tay
 bcc @upper
 lda (columnPtr),y
 and #$70
 ora #4
 sta (columnPtr),y
 rts
@upper:
 lda (columnPtr),y
 and #7
 ora #$40
 sta (columnPtr),y
 rts
@plain:
 lda #TREAD
 jmp fillBand
texturedRelief:
 ; pIndex runs from 0 through 254. A single marker initialized
 ; to 255 identifies the strip already prepared for this view.
 ldy pIndex
 cpy lastTextureStrip
 beq :+
 sty lastTextureStrip
 stx textureColumn
 jsr prepareTexture
 ldx textureColumn
: jmp textured


; With no earlier portal crossing a screen edge the rim bounds
; the entire flat run. Enter at the needed length and fall through
; into the next part of the same column, keeping Y on the rim row.
.align $100
capFloor:
 .repeat 25
 sta (columnPtr),y
 iny
 .endrepeat
capHead:
 lda cutTop
 bne @top
 tay
 jmp copyRim
@top:
 lsr a
 tay
 lda topClip,x
 beq :+
 cmp cutTop
 bne @clipped
 jmp capWall
: lda ceilingInk
 beq @clipped
 lda capFillTo,y
 sta capJump
 lda ceilingInk
 noteRoof
 ldy #0
 jmp (capJump)
@clipped:
 tya
 asl a
 cmp topClip,x
 bcc capWall
 beq capWall
 sta clipMax
 lda topClip,x
 sta clipMin
 lda ceilingInk
 beq @sky
 jsr fillBand
 noteRoof
 jmp capWall
@sky:
 jsr skyStrip
 jmp capWall
capCeiling:
 .repeat 25
 sta (columnPtr),y
 iny
 .endrepeat
capWall:
 lda cutTop
 cmp previousTop
 sta previousTop
 rol a
 ora backwards
 tax
 lda topRim,x
 sta (columnPtr),y
 iny
 ldx col
 jmp copyRim
.assert >capFloor = >capWall, error, "rim kernels cross page boundary"

; A mixed upper tile counts as part of the visible ceiling.
markMixed:
 iny
 cpy ceilingReach
 bcc :+
 sty ceilingReach
: dey
 rts

profileScale:
.repeat 128,I
 .if I<30
 .byte 0
 .elseif I>=90
 .byte 15
 .else
 .byte (I-30)/4
 .endif
.endrepeat

capFillFrom: .repeat 26,I
 .byte <(capFloor+3*I)
.endrepeat
capFillTo: .repeat 26,I
 .byte <(capCeiling+3*(25-I))
.endrepeat
fillZero: .byte <fillTail
fillJump: .repeat 25,I
 .byte <(fillSolid+3*(24-I))
.endrepeat

ripples: .byte NUKAGE,$b3,$bb,$3b

; Remaining two-plane classes 5 through 11 in compiler order.
planeFaces: .byte 64,64,192,192,192,193,193
planeFloorDelta: .byte 4,0,1,4,0,255,0
outline: .byte 0,0,128,128,128,128,0,0,128,128,128,128,128,0,0,128
.align $100
.assert <planeHigh = 0 .and <planeLow = 128, error, "plane pointer alignment"
.macro textureRows
 .repeat 25
 lda (texturePtr),y
 sta (columnPtr),y
 iny
 .endrepeat
.endmacro
; Both loops use the same offsets. Only their return paths differ.
; Finish a rimmed wall directly in the next solid-column test.
rimWall:
 textureRows
 lda #2
 sta $8001
 jmp checkUse

screenLo: .repeat 32,I
 .byte <(columns+128*(I .mod 16)+32*(I/16))
.endrepeat
screenHi: .repeat 32,I
 .byte >(columns+128*(I .mod 16)+32*(I/16))
.endrepeat

attributes:
 lda #32
 sta rays
 jmp ground

textureBanks: .byte 14,15,16,17,18,19,56,57,20,59,17,21,16,128+14,128+15,16
.assert >rimWall = >(*-1), error, "strip tables cross transfer page"
.align $100
; Both copy targets start at page offset zero. The general copy and
; fill kernels share one page. Their indirect jumps change only the
; low byte of jumpTo, keeping the final half-tile flag in carry.
copyWall:
 .assert <copyWall = <rimWall, error, "copy offsets differ"
 textureRows
copyTail:
 lda #2
 sta $8001
 rts
fillSolid:
 .repeat 25
 sta (columnPtr),y
 iny
 .endrepeat
.assert >copyWall = >(*-1), error, "span kernels cross page boundary"
fillTail:
 bcc @done
 lda (columnPtr),y
 eor decoded
 and #$0f
 eor decoded
 and #$77
 sta (columnPtr),y
 noteHalf
@done:
 rts

; Count backwards from the page boundary for the copy jump.
; Negated lengths -25 .. -1 are already suitable Y indices.
.res $e7-(*-copyWall),$ff
copyJump: .repeat 25,I
 .byte <(copyWall+5*I)
.endrepeat

; Pair two four-pixel bands in a tile ID. Each band code occupies one
; nibble. Writes to half a tile preserve the adjoining material.
fillBand:
 sta decoded
 lda clipMin
 bne @start
 ; A strip reaching the top edge cannot start on a half tile.
 ; Keep the bottom parity in carry and go straight to the run.
 lda clipMax
 lsr a
 tay
 lda fillZero,y
 sta jumpTo
 ldy #0
 lda decoded
 jmp (jumpTo)
@start:
 lsr a
 tay
 bcc @whole
 lda (columnPtr),y
 eor decoded
 and #$f0
 eor decoded
 and #$77
 sta (columnPtr),y
 noteHalf
 iny
@whole:
fillBandWhole:
 ; Y points at the next whole row. ASL clears C, so the one's
 ; complement of 2*Y - clipMax - 1 is the remaining height.
 ; Keep its low bit in C through the indirect jump and all stores.
 tya
 asl a
 sbc clipMax
 eor #$ff
 cmp #4
 bcs @long
 lsr a
 beq fillTail
 lda decoded
 sta (columnPtr),y
 iny
 jmp fillTail
@long:
 lsr a
 sty runStart
 tay
 lda fillZero,y
 sta jumpTo
 ldy runStart
 lda decoded
 jmp (jumpTo)

.include "texture.inc"
.include "lintel.inc"

.include "planes.inc"
