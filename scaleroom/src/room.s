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
statePtr=$aa
renderPose=$ac
rankLo=$ad
rankHi=$ae
axisIndex=$af
drawbuf=$0300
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
 jsr prepareView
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
 jsr prepareView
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
 lda #128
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
 cmp #160
 bcs @bound
 sta ty
 ; Fixed physical legal bitset, 7 bytes per row. All source
 ; wall/height clearance compiled from original WAD.
 tax
 lda legalRowLo,x
 sta rowptr
 lda legalRowHi,x
 sta rowptr+1
 lda tx
 and #7
 tax
 lda bitMask,x
 sta pTmp
 lda tx
 lsr a
 lsr a
 lsr a
 tay
 lda (rowptr),y
 and pTmp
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
 lda #0
 sta poseId
 ldx yaw
 lda yawIndex,x
 sta viewYaw
 lda yawPan,x
 sta scrollPan
 lda #0
 sta latShift
 sta anchorFlag
 ldx viewYaw
 lda axisForKey,x
 cmp #255
 bne @axis
 jmp @medoid
@axis:
 sta anchorOri
 lda #1
 sta anchorFlag
 lda #255
 sta renderPose
 lda anchorOri
 and #3
 sta axisIndex
 clc
 adc #AXIS_BANK+$80
 sta $5115
 ldx axisIndex
 beq @ax0
 cpx #1
 beq @ax1
 cpx #2
 beq @ax2
 ; Axis3: L=y-x+55, T=214-x-y.
 lda py
 sec
 sbc px
 clc
 adc #55
 sta anchorLong
 lda px
 clc
 adc py
 sta pTmp
 lda #214
 sec
 sbc pTmp
 sta anchorLat
 jmp @run
@ax0:
 lda px
 sta anchorLong
 lda py
 sta anchorLat
 jmp @run
@ax1:
 lda px
 clc
 adc py
 sta anchorLong
 lda py
 sec
 sbc px
 clc
 adc #55
 sta anchorLat
 jmp @run
@ax2:
 lda py
 sta anchorLong
 lda #55
 sec
 sbc px
 sta anchorLat
@run:
 ldx anchorLong
 lda $a000,x
 sta rowptr
 lda $a100,x
 sta rowptr+1
 ldy #0
 lda (rowptr),y
 sta anchorCount
 lda #1
 sta anchorCursor
@find:
 ldy anchorCursor
 lda (rowptr),y
 cmp anchorLat
 bcc @minok
 beq @minok
 jmp @next
@minok:
 iny
 lda (rowptr),y
 cmp anchorLat
 bcs @found
@next:
 lda anchorCursor
 clc
 adc #7
 sta anchorCursor
 dec anchorCount
 bne @find
 ; Actual physical legal map guarantees a cross-section run.
 inc late
 lda #0
 sta viewBank
 sta viewSlot
 rts
@found:
 iny
 lda anchorLat
 sec
 sbc (rowptr),y
 bcc @zero
 tax
 iny
 lda (rowptr),y
 sta anchorBest
 iny
 lda (rowptr),y
 beq @div4
 cmp #1
 beq @div12
 lda roundDiv28,x
 jmp @clamp
@div4:
 lda roundDiv4,x
 jmp @clamp
@div12:
 lda roundDiv12,x
@clamp:
 cmp anchorBest
 bcc @index
 lda anchorBest
 jmp @index
@zero:
 lda #0
@index:
 sta anchorDiff
 ldy anchorCursor
 iny
 iny
 iny
 iny
 iny
 lda (rowptr),y
 clc
 adc anchorDiff
 sta rankLo
 iny
 lda (rowptr),y
 adc #0
 sta rankHi
 ldy #0
 ldx axisIndex
 lda axisXLo,x
 clc
 adc rankLo
 sta rowptr
 lda axisXHi,x
 adc rankHi
 sta rowptr+1
 lda (rowptr),y
 sta camX
 lda axisYLo,x
 clc
 adc rankLo
 sta rowptr
 lda axisYHi,x
 adc rankHi
 sta rowptr+1
 lda (rowptr),y
 sta camY
 ldx anchorOri
 lda axisGainLo,x
 clc
 adc rankLo
 sta rowptr
 lda axisGainHi,x
 adc rankHi
 sta rowptr+1
 lda (rowptr),y
 sta camGain
 lda axisStateLo,x
 clc
 adc rankLo
 sta viewBank
 lda axisStateHi,x
 adc rankHi
 sta viewSlot
 jmp @pan
@medoid:
 lda #MEDOID_BANK+$80
 sta $5115
 ldx py
 lda $a000,x
 sta rowptr
 lda $a100,x
 sta rowptr+1
 ldy #0
@medrun:
 lda (rowptr),y
 cmp px
 bcs @medfound
 iny
 iny
 bne @medrun
@medfound:
 iny
 lda (rowptr),y
 sta renderPose
 tax
 lda MEDOID_X,x
 sta camX
 lda MEDOID_Y,x
 sta camY
 txa
 asl a
 asl a
 asl a
 asl a
 asl a
 ldx viewYaw
 ora nonaxisForKey,x
 sta viewBank
 lda renderPose
 lsr a
 lsr a
 lsr a
 sta viewSlot
 lda viewBank
 clc
 adc #<MEDOID_GAIN
 sta rowptr
 lda viewSlot
 adc #>MEDOID_GAIN
 sta rowptr+1
 ldy #0
 lda (rowptr),y
 sta camGain
@pan:
 jsr lateralPan
 rts

prepareView:
 lda viewBank
 sta statePtr
 lda viewSlot
 clc
 adc #$80
 sta statePtr+1
 ldy #0
 jsr decodeView
 rts

.include "decoder.inc"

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
 ; Prepared native compact selector reconstruction, exactly one
 ; absolute copy per visible native tile. No page-cross penalties.
 .repeat 576,I
  lda drawbuf+I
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
.byte "EXTENDED CORRIDOR / NATIVE MMC5 "
.assert *-headerTiles=96,error,"header width"
.include "scaled-tables.inc"
legalBits:
.incbin "legal-bits.bin"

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
