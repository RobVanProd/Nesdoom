; Nesdoom bounded source-view room control, actual mapper5 NES.
; Live legal movement and native camera selection; static view atlas
; exists for entire bounded state set, no stored movement sequence.
.segment "HEADER"
.byte $4e,$45,$53,$1a,64,32,$50,0,0,0,0,0,0,0,0,0

; Read-only evidence frontend tracks ordinary native state at these
; same addresses as earlier renderer. x/y are 2u lattice indices.
nmiCount=$00
sim=$01
prevNmi=$02
late=$03
publishing=$04
pub=$05
mode=$06
keys=$07
lastKeys=$08
pressed=$09
xhi=$0a
px=$0b
yhi=$0c
py=$0d
yaw=$0e
hp=$0f
blockedWall=$15
blockedBound=$16
tx=$17
ty=$18
rowptr=$19
saved=$1b
dX=$1c
dY=$1d
nmiHi=$48
simHi=$49
proof=$4a
pubHi=$4b
deferred=$4c
poseId=$90
viewYaw=$91
viewBank=$92
viewSlot=$93
scrollPan=$94
latShift=$95
deltaX=$96
deltaY=$97
latAbs=$98
latSign=$99
gain=$9a
pTmp=$9b
anchorFlag=$9c
camX=$9d
camY=$9e
camGain=$9f
anchorOri=$a0
anchorLong=$a1
anchorLat=$a2
anchorSec=$a3
anchorCount=$a4
anchorCursor=$a5
anchorBest=$a6
anchorLimit=$a7
anchorCandidate=$a8
anchorDiff=$a9
oam=$0200

.segment "CODE"
reset:
 sei
 cld
 ldx #$40
 stx $4017
 ldx #$ff
 txs
 inx
 stx $2000
 stx $2001
 stx $4010
 stx $4015
 bit $2002
: bit $2002
 bpl :-
 lda #0
 tax
: sta $00,x
 sta $0100,x
 sta $0200,x
 sta $0300,x
 sta $0400,x
 sta $0500,x
 sta $0600,x
 sta $0700,x
 inx
 bne :-
: bit $2002
 bpl :-
 lda #$3f
 sta $2006
 lda #0
 sta $2006
 ldx #0
: lda palettes,x
 sta $2007
 inx
 cpx #32
 bne :-
 ; Constant CIRAM tile identities. Each address can select any of
 ; 62 codeword patterns via ordinary MMC5 extended attributes.
 lda #$28
 sta $2006
 lda #0
 sta $2006
 lda #32 ; blank font space, not reserved opaque tile zero
 ldx #4
 ldy #0
: sta $2007
 iny
 bne :-
 dex
 bne :-
 lda #$28
 sta $2006
 lda #0
 sta $2006
 ldx #0
: lda headerTiles,x
 sta $2007
 inx
 cpx #96
 bne :-
 lda #$28
 sta $2006
 lda #$60
 sta $2006
 ldx #0
 ldy #2
@tilePage:
 txa
 sta $2007
 inx
 cpx #240
 bne @tilePage
 ldx #0
 dey
 bne @tilePage
 ; 480+96=576 scene tiles.
: txa
 sta $2007
 inx
 cpx #96
 bne :-
 ; White sprite-zero marker at the first scanline after scene (168).
 lda #$2a
 sta $2006
 lda #$a0
 sta $2006
 lda #255
 sta $2007
 sta $2007
 lda #32 ; blank font space in the lower central interval
 ldx #27
: sta $2007
 dex
 bne :-
 lda #255
 sta $2007
 sta $2007
 sta $2007
 lda #2
 sta $5104
 lda #$fe ; font bank62, neutral palette3, also scene-end marker
 ldx #0
: sta $5c00,x
 sta $5d00,x
 sta $5e00,x
 sta $5f00,x
 inx
 bne :-
 lda #$ff
 ldx #0
: sta oam,x
 inx
 bne :-
 lda #167
 sta oam
 lda #2
 sta oam+1
 lda #1
 sta oam+2
 lda #248
 sta oam+3
 lda #95
 sta oam+4
 lda #4
 sta oam+5
 lda #0
 sta oam+6
 lda #124
 sta oam+7
 ; Real leftmost8 PPU mask + three ordinary 8x8 opaque sprites
 ; per 8px band (x8,240,248). 54+marker+crosshair =56 OAM entries.
 ; Actual native 8x16 two-sided mask failed some Nestopia right
 ; sprites despite OAM refresh; use standard 8x8 path instead.
 .repeat 18,Y0
  .repeat 3,X0
   lda #(23+Y0*8)
   sta oam+8+(Y0*3+X0)*4
   lda #0
   sta oam+9+(Y0*3+X0)*4
   lda #1
   sta oam+10+(Y0*3+X0)*4
   .if X0=0
    lda #8
   .else
    lda #(240+(X0-1)*8)
   .endif
   sta oam+11+(Y0*3+X0)*4
  .endrepeat
 .endrepeat
 ; The nonzero BG marker is hidden by ordinary opaque black sprites
 ; and the black-but-nontransparent sprite-zero marker at x248.
 ; No sprites remain in the following blank scanline; safe forced
 ; blank will be timed after all sprite evaluation of this band.
 .repeat 7,I
  lda #167
  sta oam+224+I*4
  lda #0
  sta oam+225+I*4
  lda #1
  sta oam+226+I*4
  .if I<3
   lda #(8+I*8)
  .else
   lda #(216+(I-3)*8)
  .endif
  sta oam+227+I*4
 .endrepeat
 lda #0
 sta $2003
 lda #2
 sta $4014
 jsr fresh
 jsr selectView
 jsr publishView
 lda #1
 sta mode
 lda #$63
 sta hp
 jsr restore
 ; Main logic waits for actual NMI, then controller state and a fresh
 ; sprite zero flag. Full 576 tile attrs publish before next NMI.
loop:
 lda nmiCount
 cmp prevNmi
 beq loop
 sta prevNmi
 lda #1
 sta proof
 inc sim
 bne :+
 inc simHi
: jsr joy
 jsr logic
 lda #2
 sta proof
 jsr selectView
 lda #4
 sta proof
: bit $2002
 bvs :-
: bit $2002
 bvc :-
 ; Real PPU OAM corruption can occur when disabling mid-scanline:
 ; the pending secondary-OAM row is overwritten on next rendering.
 ; Wait ~970 CPU cycles from the known sprite-zero at 168/248 to
 ; the middle of sprite-free scanline177 (no secondary OAM objects,
 ; address zero). This is still well before the upcoming vblank.
 ldx #194
@safeBlank:
 dex
 bne @safeBlank
 lda #0
 sta $2001
 inc publishing
 lda #5
 sta proof
 jsr publishView
 lda #6
 sta proof
 dec publishing
 inc pub
 bne :+
 inc pubHi
: lda deferred
 beq loop
 lda #0
 sta deferred
 bit $2002
 bpl @miss
 jsr restore
 jmp loop
@miss:
 inc late
 jmp loop

nmi:
 pha
 txa
 pha
 tya
 pha
 inc nmiCount
 bne :+
 inc nmiHi
: lda publishing
 beq @ok
 inc deferred
 jmp @end
@ok:
 jsr restore
@end:
 pla
 tay
 pla
 tax
 pla
irq:
 rti

restore:
 ; Restore OAM from the native sprite buffer every vblank. A previous
 ; static-OAM experiment lost right border sprites on Nestopia under
 ; extended forced blank (FCE retained them), so refresh explicitly.
 lda #0
 sta $2003
 lda #2
 sta $4014
 bit $2002
 lda scrollPan
 sta $2005
 lda #0
 sta $2005
 lda #1
 sta $5104
 lda #$8a
 sta $2000
 lda #$18
 sta $2001
 rts

fresh:
 lda #28
 sta px
 lda #16
 sta py
 lda #192
 sta yaw
 lda #0
 sta blockedWall
 sta blockedBound
 rts

joy:
 lda keys
 sta lastKeys
 lda #1
 sta $4016
 sta keys
 lsr a
 sta $4016
: lda $4016
 lsr a
 rol keys
 bcc :-
 lda lastKeys
 eor #$ff
 and keys
 sta pressed
 rts

logic:
 lda pressed
 and #$10
 beq :+
 jsr fresh
 rts
: lda keys
 and #1
 beq :+
 inc yaw
: lda keys
 and #2
 beq :+
 dec yaw
: lda keys
 and #$0c
 beq @end
 ldx yaw
 lda moveX,x
 sta dX
 lda moveY,x
 sta dY
 lda keys
 and #4
 beq @forward
 lda dX
 eor #$ff
 clc
 adc #1
 sta dX
 lda dY
 eor #$ff
 clc
 adc #1
 sta dY
@forward:
 lda px
 clc
 adc dX
 cmp #56
 bcs @bound
 sta tx
 lda py
 clc
 adc dY
 cmp #48
 bcs @bound
 sta ty
 ; Legal table only uses source-linedef conservative swept clearance
 ; and true connected physical room. Camera selection is separate.
 tax
 lda poseRowLo,x
 sta rowptr
 lda poseRowHi,x
 sta rowptr+1
 ldy tx
 lda (rowptr),y
 cmp #255
 beq @wall
 lda tx
 sta px
 lda ty
 sta py
@end:
 rts
@wall:
 inc blockedWall
 rts
@bound:
 inc blockedBound
 rts

selectView:
 ldx py
 lda poseRowLo,x
 sta rowptr
 lda poseRowHi,x
 sta rowptr+1
 ldy px
 lda (rowptr),y
 sta poseId
 tax
 lda poseBank,x
 sta viewBank
 lda poseSlot,x
 sta viewSlot
 ldx yaw
 lda yawBank,x
 clc
 adc viewBank
 sta viewBank
 lda yawSlot,x
 clc
 adc viewSlot
 cmp #14
 bcc :+
 sec
 sbc #14
 inc viewBank
: sta viewSlot
 lda yawIndex,x
 sta viewYaw
  .ifdef PAN_DISABLE
 lda #0
 .else
 lda yawPan,x
 .endif
 sta scrollPan
 lda #0
 sta latShift
 sta anchorFlag
 ldx poseId
 lda poseCenterX,x
 sta camX
 lda poseCenterY,x
 sta camY
 lda gainLo,x
 sta rowptr
 lda gainHi,x
 sta rowptr+1
 ldy viewYaw
 lda (rowptr),y
 sta camGain
 .ifdef DEPTH_ANCHOR
 jsr selectForwardAnchor
 .endif
 .ifdef PAN_CORRECT
 jsr lateralPan
 .endif
 rts

; Geometry-derived exact depth anchors for cardinal key headings only.
; Preserve base poseId for independent physical collision/grid checks.
; Select nearest same-sector anchor with conservative lateral tolerance
; and no worse than original Chebyshev error. The remaining lateral
; correction uses true depth gain of this anchor, not the old medoid.
selectForwardAnchor:
 ldx viewYaw
 lda orientationForKey,x
 cmp #255
 bne :+
 rts
:
 sta anchorOri
 ldx poseId
 lda poseSector,x
 sta anchorSec
 lda #255
 sta anchorBest
 lda px
 sec
 sbc camX
 bpl :+
 eor #$ff
 clc
 adc #1
:
 sta anchorLimit
 lda py
 sec
 sbc camY
 bpl :+
 eor #$ff
 clc
 adc #1
:
 cmp anchorLimit
 bcc :+
 sta anchorLimit
:
 ldx anchorOri
 txa
 and #1
 beq @horizontal
 lda py
 sta anchorLong
 lda px
 sta anchorLat
 jmp @group
@horizontal:
 lda px
 sta anchorLong
 lda py
 sta anchorLat
@group:
 lda orientationBase,x
 clc
 adc anchorLong
 tax
 lda anchorGroupLo,x
 sta rowptr
 lda anchorGroupHi,x
 sta rowptr+1
 ldy #0
 lda (rowptr),y
 sta anchorCount
 beq @empty
 lda #1
 sta anchorCursor
@next:
 ldy anchorCursor
 lda (rowptr),y
 sta anchorCandidate
 sec
 sbc anchorLat
 bpl :+
 eor #$ff
 clc
 adc #1
:
 cmp anchorBest
 bcs @skip
 cmp anchorLimit
 bcc :+
 bne @skip
:
 sta anchorDiff
 iny
 lda (rowptr),y
 cmp anchorSec
 bne @skip
 ldy anchorCursor
 tya
 clc
 adc #5
 tay
 lda (rowptr),y
 cmp anchorDiff
 bcc @skip
 lda anchorDiff
 sta anchorBest
 lda #1
 sta anchorFlag
 ldy anchorCursor
 iny
 iny
 lda (rowptr),y
 sta viewBank
 iny
 lda (rowptr),y
 sta viewSlot
 iny
 lda (rowptr),y
 sta camGain
 lda anchorOri
 and #1
 beq @camHorizontal
 lda anchorCandidate
 sta camX
 lda anchorLong
 sta camY
 jmp @skip
@camHorizontal:
 lda anchorLong
 sta camX
 lda anchorCandidate
 sta camY
@skip:
 lda anchorCursor
 clc
 adc #6
 sta anchorCursor
 dec anchorCount
 beq @empty
 jmp @next
@empty:
 rts

; Optional translation correction. Source geometry compiler enables
; gain only for a coherent distant wall-depth panel; clamp total
; scroll to the actual physically padded [-15,+15] viewport.
lateralPan:
 ldx poseId
 lda px
 sec
 sbc camX
 sta deltaX
 lda py
 sec
 sbc camY
 sta deltaY
 lda #0
 sta pTmp
 ldx yaw
 lda moveY,x
 beq @latY
 cmp #1
 beq @negativeX
 lda deltaX
 sta pTmp
 jmp @latY
@negativeX:
 lda deltaX
 eor #$ff
 clc
 adc #1
 sta pTmp
@latY:
 lda moveX,x
 beq @sign
 cmp #1
 beq @positiveY
 lda deltaY
 eor #$ff
 clc
 adc #1
 jmp @sum
@positiveY:
 lda deltaY
@sum:
 clc
 adc pTmp
 sta pTmp
@sign:
 lda #0
 sta latSign
 lda pTmp
 beq @return
 bpl @abs
 inc latSign
 eor #$ff
 clc
 adc #1
@abs:
 sta latAbs
 lda moveX,x
 beq @diagDone
 lda moveY,x
 beq @diagDone
 ; Approximate diagonal projection length 3/4 rather than sqrt(1/2).
 lda latAbs
 lsr a
 lsr a
 sta pTmp
 lda latAbs
 sec
 sbc pTmp
 sta latAbs
@diagDone:
 ldx camGain
 beq @return
 lda #0
@mul:
 clc
 adc latAbs
 dex
 bne @mul
 ldx latSign
 beq @add
 eor #$ff
 clc
 adc #1
@add:
 clc
 adc scrollPan
 ; Signed clamp to fit actual masked overscan, not a postprocess.
 bmi @clampNeg
 cmp #16
 bcc @store
 lda #15
 jmp @store
@clampNeg:
 cmp #$f1
 bcs @store
 lda #$f1
@store:
 sta pTmp
 sec
 sbc scrollPan
 sta latShift
 lda pTmp
 sta scrollPan
@return:
 rts

publishView:
 lda #2
 sta $5104
 lda viewBank
 ora #$80
 sta $5114
 ldx viewSlot
 ; Exactly 14 source view selector bytes per column/row in PRG.
 ; A native indexed absolute load + absolute ExRAM store is 8 cycles
 ; (occasional source-page crossing adds1). No dynamic per-pixel
 ; software drawing, palette upload, or bank crossing in the loop.
 .repeat 576,I
  lda $8000+14*I,x
  sta $5c60+I
 .endrepeat
 rts

.segment "RODATA"
palettes:
.byte $0f,$07,$2d,$17,$0f,$08,$2d,$18,$0f,$01,$2d,$11,$0f,$2d,$00,$10
; Sprite palette1 all black but nontransparent pattern index1.
.byte $0f,$2d,$00,$20,$0f,$0f,$0f,$0f,$0f,$2d,$00,$20,$0f,$2d,$00,$20
headerTiles:
.byte "NESDOOM / ROOM CAMERA LAB       "
.byte "D-PAD MOVE/TURN    START RESET  "
.byte "SOURCE VIEW ATLAS / NATIVE MMC5 "
.assert *-headerTiles=96,error,"header width"
.include "tables.inc"
poseMap:
.incbin "pose-map.bin"
.include "anchors.inc"

.segment "BOOT"
power:
 sei
 lda #3
 sta $5100
 lda #$80
 sta $5114
 lda #$fe
 sta $5116
 lda #$ff
 sta $5117
 lda #0
 sta $5101
 sta $5104
 lda #31
 sta $5127
 lda #$50
 sta $5105
 jmp reset
.segment "VECTORS"
.word nmi,power,irq
.include "banks.inc"
