; NES E1M1 geometric tile-strip renderer. Native NTSC 2A03/PPU, passive MMC5 PRG banking only.
.setcpu "6502"
.include "enemygraph-constants.inc"
.segment "HEADER"
.byte $4e,$45,$53,$1a,64,32,$50,0,0,0,0,0,0,0,0,0
; Public telemetry in internal NES RAM for reproducible, frame-by-frame validation.
nmic=$00
simtick=$01
prevnmi=$02
late=$03
publishing=$04
pubtick=$05
mode=$06      ; 0 title,1 play,2 exit,3 dead
keys=$07
lastkeys=$08
pressed=$09
px=$0a
fx=$0b
py=$0c
fy=$0d
yaw=$0e
hp=$0f
ammo=$10
frags=$11
doors=$12
cool=$13
shots=$14
blocks=$15
hits=$16
rays=$17
rowptr=$18
xphase=$1a
yphase=$1c
htptr=$1e
rdir=$20
sl=$21
err=$22
col=$23
ry=$24
rayleft=$25
wid=$26
mat=$27
dx=$28
dy=$29
tx=$2a
ty=$2b
tf=$2c
ang=$2d
vx8=$2e
vy8=$2f
temps=$30
strptr=$32
oamidx=$34
mob=$35
mdx=$36
mdy=$37
sxsign=$38
sysign=$39
bearing=$3a
screenx=$3b
dist=$3c
basetile=$3d
mx=$3e
my=$3f
mwidth=$40
mheight=$41
target=$42
viscount=$43
attackclk=$44
maxsteps=$45
stepcount=$46
phasekey=$47
nmi_hi=$48
sim_hi=$49
proof=$4a
pub_hi=$4b
games=$4c
mflags=$4d
floU=$4e
floV=$4f
floD=$50
floE=$51
camU=$52
camV=$53
titlepainted=$54
mapbank=$55
jumpL=$56
jumpH=$57
tmpY=$58
tmpX=$59
skipY=$5a
currentFloor=$5b
xc=$5c
xf=$5d
yc=$5e
yf=$5f
cornerX0=$60
cornerX1=$61
cornerY0=$62
cornerY1=$63
rayfloor=$64
rayclass=$65
locceil=$66
eye=$67
calcs=$68
lastAxis=$7a
skipN=$69
skipLo=$6a
skipHi=$6b
sched=$6c
commitOAM=$6d
drawDepth=$6e
projKey=$6f
wallTop=$70
wallBot=$71
oldcol=$72
floor0=$73
ceil0=$74
topIndex=$75
botIndex=$76
physX=$77
physY=$78
camEye=$79
patchCols=$0640
patchIds=$0660
patchIdsHi=$06b0
patchCount=$0680
patchCursor=$0681
patchPhaseX=$0682
patchPhaseY=$0683
prevPhaseX=$0684
prevPhaseY=$0685
lastPatch=$0686
gunCached=$0687
lastColorPair=$0688
colorCol=$0689
attrGroup=$068a
colorCode=$068b
colorPattern=$068c
leftPat=$068d
rightPat=$068e
colorPatternCache=$05e0
colorCodeCache=$05f4
cacheStamp=$068f
blockCacheLo=$0300
blockCacheHi=$0700
blockStamp=$0400
blockRecordLo=$97
blockWindowStart=$98
blockWindowEnd=$99
blockWindowCur=$9a
prevWindowStart=$9b
prevWindowEnd=$9c
enemyNode=$0690
enemyVis=$069c
enemyCursor=$06ae
nextEnemyNode=$06af
colorPtr=$93
patchPtr=$93
stepSeen=$7b
stepRayX=$7c
stepRayY=$7d
stepTmpX=$7e
stepTmpY=$7f
atlasPX=$80
atlasPY=$81
aiLo=$82
aiHi=$83
spanBank=$84
spanStart=$85
spanRead=$87
runEnd=$89
runLo=$8a
runHi=$8b
prevGroup=$8c
cellClass=$8d
dirtyCount=$8e
cacheHits=$8f
crossBank=$90
crossPtr=$91
rayAX=$93
rayAY=$94
faceid0=$95
faceid1=$96
bestK=$97
bestDir=$98
bestX=$99
bestY=$9a
bestMat=$9b
bestSector=$9c
candPtr=$9d
candN=$9f
setsLo=$a0
setsHi=$c0
fdir=$e0
fnorm=$e1
ftanlo=$e2
ftanhi=$e3
fmat=$e4
fsector=$e5
normalD=$e6
ck=$e7
ce=$e8
cc=$e9
crossIdx=$ea
txc=$eb
tyc=$ec
farPossible=$ed
cachedRays=$ee
fallbackRays=$ef
setValid=$f0
lastViewX=$f1
lastViewY=$f2
lastViewYaw=$f3
lastViewDoors=$f4
viewReuse=$f5
prevStatus=$f6
oldHP=$f7
oldAmmo=$f8
oldFrags=$f9
secMask=$fa
secId=$fb
secEnd=$fc
secStart=$fd
rowBank=$0619
rowPage=$061a
rowSlot=$061b
rowLow=$061c
palBank=$0610
palPage=$0611
losCache=$0600
losCX=$060c
losCY=$060d
losDoors=$060e
losTX=$060f
losTY=$0610
losX=$0611
losY=$0612
losE=$0613
losDX=$0614
losDY=$0615
losSX=$0616
losSY=$0617
losResult=$0618
visibleLo=$061d
visibleHi=$061e
lastStateLo=$061f
lastStateHi=$0620
lastAppLo=$0621
lastAppHi=$0622
lastAppMeta=$0623
lastWall=$0624
attrDirty=$0625
nearFirstStart=$06d0
nearFirstMob=$06d1
nearFirstX=$06d2
nearFirstBottom=$06d3
nearFirstWidth=$06d4
nearSavedOam=$06d5
nearSavedMob=$06d6
nearSavedX=$06d7
nearSavedBottom=$06d8
actorWidth=$06d9
actorTop=$06db
actorEnd=$06dd
pickLastBudget=$06df
pickupNearAvail=$063c
pickupFarAvail=$063d
pickupBudget=$063e
wideStart=$06e0
wideTop=$06e1
wideSkip=$06e2
hurtIndex=$06e3
hurtTimer=$06e4
corpseIndex=$06e5
corpsePass=$06e6
targetDist=$06e7
prevCrowd=$06e8
currentCrowd=$06e9
crowdFirst=$06ea
hudFaceState=$06eb
hudColumn=$06ec
hudDigitA=$06ed
hudDigitB=$06ee
localFlag=$06ef
localX=$06f0
localY=$06f1
localRowBank=$06f2
localRowLo=$06f3
localRowHi=$06f4
localFine=$06f5
localDelta=$06f6
lastDeltaBank=$06f7
lastDeltaLo=$06f8
lastDeltaHi=$06f9
deltaValid=$06fa
deltaDecoded=$06fb
localGroup=$06fc
localMixed=$06fd
localSentinels=$06fe
deferredNMI=$0630
overlapLo=$0631
overlapHi=$0632
angularLo=$0600
angularHi=$0700
oam=$0200
display=$0300
zbuf=$0500
; Original unused 32-byte zbuffer repurposed for item state.
pickupAlive=$0500
pickupHere=$0517
pickupCount=$0518
pickupMask=$0633 ; four source item IDs, FF terminator
pickupCursor=$0637
pickLastX=$0638
pickLastY=$0639
pickLastYaw=$063a
pickLastCount=$063b
bestPickup=$051c
bestPickupDist=$051d
itemCursor=$051e
bestPickupScreen=$051f
enemyPrev=$0520
enemyPhase=$052c
actorQX=$0538
actorQY=$0539
actorFX=$053a
actorFY=$053b
actorFineX=$053c
actorFineY=$053d
actorBottom=$053e
actorNearUsed=$053f
raySpan=$0540
rayMeta=$0560 ; low3 mat phase, bits3..5 floor masks, bit7 ledge
stepKey=$0580
prevShape=$05a0
prevMeta=$05c0 ; same low3/ledge, bit6 dirty
attrs=$06b0
alive=$05e8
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
 ; Screen off; palette and nametable are written only by this 6502.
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
 lda #$20
 sta $2006
 lda #0
 sta $2006
 ldx #4
 ldy #0
: sta $2007
 iny
 bne :-
 dex
 bne :-
 ; Pattern tables are ordinary banked cartridge CHR ROM;
 ; no CHR-RAM upload or nonstandard rendering hardware.
 ldx #0
 jsr switch
 jsr fresh
 lda #0
 sta mode
 inc commitOAM
 jsr titleview
 ldx #1
 jsr switch
 jsr sprites
 jsr pickupSprites
 ldx #4
 jsr switch
 jsr vwrite
 jsr vstatic
 jsr gameStatic
 lda #$88 ; NMI on, sprites second pattern table, BG first
 sta $2000
 lda #0
 sta $2005
 sta $2005
 lda #$1e
 sta $2001
loop:
 lda commitOAM
 bne loop
 lda nmic
 sec
 sbc prevnmi
 cmp #1
 bcc loop
 lda nmic
 sta prevnmi
 lda #1
 sta proof
 inc simtick
 bne :+
 inc sim_hi
: ldx #3
 jsr switch
 jsr joy
 jsr logic
 lda #2
 sta proof
 lda mode
 bne :+
 jsr titleview
 ldx #1
 jsr switch
 jmp :++
: jsr render
 lda #7
 sta proof
 lda localFlag
 bne @localFrame
 ldx #1
 jsr switch
 jsr expand
 lda #8
 sta proof
 ldx #1
 jsr switch
 jsr floor
 jmp @drawDone
@localFrame:
 ldx #1
 jsr switch
 lda localMixed
 beq @pureLocal
 jsr expandMixed
 lda #8
 sta proof
 ldx #1
 jsr switch
 jsr floor
 jmp @drawDone
@pureLocal:
 lda #8
 sta proof
@drawDone:
 lda #9
 sta proof
 : lda #3
 sta proof
 lda mode
 cmp #1
 bne :+
 jsr enemyAI
: jsr sprites
 jsr pickupSprites
 lda #4
 sta proof
 ; Only publish on a fresh hit. If work overruns, wait for next frame;
 ; never write into active display or use a stale hit.
: bit $2002
 bvs :-
 ; Sprite zero pins the bottom of the picture. Wait only if render completed early.
 ; No forced blank covers the first-person playfield; the lower 48 scanlines are border.
: bit $2002
 bvc :-
 lda #0
 sta $2001
 inc publishing
 lda #5
 sta proof
 ldx #4
 jsr switch
 jsr vwrite
 lda #6
 sta proof
 dec publishing
 inc commitOAM
 inc pubtick
 bne :+
 inc pub_hi
:
 lda deferredNMI
 beq @nextframe
 lda #0
 sta deferredNMI
 bit $2002
 bpl @missed
 jsr ppuCommit
 lda #10
 sta proof
 jmp @nextframe
@missed:
 inc late
@nextframe:
 jmp loop
nmi:
 pha
 txa
 pha
 tya
 pha
 inc nmic
 bne :+
 inc nmi_hi
: lda publishing
 beq @commit
 inc deferredNMI
 inc overlapLo
 bne @done
 inc overlapHi
 jmp @done
@commit:
 jsr ppuCommit
@done:
 pla
 tay
 pla
 tax
 pla
irq:rti
ppuCommit:
 lda commitOAM
 beq :+
 lda #0
 sta commitOAM
 sta $2003
 lda #2
 sta $4014
: bit $2002
 lda #0
 sta $2005
 sta $2005
 lda mode
 beq @titleNT
 lda #1
 sta $5104
 lda #$8a
 bne @restoreNT
@titleNT:
 lda #0
 sta $5104
 lda #$88
@restoreNT:
 sta $2000
 lda #$1e
 sta $2001
 rts
switch:
 txa
 asl a
 ora #$80
 sta $5114
 ora #1
 sta $5115
 lda #$ff
 sta crossBank
 rts
lowbank:
 txa
 ora #$80
 sta $5114
 rts
crossbank:
 txa
 ora #$80
 sta $5115
 stx crossBank
 rts
joy:
 lda keys
 sta lastkeys
 lda #1
 sta $4016
 sta keys
 lsr a
 sta $4016
: lda $4016
 lsr a
 rol keys
 bcc :-
 lda lastkeys
 eor #$ff
 and keys
 sta pressed
 rts
fresh:
 lda #$ff
 sta atlasPX
 sta atlasPY
 sta lastViewX
 sta lastViewY
 sta lastViewYaw
 sta lastViewDoors
 sta prevPhaseX
 sta prevPhaseY
 sta gunCached
 lda #0
 sta patchCount
 sta localFlag
 sta deltaValid
 sta localMixed
 sta localSentinels
 ; The title buffer writes zero into blockStamp, and power-on RAM
 ; initialization starts cacheStamp at zero. Restarts retain the
 ; stamp, which is advanced on the first actual cell load.
 lda #$ff
 sta losCX
 sta losCY
 sta losDoors
 sta prevStatus
 sta oldHP
 sta oldAmmo
 sta oldFrags
 ldx #39
: sta attrs,x
 dex
 bpl :-
 ldx #7
: sta colorPatternCache,x
 sta colorCodeCache,x
 dex
 bpl :-
 ldx #31
: sta prevShape,x
 sta prevMeta,x
 dex
 bpl :-
 lda #SPAWNX
 sta px
 lda #SPAWNFX
 sta fx
 lda #SPAWNY
 sta py
 lda #SPAWNFY
 sta fy
 lda #SPAWNYAW
 sta yaw
 lda #99
 sta hp
 lda #40
 sta ammo
 lda #0
 sta frags
 sta doors
 sta cool
 sta shots
 sta hits
 sta blocks
 sta maxsteps
 sta attackclk
 sta pickupCount
 lda #$ff
 sta pickupMask
 sta pickupMask+1
 sta pickupMask+2
 sta pickupMask+3
 sta pickLastY
 sta pickupHere
 lda #1
 ldx #PICKCOUNT-1
: sta pickupAlive,x
 dex
 bpl :-
 lda #0
 sta enemyCursor
 sta hurtTimer
 sta currentCrowd
 sta prevCrowd
 lda #$ff
 sta hurtIndex
 sta corpseIndex
 ldx #ENCOUNT-1
: lda enSpawnHP,x
 sta alive,x
 lda enemyOrigin,x
 sta enemyNode,x
 sta enemyPrev,x
 lda #12
 sta enemyPhase,x
 dex
 bpl :-
 rts
logic:
 lda pressed
 and #$10
 beq @active
 lda mode
 cmp #1
 beq @active
 ; Power/reset already initialized the complete title/spawn state.
 ; Only a replay from a completed/dead game requires another fresh.
 cmp #0
 beq :+
 jsr fresh
: lda #1
 sta mode
 inc games
@active:
 lda mode
 cmp #1
 beq :+
 rts
: lda keys
 and #2
 beq :+
 dec yaw
: lda keys
 and #1
 beq :+
 inc yaw
: lda keys
 and #8
 beq :+
 ldx yaw
 jsr move
 jmp @use
: lda keys
 and #4
 beq @use
 lda yaw
 eor #$80
 tax
 jsr move
@use:
 jsr pickupCollect
 lda pressed
 and #$40
 beq @fire
 jsr use
@fire:
 lda hurtTimer
 beq :+
 dec hurtTimer
: lda cool
 beq :+
 dec cool
 bne @done
: lda keys
 and #$80
 beq @done
 lda ammo
 beq @done
 dec ammo
 inc shots
 lda #12
 sta cool
 ldx target
 bmi @done
 lda alive,x
 beq @done
 ; Fixed ten damage per valid displayed-view shot. Source-type
 ; initial health, deliberately reduced deterministic pistol model.
 inc hits
 sec
 sbc #10
 bcs :+
 lda #0
: sta alive,x
 beq @killed
 stx hurtIndex
 lda #7
 sta hurtTimer
 rts
@killed:
 stx corpseIndex
 lda #0
 sta hurtTimer
 inc frags
@done:rts
; Cell read with per-door persistent state. Only four real source door groups.
getcell:
 ldx ty
 lda rowl,x
 sta rowptr
 lda rowh,x
 sta rowptr+1
 ldy tx
 lda (rowptr),y
 bmi @solid
 and #$3f
 tax
 lda ceilH,x
 sec
 sbc floorH,x
 cmp #7
 bcc @wall
 lda floorH,x
 cmp currentFloor
 bcc @pass
 sec
 sbc currentFloor
 cmp #4
 bcs @wall
@pass: lda #0
 rts
@solid:cmp #$c0
 bcc @wall
 and #7
 tax
 lda bits,x
 and doors
 bne @pass
@wall:lda #$80
 rts
; Current exact rasterized floor, used for movement and the camera eye.
getfloor:
 ldx py
 lda rowl,x
 sta rowptr
 lda rowh,x
 sta rowptr+1
 ldy px
 lda (rowptr),y
 bmi @door
 and #$3f
 sta cellClass
 tax
 lda floorH,x
 sta currentFloor
 lda ceilH,x
 sta locceil
 rts
@door:pha
 lda #$ff
 sta cellClass
 pla
 and #7
 tax
 lda doorH,x
 sta currentFloor
 lda #26
 sta locceil
 rts
move:
 stx ang
 jsr getfloor
 ldx ang
 lda py
 sta yc
 lda fy
 sta yf
 clc
 lda fx
 adc mvx,x
 sta xf
 lda px
 adc sgx,x
 sta xc
 jsr boxcheck
 bmi @bx
 lda xc
 sta px
 lda xf
 sta fx
 jmp @y
@bx:inc blocks
@y:ldx ang
 lda px
 sta xc
 lda fx
 sta xf
 clc
 lda fy
 adc mvy,x
 sta yf
 lda py
 adc sgy,x
 sta yc
 jsr boxcheck
 bmi @by
 lda yc
 sta py
 lda yf
 sta fy
 rts
@by:inc blocks
 rts
; 12-world-unit radius box (96/256 of a 32-unit cell).
; Every corner must pass the exact same grid/door/step tests.
boxcheck:
 lda xf
 sec
 sbc #96
 lda xc
 sbc #0
 sta cornerX0
 lda xf
 clc
 adc #96
 lda xc
 adc #0
 sta cornerX1
 lda yf
 sec
 sbc #96
 lda yc
 sbc #0
 sta cornerY0
 lda yf
 clc
 adc #96
 lda yc
 adc #0
 sta cornerY1
 lda cornerX0
 sta tx
 lda cornerY0
 sta ty
 jsr getcell
 bmi @blocked
 lda cornerX1
 cmp cornerX0
 beq @next
 sta tx
 jsr getcell
 bmi @blocked
@next:
 lda cornerY1
 cmp cornerY0
 beq @accept
 sta ty
 jsr getcell
 bmi @blocked
 lda cornerX0
 cmp cornerX1
 beq @accept
 sta tx
 jsr getcell
 bmi @blocked
@accept:lda #0
@blocked:rts
use:
 ; Use the previously displayed collision-grid interaction query,
 ; independent of the newly source-linedef-projected scenery.
 ldx #USEBANK
 jsr lowbank
 lda aiHi
 clc
 adc #$80
 sta rowptr+1
 lda #0
 sta rowptr
 ldy aiLo
 lda (rowptr),y
 beq @restoreMissing
 tax
 lda $8000+USEPTR,x
 sta rowptr
 lda $8100+USEPTR,x
 sta rowptr+1
 lda lastViewYaw
 clc
 adc #1 ; original centre ray index 16
 sta ang
 ldy #0
@run:
 lda (rowptr),y
 cmp ang
 bcs @found
 iny
 iny
 bne @run
@found:
 iny
 lda (rowptr),y
 tax
 lda useSequenceLo,x
 sta temps
 lda useSequenceHi,x
 sta temps+1
 ldx #3
 jsr switch
@doorSeq:
 lda temps
 and #$0f
 beq @ex
 tax
 dex
 lda bits,x
 and lastViewDoors
 beq @selected
 .repeat 4
 lsr temps+1
 ror temps
 .endrepeat
 jmp @doorSeq
@restoreMissing:
 ldx #3
 jsr switch
 jmp @ex
@selected:
 lda px
 sec
 sbc doorCX,x
 jsr absacc
 cmp #6
 bcs @ex
 lda py
 sec
 sbc doorCY,x
 jsr absacc
 cmp #6
 bcs @ex
 lda bits,x
 ora doors
 sta doors
 rts
@ex:
 lda px
 sec
 sbc #EXITX
 jsr absacc
 cmp #3
 bcs @end
 lda py
 sec
 sbc #EXITY
 jsr absacc
 cmp #2
 bcs @end
 lda yaw
 sec
 sbc #128
 jsr absacc
 cmp #32
 bcs @end
 lda #2
 sta mode
@end:rts
absacc:
 bpl :+
 eor #$ff
 clc
 adc #1
: rts
titleview:
 ldx #0
 lda #0
: sta display,x
 sta display+$100,x
 inx
 bne :-
 .repeat 5,R
 ldx #0
: txa
 clc
 adc #(168+16*R)
 sta display+32*(2+R)+8,x
 inx
 cpx #16
 bne :-
 .endrepeat
 ldx #0
: lda subline,x
 beq :+
 sec
 sbc #32
 sta display+32*10+8,x
 inx
 bne :-
: ldx #0
: lda subline2,x
 beq :+
 sec
 sbc #32
 sta display+32*12+9,x
 inx
 bne :-
: rts
; 16 live rays every frame. Four octants collapsed to four signed DDA kernels.
loadSpan:
 lda px
 cmp atlasPX
 bne @load
 lda py
 cmp atlasPY
 bne @load
 rts
@load:
 lda px
 sta atlasPX
 lda py
 sta atlasPY
 lda #$ff
 sta prevWindowStart
 sta prevWindowEnd
 inc cacheStamp
 bne @stampReady
 ; Generation stamps keep cold-cell invalidation constant-cost,
 ; with an explicit full clear on wraparound.
 lda #0
 ldx #63
@clearStamp: sta blockStamp,x
 dex
 bpl @clearStamp
 inc cacheStamp
@stampReady: lda #0
 sta setValid
 ldx #5
 jsr switch
 ldx py
 lda rowl,x
 sta rowptr
 lda rowh,x
 sta rowptr+1
 ldy px
 lda (rowptr),y
 cmp #$ff
 bne :+
 jmp @return
: clc
 adc atlasRowLo,x
 sta aiLo
 lda atlasRowHi,x
 adc #0
 sta aiHi
 ; Row descriptors and fixed-enemy masks use the same compact cell ordinal.
 ldx #6
 jsr switch
 lda #<descBank
 sta rowptr
 lda #>descBank
 clc
 adc aiHi
 sta rowptr+1
 ldy aiLo
 lda (rowptr),y
 sta rowBank
 lda #<descSlot
 sta rowptr
 lda #>descSlot
 clc
 adc aiHi
 sta rowptr+1
 lda (rowptr),y
 sta rowSlot
 lda #<losVisible
 sta rowptr
 lda #>losVisible
 clc
 adc aiHi
 sta rowptr+1
 ldy aiLo
 lda (rowptr),y
 tay
 lda #0
 sta visibleLo
 sta visibleHi
.repeat ENMASKBYTES,B
 lda losVisible+ENMASKBASE+B*256,y
 sta enemyVis+B
 ora visibleLo
 sta visibleLo
.endrepeat
 jsr pickupLoad
 ldx #6
 jsr switch ; restore descriptor bank for dense palette lookup
 lda rowBank
 bmi @dense
 ; Compressed row: 64 16-bit block IDs (128 bytes), in the
 ; high bank while the dictionary is switched independently below.
 lda rowSlot
 lsr a
 ora #$a0
 sta rowPage
 lda #0
 ror a
 sta rowLow
 jmp @ready
@dense:
 ; Heavy neighborhoods use the already qualified direct rows plus
 ; one 512-byte local vocabulary, avoiding cold block decode cost.
 lda rowSlot
 ora #$80
 sta rowPage
 lda #0
 sta rowLow
 sta rowptr
 lda rowBank
 and #$7f
 sec
 sbc #DIRECTBASE
 pha
 lsr a
 lsr a
 lsr a
 clc
 adc #>denseGroup
 sta rowptr+1
 pla
 asl a
 asl a
 asl a
 asl a
 asl a
 ora rowSlot
 tay
 lda (rowptr),y
 tay
 lda denseBanks,y
 sta palBank
 lda densePages,y
 sta palPage
@ready:
 inc setValid
@return:rts
prepareSets:
 jsr loadSpan
 lda setValid
 bne @valid
 ldx #31
 lda #0
: sta setsLo,x
 sta setsHi,x
 dex
 bpl :-
 rts
@valid:
 lda rowBank
 bpl :+
 jmp @dense
: tax
 jsr crossbank
 lda rowLow
 sta crossPtr
 lda rowPage
 sta crossPtr+1
 ; Preload the contiguous angular window one block at a time.
 ; A one-angle turn only brings one new block into the viewport;
 ; subsequent column sampling reads ordinary internal CPU RAM.
 lda yaw
 clc
 adc #233
 lsr a
 lsr a
 sta blockWindowStart
 lda yaw
 clc
 adc #23
 lsr a
 lsr a
 sta blockWindowEnd
 lda blockWindowStart
 cmp prevWindowStart
 bne @prefetch
 lda blockWindowEnd
 cmp prevWindowEnd
 bne :+
 jmp @sample
:
@prefetch:
 lda blockWindowStart
 sta prevWindowStart
 sta blockWindowCur
 lda blockWindowEnd
 sta prevWindowEnd
@block:
 ldx blockWindowCur
 lda blockStamp,x
 cmp cacheStamp
 beq @blockNext
 txa
 asl a
 tay
 lda (crossPtr),y
 sta blockRecordLo
 iny
 lda (crossPtr),y
 tay
 lda blockBank,y
 sta $5114
 lda blockPage,y
 sta spanRead+1
 lda @blockJumpLo,y
 sta jumpL
 lda @blockJumpHi,y
 sta jumpH
 lda blockWindowCur
 asl a
 asl a
 tax
 jmp (jumpL)
@blockDecoded:
 ldx blockWindowCur
 lda cacheStamp
 sta blockStamp,x
@blockNext:
 lda blockWindowCur
 cmp blockWindowEnd
 beq @sample
 clc
 adc #1
 and #63
 sta blockWindowCur
 jmp @block
@sample:
 ldx #0
@next:
 lda yaw
 clc
 adc rayoff,x
 tay
 lda blockCacheLo,y
 sta setsLo,x
 lda blockCacheHi,y
 sta setsHi,x
 inx
 cpx #32
 bne @next
 rts
@dense:
 and #$7f
 tax
 jsr lowbank
 ldx palBank
 jsr crossbank
 lda #0
 sta spanRead
 sta crossPtr
 lda rowPage
 sta spanRead+1
 lda palPage
 sta crossPtr+1
 ldx #0
@direct:
 lda yaw
 clc
 adc rayoff,x
 tay
 lda (spanRead),y
 tay
 lda (crossPtr),y
 sta setsLo,x
 inc crossPtr+1
 lda (crossPtr),y
 sta setsHi,x
 dec crossPtr+1
 inx
 cpx #32
 bne @direct
 rts
.include "run-decode.inc"

; Source-linedef patch: centre plus four 2D quarter-cell origins.
; Select among sampled static source rays by actual fixed-point position.
; X = high record group, Y = low index; result faceid0:faceid1.
; Not an exact continuous field or a full-frame cache.
resolvePatch:
 lda patchBank,x
 sta $5114
 lda patchPage,x
 sta patchPtr+1
 lda #0
 sta patchPtr
 lda patchPhaseX
 cmp #3
 bcc @corner
 cmp #5
 bcs @corner
 lda patchPhaseY
 cmp #3
 bcc @corner
 cmp #5
 bcs @corner
 lda #0
 beq @phase
@corner:
 lda patchPhaseY
 lsr a
 lsr a
 asl a
 sta cc
 lda patchPhaseX
 lsr a
 lsr a
 clc
 adc cc
 clc
 adc #1
@phase:
 clc
 adc patchPtr+1
 sta patchPtr+1
 lda (patchPtr),y
 sta faceid0
 lda patchPtr+1
 clc
 adc #5
 sta patchPtr+1
 lda (patchPtr),y
 sta faceid1
 rts
appendPatch:
 ldy patchCount
 txa
 sta patchCols,y
 lda lastStateLo
 sta patchIds,y
 lda lastStateHi
 and #$3f
 sta patchIdsHi,y
 inc patchCount
 rts
refreshPatches:
 lda patchPhaseX
 cmp prevPhaseX
 bne @check
 lda patchPhaseY
 cmp prevPhaseY
 bne @check
 rts
@check:
 lda patchCount
 bne :+
 rts
:
 ldx #METABASE
 jsr crossbank
 ldx #0
 stx patchCursor
@loop:
 ldx patchCursor
 cpx patchCount
 bcc :+
 rts
: ldy patchIds,x
 lda patchIdsHi,x
 tax
 jsr resolvePatch
 ldx patchCursor
 lda patchCols,x
 tax
 lda faceid0
 cmp raySpan,x
 bne @update
 lda faceid1
 cmp stepKey,x
 beq @next
@update:
 lda #0
 sta viewReuse
 lda faceid0
 sta raySpan,x
 tay
 lda faceid1
 sta stepKey,x
 clc
 adc #$a0
 sta crossPtr+1
 lda #0
 sta crossPtr
 lda (crossPtr),y
 sta rayMeta,x
@next:
 inc patchCursor
 jmp @loop
render:
 jsr getfloor
 lda doors
 and #$fe
 beq :+
 jmp @globalDraw
:
 lda px
 sec
 sbc #70
 cmp #7
 bcc :+
 jmp @globalDraw
:
 asl a
 asl a
 sta localX
 lda fx
 lsr a
 lsr a
 lsr a
 lsr a
 lsr a
 lsr a
 clc
 adc localX
 sec
 sbc #2
 cmp #26
 bcs @globalDraw
 sta localX
 lda py
 sec
 sbc #13
 cmp #4
 bcs @globalDraw
 asl a
 asl a
 sta localY
 lda fy
 lsr a
 lsr a
 lsr a
 lsr a
 lsr a
 lsr a
 clc
 adc localY
 sta localY
 ldx #95
 jsr crossbank
 jsr localFind
 bcc @globalDraw
 jsr loadSpan
 ldx #95
 jsr crossbank
 jsr localDraw
 lda localSentinels
 bne @mix
 lda #0
 sta localMixed
 rts
@mix:
 lda #1
 sta localMixed
 ; Local sparse cache is in a global block-cache region. Sampled
 ; original ray states may be reused only when its stamp is valid.
 lda deltaValid
 beq :+
 lda #0
 sta deltaValid
 lda #$ff
 sta atlasPX
 sta atlasPY
: lda fx
 lsr a
 lsr a
 lsr a
 lsr a
 lsr a
 sta patchPhaseX
 lda fy
 lsr a
 lsr a
 lsr a
 lsr a
 lsr a
 sta patchPhaseY
 jsr prepareSets
 lda #<@mixedColumn
 sta jumpL
 lda #>@mixedColumn
 sta jumpH
 jmp @resolverSetup
@globalDraw:
 lda localFlag
 beq @original
 lda #0
 sta localFlag
 sta deltaValid
 sta localMixed
 sta localSentinels
 lda #$ff
 sta lastViewX
 sta atlasPX
 sta atlasPY
 ldx #31
: sta prevShape,x
 sta prevMeta,x
 dex
 bpl :-
@original:
 lda fx
 lsr a
 lsr a
 lsr a
 lsr a
 lsr a
 sta patchPhaseX
 lda fy
 lsr a
 lsr a
 lsr a
 lsr a
 lsr a
 sta patchPhaseY
 lda #4
 sta vx8
 sta vy8
 lda #0
 sta cacheHits
 sta dirtyCount
 sta cachedRays
 sta fallbackRays
 sta viewReuse
 lda #32
 sta rays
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
 inc viewReuse
 lda #32
 sta cacheHits
 sta cachedRays
 jsr refreshPatches
 lda patchPhaseX
 sta prevPhaseX
 lda patchPhaseY
 sta prevPhaseY
 rts
@new:
 lda patchPhaseX
 sta prevPhaseX
 lda patchPhaseY
 sta prevPhaseY
 lda px
 sta lastViewX
 lda py
 sta lastViewY
 lda yaw
 sta lastViewYaw
 lda doors
 sta lastViewDoors
 jsr prepareSets
 lda #<@column
 sta jumpL
 lda #>@column
 sta jumpH
@resolverSetup:
 ldx #METABASE
 jsr crossbank
 lda #0
 sta col
 sta rays
 sta patchCount
 lda #$ff
 sta crossBank
 sta lastStateHi
 jmp (jumpL)
@mixedColumn:
 ldx col
 lda stepKey,x
 cmp #$ff
 beq @column
 jmp @colDone
@column:
 ldx col
 lda setsLo,x
 cmp lastStateLo
 bne @resolve
 lda setsHi,x
 cmp lastStateHi
 bne @resolve
 lda lastAppLo
 sta raySpan,x
 lda lastAppHi
 sta stepKey,x
 lda lastAppMeta
 sta rayMeta,x
 lda lastPatch
 beq :+
 jsr appendPatch
: jmp @colDone
@resolve:
 lda #0
 sta lastPatch
 lda #$ff
 sta fdir ; selected gate ID (or 255)
 lda setsLo,x
 sta lastStateLo
 sta faceid0
 lda setsHi,x
 sta lastStateHi
 sta faceid1
 and #$c0
 cmp #$40
 bne @normalState
 inc lastPatch
 jsr appendPatch
 lda lastStateLo
 tay
 lda lastStateHi
 and #$3f
 tax
 jsr resolvePatch
 jmp @profile
@normalState:
 lda faceid1
 bmi :+
 jmp @profile
: and #$40
 bne @multiGate
 ; Single gate: 256-aligned fields. No per-ray multiply/address carry.
 lda faceid1
 and #$0f
 tax
 lda singleBank,x
 sta $5114
 lda singlePage,x
 sta candPtr+1
 lda #0
 sta candPtr
 ldy faceid0
 lda (candPtr),y
 and doors
 bne @openOne
 inc candPtr+1
 lda (candPtr),y
 sta fdir
 inc candPtr+1
 bne @getOne
@openOne:
 lda candPtr+1
 clc
 adc #4
 sta candPtr+1
@getOne:
 lda (candPtr),y
 sta faceid0
 inc candPtr+1
 lda (candPtr),y
 sta faceid1
 jmp @profile
@multiGate:
 ; Rare multi-door rays retain exact ordered gate selection.
 lda faceid0
 sta candPtr
 lda faceid1
 and #3
 ora #$80
 sta candPtr+1
 ldx #MULTIBANK
 jsr lowbank
 ldy #0
 lda (candPtr),y
 pha
 inc candPtr+1
 inc candPtr+1
 inc candPtr+1
 inc candPtr+1
 lda (candPtr),y
 sta candPtr+1
 pla
 sta candPtr
 ldy #0
 lda (candPtr),y
 sta faceid0
 iny
 lda (candPtr),y
 sta faceid1
 iny
 lda (candPtr),y
 sta candN
 iny
@gate:
 lda candN
 beq @profile
 lda (candPtr),y
 sta cc
 and doors
 beq @closed
 iny
 iny
 iny
 dec candN
 jmp @gate
@closed:
 lda cc
 ldx #0
: lsr a
 bcs :+
 inx
 jmp :-
: stx fdir
 iny
 lda (candPtr),y
 sta faceid0
 iny
 lda (candPtr),y
 sta faceid1
@profile:
 ldx col
 lda faceid0
 sta raySpan,x
 sta lastAppLo
 tay
 lda faceid1
 and #$1f
 sta stepKey,x
 sta lastAppHi
 clc
 adc #$a0
 sta crossPtr+1
 lda #0
 sta crossPtr
 lda (crossPtr),y
 sta rayMeta,x
 sta lastAppMeta
@colDone:
 inc rays
 inc cachedRays
 inc col
 lda col
 cmp #32
 beq :+
 jmp (jumpL)
: rts
; Draw a column's discrete tile-span identity only when needed. Near ledge
; overlay is a stored geometric row interval, not a prerecorded picture.
expand:
 lda viewReuse
 beq :+
 rts
: ldx #OUTERBASE
 jsr crossbank
 lda #0
 sta crossPtr
 ldx #0
@loop:
 lda prevShape,x
 cmp raySpan,x
 bne @refill
 lda prevMeta,x
 and #$3f
 cmp stepKey,x
 bne @refill
 inc cacheHits
 lda prevMeta,x
 and #$bf
 sta prevMeta,x
 jmp @next
@refill:
 lda raySpan,x
 sta prevShape,x
 lda stepKey,x
 ora #$40
 sta prevMeta,x
 inc dirtyCount
 ; All three rows indexed by an exact shared triple. The one bank
 ; stays mapped, regardless of which appearance IDs are visible.
 lda stepKey,x
 clc
 adc #$a0
 sta crossPtr+1
 ldy raySpan,x
 lda (crossPtr),y
 tay
 lda $a000+BOTTOMBASE,y
 sta display+416,x
 lda $a100+BOTTOMBASE,y
 sta display+448,x
 lda $a200+BOTTOMBASE,y
 sta display+480,x
@next:
 inx
 cpx #32
 bne @loop
 rts

; Mixed source/local frame: original bottom selectors only for
; live geometric fallback rays. Local bottoms already emitted.
expandMixed:
 lda viewReuse
 beq :+
 rts
: ldx #OUTERBASE
 jsr crossbank
 lda #0
 sta crossPtr
 ldx #0
@loop:
 lda stepKey,x
 cmp #32
 bcs @next
 lda prevShape,x
 cmp raySpan,x
 bne @refill
 lda prevMeta,x
 and #$3f
 cmp stepKey,x
 bne @refill
 inc cacheHits
 lda prevMeta,x
 and #$bf
 sta prevMeta,x
 jmp @next
@refill:
 lda raySpan,x
 sta prevShape,x
 lda stepKey,x
 ora #$40
 sta prevMeta,x
 inc dirtyCount
 ; All three rows indexed by an exact shared triple. The one bank
 ; stays mapped, regardless of which appearance IDs are visible.
 lda stepKey,x
 clc
 adc #$a0
 sta crossPtr+1
 ldy raySpan,x
 lda (crossPtr),y
 tay
 lda $a000+BOTTOMBASE,y
 sta display+416,x
 lda $a100+BOTTOMBASE,y
 sta display+448,x
 lda $a200+BOTTOMBASE,y
 sta display+480,x
@next:
 inx
 cpx #32
 bne @loop
 rts

floor:
 lda fx
 sta camU
 lda fy
 sta camV
.macro floorTexture R
 lda floV
 and #$f0
 ora shiftr4,x
 tay
 lda .ident(.sprintf("exFloor%d",R)),y
 sta temps
.endmacro
.macro floorApply R,I
 lda display+32*(R-2)+I
 and #$c0
 ora temps
 tay
 lda .ident(.sprintf("exFloorApply%d",R)),y
 sta display+32*(R-2)+I
.endmacro
.macro floorSample R,I
.local first,step
 ; Exact source selector: the first occupancy test is never repeated.
 ; X retains floU throughout the entire row; floor texture and palette
 ; table results are the original exact composition for either column.
 lda rayMeta+2*I
 and #(1<<(R-12))
 bne first
 lda rayMeta+2*I+1
 and #(1<<(R-12))
 beq step
 floorTexture R
 floorApply R,2*I+1
 jmp step
first:
 floorTexture R
 floorApply R,2*I
 lda rayMeta+2*I+1
 and #(1<<(R-12))
 beq step
 floorApply R,2*I+1
step:
 .if I<>15
 txa
 clc
 adc floD
 tax
 clc
 lda floV
 adc floE
 sta floV
 .endif
.endmacro
.macro floorrow R,U,V,D,E
 ldy yaw
 clc
 lda U,y
 adc camU
 tax
 clc
 lda V,y
 adc camV
 sta floV
 lda D,y
 asl a
 sta floD
 lda E,y
 asl a
 sta floE
 .repeat 16,I
  floorSample R,I
 .endrepeat
.endmacro
 floorrow 16,floor1U,floor1V,floor1D,floor1E
 floorrow 17,floor2U,floor2V,floor2D,floor2E
 ldx #32
 rts
; One static pickup visibility-mask ID and one original item ID per
; cell in a dedicated bank, followed by the compact dictionary.
; Collection is live and performed only at the correct source cell.
pickupLoad:
 ldx #PICKUPBANK
 jsr lowbank
 lda #0
 sta rowptr
 lda aiHi
 clc
 adc #$80
 sta rowptr+1
 ldy aiLo
 lda (rowptr),y
 tax
 lda $8000+PICKTABLEBASE,x
 sta pickupMask
 lda $8000+PICKTABLEBASE+256,x
 sta pickupMask+1
 lda $8000+PICKTABLEBASE+512,x
 sta pickupMask+2
 lda $8000+PICKTABLEBASE+768,x
 sta pickupMask+3
 lda aiHi
 clc
 adc #$80+(PICKSTRIDE/256)
 sta rowptr+1
 lda (rowptr),y
 sta pickupHere
pickupCollect:
 ldx pickupHere
 bmi @pcDone
 lda pickupAlive,x
 beq @pcDone
 lda px
 cmp pickX,x
 bne @pcDone
 lda py
 cmp pickY,x
 bne @pcDone
 lda pickKind,x
 cmp #3
 bcs @ammo
 lda hp
 cmp #99
 bcs @pcDone
 clc
 adc pickAmount,x
 cmp #100
 bcc :+
 lda #99
: sta hp
 jmp @taken
@ammo:
 lda ammo
 cmp #99
 bcs @pcDone
 clc
 adc pickAmount,x
 cmp #100
 bcc :+
 lda #99
: sta ammo
@taken:
 lda #0
 sta pickupAlive,x
 inc pickupCount
@pcDone:
 rts

; At most four precomputed source-visible candidate items in a cell.
; Project nearest alive candidate actually within current yaw FOV.
; OAM slots60..63 are independent of gun and enemy metasprites.
pickupSpriteBudget:
 ; Near item spans scanlines145..160: maximum 6 gun sprites.
 ; Far item spans121..128: maximum 3 gun sprites, plus 2 if firing.
 lda #2
 sta pickupNearAvail
 lda #5
 ldx cool
 cpx #8
 bcc :+
 lda #3
: sta pickupFarAvail
 ldx #0
@actor:
 lda actorWidth,x
 beq @next
 lda actorTop,x
 cmp #161
 bcs @far
 lda actorEnd,x
 cmp #146
 bcc @far
 lda pickupNearAvail
 sec
 sbc actorWidth,x
 bcs :+
 lda #0
: sta pickupNearAvail
@far:
 lda actorTop,x
 cmp #129
 bcs @next
 lda actorEnd,x
 cmp #122
 bcc @next
 lda pickupFarAvail
 sec
 sbc actorWidth,x
 bcs :+
 lda #0
: sta pickupFarAvail
@next:
 inx
 cpx #2
 bne @actor
 lda pickupFarAvail
 asl a
 asl a
 asl a
 ora pickupNearAvail
 sta pickupBudget
 rts
pickupSprites:
 lda mode
 cmp #1
 beq @active
 lda #$ff
 sta pickLastY
 sta oam+240
 sta oam+244
 sta oam+248
 sta oam+252
 rts
@active:
 jsr pickupSpriteBudget
 ; The previous sprite is exact for the unchanged snapped origin, yaw
 ; and item-state revision. Keep its OAM bytes without reprojection.
 lda px
 cmp pickLastX
 bne @redraw
 lda py
 cmp pickLastY
 bne @redraw
 lda yaw
 cmp pickLastYaw
 bne @redraw
 lda pickupCount
 cmp pickLastCount
 bne @redraw
 lda pickupBudget
 cmp pickLastBudget
 bne @redraw
 rts
@redraw:
 lda pickupBudget
 sta pickLastBudget
 lda px
 sta pickLastX
 lda py
 sta pickLastY
 lda yaw
 sta pickLastYaw
 lda pickupCount
 sta pickLastCount
 lda #$ff
 sta oam+240
 sta oam+244
 sta oam+248
 sta oam+252
 lda pickupMask
 bpl :+
 rts
: lda #$ff
 sta bestPickup
 lda #32
 sta bestPickupDist
 ldx #0
@pickLoop:
 stx pickupCursor
 lda pickupMask,x
 bpl :+
 jmp @pickDone
: tax
 stx itemCursor
 lda pickupAlive,x
 bne :+
 jmp @pickNext
:
 lda px
 asl a
 clc
 adc #1
 sta temps
 lda pickQX,x
 sec
 sbc temps
 sta sxsign
 jsr absacc
 cmp #32
 bcc :+
 jmp @pickNext
: sta mdx
 lda py
 asl a
 clc
 adc #1
 sta temps
 lda pickQY,x
 sec
 sbc temps
 sta sysign
 jsr absacc
 cmp #32
 bcc :+
 jmp @pickNext
: sta mdy
 cmp mdx
 bcs :+
 lda mdx
: cmp bestPickupDist
 bcc :+
 jmp @pickNext
: cmp #1
 bcs :+
 jmp @pickNext
: sta dist
 lda mdy
 lsr a
 lsr a
 lsr a
 clc
 adc #>polar
 sta htptr+1
 lda #0
 sta htptr
 lda mdy
 and #7
 asl a
 asl a
 asl a
 asl a
 asl a
 ora mdx
 tay
 lda (htptr),y
 ldx sxsign
 bpl :+
 eor #$ff
 clc
 adc #129
: ldx sysign
 bpl :+
 eor #$ff
 clc
 adc #1
: sec
 sbc yaw
 sta bearing
 jsr absacc
 cmp #23
 bcc :+
 jmp @pickNext
:
 lda dist
 sta bestPickupDist
 lda itemCursor
 sta bestPickup
 lda bearing
 asl a
 asl a
 clc
 adc bearing
 clc
 adc #124
 sta bestPickupScreen
@pickNext:
 ldx pickupCursor
 inx
 cpx #4
 beq @pickDone
 jmp @pickLoop
@pickDone:
 ldx bestPickup
 bpl :+
 rts
:
 lda #240
 sta oamidx
 lda pickKind,x
 cmp #3
 bcc :+
 lda #3
 bne :++
: lda #1
: sta mflags
 lda bestPickupDist
 cmp #10
 bcs @smallPickup
 lda pickupNearAvail
 beq @noPickup
 cmp #2
 bcc @nearSingle
 lda #2
 sta mwidth
 sta mheight
 lda #144
 sta my
 lda bestPickupScreen
 sec
 sbc #8
 sta mx
 lda pickKind,x
 asl a
 asl a
 clc
 adc #192
 sta basetile
 jmp meta
@nearSingle:
 lda #152
 jmp @oneTile
@smallPickup:
 lda pickupFarAvail
 beq @noPickup
 lda #120
@oneTile:
 sta my
 lda #1
 sta mwidth
 sta mheight
 lda bestPickupScreen
 sec
 sbc #4
 sta mx
 lda pickKind,x
 clc
 adc #212
 sta basetile
 jmp meta
@noPickup: rts

; Source-grid LOS for the 12 fixed enemies, baked at the same
; snapped cell centre as the view. No visible pair crosses a door
; in this map; converter asserts that property. Hidden/distant
; pairs are never displayed, aimed at or allowed to deal damage.
enemySight:
 ldx mob
 ldy enemyNode,x
 jsr nodeVisible
 bmi @hidden
 ldx mob
 lda enemyPhase,x
 cmp #12
 bcs @shown
 ldy enemyPrev,x
 jmp nodeVisible
@shown: lda #1
@hidden: rts
nodeVisible:
 ldx nodeByte,y
 lda enemyVis,x
 and nodeBit,y
 bne @yes
 lda #$80
 rts
@yes: lda #1
 rts

; One monster's legal local pursuit choice per simulation tick. Each
; enemy can move no more than 16 source units per decision (5Hz for 12).
; No prerecorded path; select a legal neighboring node that reduces
; live Manhattan distance and remains in conservative current LOS.
enemyAI:
 ldx #ENCOUNT-1
@advance:
 lda alive,x
 beq :+
 lda enemyPhase,x
 cmp #12
 bcs :+
 inc enemyPhase,x
: dex
 bpl @advance
 inc enemyCursor
 lda enemyCursor
 cmp #ENCOUNT
 bcc :+
 lda #0
 sta enemyCursor
: tax
 lda alive,x
 bne :+
 rts
: ldy enemyNode,x
 jsr nodeVisible
 bpl :+
 rts
: ldx enemyCursor
 ldy enemyNode,x
 lda px
 asl a
 sta temps
 lda fx
 bpl :+
 inc temps
: lda temps
 sec
 sbc nodeQX,y
 sta sxsign
 jsr absacc
 sta mdx
 lda py
 asl a
 sta temps
 lda fy
 bpl :+
 inc temps
: lda temps
 sec
 sbc nodeQY,y
 sta sysign
 jsr absacc
 sta mdy
 clc
 adc mdx
 cmp #4
 bcs :+
 rts ; avoid moving directly into the player
: lda mdx
 cmp mdy
 bcc @verticalFirst
 jsr aiHorizontal
 cmp #$ff
 bne @candidate
 jsr aiVertical
 jmp @candidate
@verticalFirst:
 jsr aiVertical
 cmp #$ff
 bne @candidate
 jsr aiHorizontal
@candidate:
 cmp #$ff
 bne :+
 rts
: sta nextEnemyNode
 tay
 jsr nodeVisible
 bpl :+
 rts
: ; Avoid occupying another live monster's position. All looked-up
 ; edges are independently collision/clearance/source-line checked.
 ldy nextEnemyNode
 lda nodeQX,y
 sta mdx
 lda nodeQY,y
 sta mdy
 ldx #0
@occupied:
 cpx enemyCursor
 beq @other
 lda alive,x
 beq @other
 ldy enemyNode,x
 jsr occupiedNode
 bcs @rejectMove
 lda enemyPhase,x
 cmp #12
 bcs @other
 ldy enemyPrev,x
 jsr occupiedNode
 bcc @other
@rejectMove:
 rts
@other:
 inx
 cpx #ENCOUNT
 bne @occupied
 ldx enemyCursor
 lda enemyNode,x
 sta enemyPrev,x
 lda nextEnemyNode
 sta enemyNode,x
 lda #0
 sta enemyPhase,x
 rts
occupiedNode:
 lda nodeQX,y
 sec
 sbc mdx
 jsr absacc
 cmp #2
 bcs @clear
 lda nodeQY,y
 sec
 sbc mdy
 jsr absacc
 cmp #2
 bcs @clear
 sec
 rts
@clear: clc
 rts
aiHorizontal:
 ldx enemyCursor
 ldy enemyNode,x
 lda sxsign
 beq @noedge
 bmi @west
 lda nodeEast,y
 rts
@west: lda nodeWest,y
 rts
@noedge: lda #$ff
 rts
aiVertical:
 ldx enemyCursor
 ldy enemyNode,x
 lda sysign
 beq @noedge
 bmi @north
 lda nodeSouth,y
 rts
@north: lda nodeNorth,y
 rts
@noedge: lda #$ff
 rts

sprites:
 ; A sustained two-actor lower-band crowd keeps its previous
 ; exact narrow representation, instead of drawing wide then erasing
 ; and re-emitting the same first actor every frame. A newly absent
 ; second actor may leave the first narrow for one callback.
 lda currentCrowd
 sta prevCrowd
 lda #0
 sta currentCrowd
 ; Keep marker in slot zero; remaining slots get only live, projected content.
 lda #$ff
.repeat 24,I
 sta oam+(I+36)*4
.endrepeat
 lda #175
 sta oam
 lda #0
 sta oam+1
 lda #$20
 sta oam+2
 lda #248
 sta oam+3
 lda #144
 sta oamidx
 lda #$ff
 sta target
 sta targetDist
 lda #0
 sta corpsePass
 sta viscount
 sta actorWidth
 sta actorWidth+1
 lda mode
 cmp #1
 bne :+
 jmp @activeSprites
:
 ; Gun is fixed in slots 25..59; hide it only on transition.
 lda gunCached
 cmp #2
 beq :+
 lda #$ff
.repeat 39,I
 sta oam+(1+I)*4
.endrepeat
 lda #2
 sta gunCached
: rts
@activeSprites:
 lda attackclk
 beq :+
 dec attackclk
: lda visibleLo
 ora visibleHi
 bne :+
 jmp gunDraw
: lda px
 asl a
 sta actorQX
 lda fx
 bpl :+
 inc actorQX
: lda fx
 lsr a
 lsr a
 lsr a
 lsr a
 lsr a
 and #3
 sta actorFX
 lda py
 asl a
 sta actorQY
 lda fy
 bpl :+
 inc actorQY
: lda fy
 lsr a
 lsr a
 lsr a
 lsr a
 lsr a
 and #3
 sta actorFY
 lda #0
 sta actorNearUsed
 sta nearFirstWidth
 ldx #0
mobloop:
 stx mob
 lda alive,x
 bne :+
 lda corpsePass
 bne :+
 jmp mobnext
: ; The immutable per-cell sight mask includes the exact earlier
 ; 17-cell range rejection. Filter first, before any polar projection.
 jsr enemySight
 bpl :+
 jmp mobnext
: ldx mob
 ldy enemyNode,x
 lda nodeQX,y
 sec
 sbc actorQX
 sta sxsign
 jsr absacc
 cmp #32
 bcc :+
 jmp mobnext
: sta mdx
 lda nodeQY,y
 sec
 sbc actorQY
 sta sysign
 jsr absacc
 cmp #32
 bcc :+
 jmp mobnext
: sta mdy
 ; Very far actors retain the old half-cell angular accuracy to avoid
 ; signed-byte overflow. Nearby physical interpolation is sampled at
 ; four-source-unit precision, then normalized into the polar table.
 lda mdx
 ora mdy
 cmp #30
 bcc :+
 jmp @farActor
:
 lda sxsign
 asl a
 asl a
 sec
 sbc actorFX
 sta actorFineX
 lda sysign
 asl a
 asl a
 sec
 sbc actorFY
 sta actorFineY
 ldx mob
 ldy enemyPrev,x
 lda nodeQX,y
 ldy enemyNode,x
 sec
 sbc nodeQX,y
 beq @fineY
 bmi @minusX
 ldy enemyPhase,x
 lda actorFineX
 clc
 adc phaseRemain4,y
 jmp @setX
@minusX:
 ldy enemyPhase,x
 lda actorFineX
 sec
 sbc phaseRemain4,y
@setX:
 sta actorFineX
@fineY:
 ldx mob
 ldy enemyPrev,x
 lda nodeQY,y
 ldy enemyNode,x
 sec
 sbc nodeQY,y
 beq @fineDone
 bmi @minusY
 ldy enemyPhase,x
 lda actorFineY
 clc
 adc phaseRemain4,y
 jmp @setY
@minusY:
 ldy enemyPhase,x
 lda actorFineY
 sec
 sbc phaseRemain4,y
@setY:
 sta actorFineY
@fineDone:
 lda actorFineX
 sta sxsign
 jsr absacc
 sta mdx
 lda actorFineY
 sta sysign
 jsr absacc
 sta mdy
 cmp mdx
 bcs :+
 lda mdx
: clc
 adc #2
 lsr a
 lsr a
 sta dist
@normalize:
 lda mdx
 ora mdy
 cmp #32
 bcc @project
 lsr mdx
 lsr mdy
 jmp @normalize
@farActor:
 lda mdy
 cmp mdx
 bcs :+
 lda mdx
: sta dist
@project:
 lda mdy
 lsr a
 lsr a
 lsr a
 clc
 adc #>polar
 sta htptr+1
 lda #0
 sta htptr
 lda mdy
 and #7
 asl a
 asl a
 asl a
 asl a
 asl a
 ora mdx
 tay
 lda (htptr),y
 ldx sxsign
 bpl :+
 eor #$ff
 clc
 adc #129
: ldx sysign
 bpl :+
 eor #$ff
 clc
 adc #1
: sec
 sbc yaw
 sta bearing
 jsr absacc
 cmp #23
 bcc :+
 jmp mobnext
: lda bearing
 asl a ; 5px/bearing unit near center. Scale before distance check.
 asl a
 clc
 adc bearing
 clc
 adc #124
 sta screenx
 lda corpsePass
 beq :+
 jmp @draw
: lda bearing
 jsr absacc
 cmp #4
 bcs :+
 lda dist
 cmp targetDist
 bcs :+
 sta targetDist
 lda mob
 sta target
: lda dist
 cmp #18
 bcs @draw
 lda attackclk
 bne @draw
 lda #90
 sta attackclk
 lda hp
 sec
 sbc #4
 bcs :+
 lda #0
: sta hp
 bne @draw
 lda #3
 sta mode
@draw:
 lda viscount
 cmp #2
 bcc :+
 jmp mobnext
:
 inc viscount
 ldx mob
 ldy enemyNode,x
 lda enemyPhase,x
 cmp #6
 bcs :+
 ldy enemyPrev,x
: lda nodeFloor,y
 sta temps
 lda currentFloor
 clc
 adc #5
 sec
 sbc temps
 clc
 adc #16
 bpl :+
 lda #0
: cmp #32
 bcc :+
 lda #31
: sta temps
 lsr a
 lsr a
 lsr a
 clc
 adc #>actorGround
 sta htptr+1
 lda #0
 sta htptr
 lda temps
 and #7
 asl a
 asl a
 asl a
 asl a
 asl a
 ora dist
 tay
 lda (htptr),y
 clc
 adc #96
 cmp #168
 bcc :+
 lda #167
: cmp #40
 bcs :+
 lda #40
: sta actorBottom
 lda corpsePass
 beq :+
 ; Corpse shares the selected world position and source floor,
 ; remains static, and cannot be aimed at or attack.
 lda #2
 sta mwidth
 lda #1
 sta mheight
 ldx mob
 lda enType,x
 and #1
 asl a
 clc
 adc #188
 jmp @placedBase
: ; Use the true vertical foot anchor. Constrain sprite width when the
 ; six-sprite gun band would otherwise exceed the native scanline limit.
 lda dist
 cmp #18
 bcs @med
 lda oamidx
 cmp #169 ; room for an 18-tile body
 bcs @narrowNear
 lda actorBottom
 cmp #124
 bcc @wideNear
 lda screenx
 cmp #112
 bcc @narrowNear
 cmp #145
 bcs @narrowNear
@wideNear:
 lda #3
 sta mwidth
 lda #6
 sta mheight
 lda #4
 bne @sizeSelected
@narrowNear:
 lda oamidx
 cmp #193 ; 12 tiles must fit entirely before pickup slots
 bcs @capacityNarrow
 lda #2
 sta mwidth
 lda #6
 sta mheight
 lda #2
 bne @sizeSelected
@capacityNarrow:
 lda #1
 sta mwidth
 lda #4
 sta mheight
 ldx mob
 lda enType,x
 beq :+
 dec mheight
: lda #3
 bne @sizeSelected
@med:
 lda oamidx
 cmp #209 ; reserve remaining capacity if first body wide
 bcs @small
 lda dist
 cmp #28
 bcs @small
 lda #2
 sta mwidth
 lda #4
 sta mheight
 lda #1
 bne @sizeSelected
@small:lda #1
 sta mwidth
 lda #3
 sta mheight
 lda #0
@sizeSelected:
 sta basetile ; size key 0/1/2
 lda actorBottom
 cmp #124
 bcc @base
 lda actorNearUsed
 bne @nearSmall
@storeNear:
 lda prevCrowd
 beq @saveNear
 lda mob
 cmp crowdFirst
 bne @saveNear
 lda #1
 sta mwidth
 lda #4
 sta mheight
 ldx mob
 lda enType,x
 beq :+
 dec mheight
: lda #3
 sta basetile
@saveNear:
 lda mwidth
 sta actorNearUsed
 sta nearFirstWidth
 lda oamidx
 sta nearFirstStart
 lda mob
 sta nearFirstMob
 lda screenx
 sta nearFirstX
 lda actorBottom
 sta nearFirstBottom
 jmp @base
@nearSmall:
 lda #1
 sta currentCrowd
 lda nearFirstMob
 sta crowdFirst
 ; Two lower actors must share the two scanline slots left by the
 ; six-sprite gun. Rebuild the previous 2-wide actor at a one-tile
 ; LOD, retaining its real position and walking pose.
 lda nearFirstWidth
 cmp #2
 bcc :+
 jsr shrinkFirstNear
: lda #2
 sta actorNearUsed
 lda #1
 sta mwidth
 lda #4
 sta mheight
 ldx mob
 lda enType,x
 beq :+
 dec mheight ; type1 narrow falls back to 8x24 original source sprite
: lda #3
 sta basetile
@base:
 ldx mob
 lda enType,x
 asl a
 asl a
 clc
 adc enType,x
 clc
 adc basetile
 tay
 lda enemyPhase,x
 cmp #12
 bcs @idlePose
 cmp #6
 bcc @idlePose
 lda walkBases,y
 bne @placedBase
@idlePose:
 lda idleBases,y
@placedBase:
 sta basetile
 lda mwidth
 asl a
 asl a
 sta temps
 lda screenx
 sec
 sbc temps
 sta mx
 lda mheight
 asl a
 asl a
 asl a
 sta temps
 lda actorBottom
 sec
 sbc temps
 cmp #24
 bcs :+
 lda #24
: sta my
 jsr actorFlags
 ; Actual current OAM rectangle for the pickup scanline budget.
 ldy viscount
 dey
 lda mwidth
 sta actorWidth,y
 lda my
 clc
 adc #1
 sta actorTop,y
 lda mheight
 asl a
 asl a
 asl a
 clc
 adc actorTop,y
 sta actorEnd,y
 lda mwidth
 cmp #3
 bne @normalActor
 lda oamidx
 sta wideStart
 lda my
 sta wideTop
 jsr meta
 jsr clipWideBehindGun
 jmp mobnext
@normalActor:
 jsr meta
mobnext:
 lda corpsePass
 bne @endActors
 ldx mob
 inx
 cpx #ENCOUNT
 bcc @more
 ; Render the last killed enemy at its frozen physical position if
 ; live visible actors do not need the finite OAM budget.
 lda viscount
 bne @endActors
 ldx corpseIndex
 bmi @endActors
 inc corpsePass
@more:
 jmp mobloop
@endActors:
 jmp gunDraw
actorFlags:
 lda hurtTimer
 beq @normal
 ldx mob
 cpx hurtIndex
 bne @normal
 lda #0 ; brighter source sprite palette for a brief confirmed hit
 beq @set
@normal: lda #1
@set: sta mflags
 rts
clipWideBehindGun:
 ; Real foreground gun uses six hardware sprites/row. In the lower
 ; overlap band omit one back-actor column nearest the pistol center.
 ; Wide actor upper rows keep the authentic 24-pixel-width source pose.
 lda screenx
 cmp #120
 bcc @right
 cmp #136
 bcs @left
 lda #4
 bne @skipColumn
@right: lda #8
 bne @skipColumn
@left: lda #0
@skipColumn:
 sta wideSkip
 clc
 adc wideStart
 tax
 ldy #6
@row:
 lda wideTop
 cmp #167
 bcs @next
 clc
 adc #8
 cmp #127
 bcc @next
 lda #$ff
 sta oam,x
@next:
 txa
 clc
 adc #12
 tax
 lda wideTop
 clc
 adc #8
 sta wideTop
 dey
 bne @row
 rts
shrinkFirstNear:
 lda oamidx
 sta nearSavedOam
 lda mob
 sta nearSavedMob
 lda screenx
 sta nearSavedX
 lda actorBottom
 sta nearSavedBottom
 ldx nearFirstStart
 lda #$ff
.repeat 18,I
 sta oam+I*4,x
.endrepeat
 stx oamidx
 ldx nearFirstMob
 lda enType,x
 asl a
 asl a
 clc
 adc enType,x
 clc
 adc #3
 tay
 lda enemyPhase,x
 cmp #12
 bcs @idle
 cmp #6
 bcc @idle
 lda walkBases,y
 bne @tile
@idle:
 lda idleBases,y
@tile:
 sta basetile
 lda #1
 sta mwidth
 sta mflags
 ldx nearFirstMob
 lda hurtTimer
 beq :+
 cpx hurtIndex
 bne :+
 lda #0
 sta mflags
: lda enType,x
 bne :+
 lda #4
 bne @narrowHeight
: lda #3
@narrowHeight:
 sta mheight
 asl a
 asl a
 asl a
 sta temps
 lda nearFirstX
 sec
 sbc #4
 sta mx
 lda nearFirstBottom
 sec
 sbc temps
 sta my
 lda #1
 sta actorWidth
 lda my
 clc
 adc #1
 sta actorTop
 clc
 adc temps
 sta actorEnd
 jsr meta
 lda nearSavedOam
 sta oamidx
 lda nearSavedMob
 sta mob
 lda nearSavedX
 sta screenx
 lda nearSavedBottom
 sta actorBottom
 lda #1
 sta nearFirstWidth
 rts
gunDraw:
 ; Fixed gun/muzzle/crosshair OAM slots preserve order after all possible
 ; 24 enemy sprites. The static metasprite is recomputed only when its
 ; firing-state graphic changes; enemies remain live.
 lda cool
 cmp #8
 bcc @gunIdleKey
 lda #1
 bne @gunKey
@gunIdleKey:lda #0
@gunKey:
 cmp gunCached
 bne :+
 rts
: sta gunCached
 lda #4
 sta oamidx
 lda #$ff
.repeat 4,I
 sta oam+(31+I)*4
.endrepeat
 lda #6
 sta mwidth
 lda #5
 sta mheight
 lda #104
 sta mx
 lda #126
 sta my
 lda #2
 sta mflags
 lda cool
 cmp #8
 bcc @idle
 lda #158
 sta basetile
 jsr meta
 lda #$ff
.repeat 3,I
 sta oam+(1+I)*4
.endrepeat
 sta oam+7*4
 sta oam+8*4
 sta oam+13*4
 sta oam+14*4
 sta oam+19*4
 lda #2
 sta mwidth
 sta mheight
 lda #120
 sta mx
 sta my
 lda #3
 sta mflags
 lda #33
 jmp @g
@idle:lda #128
@g:sta basetile
 jsr meta
 lda cool
 cmp #8
 bcs :+
 lda #$ff
 sta oam+1*4
 sta oam+2*4
 sta oam+6*4
 sta oam+7*4
 sta oam+8*4
: ldx #140
 lda #91
 sta oam,x
 lda #37
 sta oam+1,x
 lda #3
 sta oam+2,x
 lda #124
 sta oam+3,x
 rts
 ; Exact same native OAM bytes as the former per-tile loop. Select
 ; a width once and emit the complete row with unrolled attribute/Y/X
 ; writes. Save capacity for actor motion and wide source art.
meta:
 ldx oamidx
 lda mwidth
 cmp #1
 bne :+
 jmp meta1
: cmp #2
 bne :+
 jmp meta2
: cmp #3
 bne :+
 jmp meta3
: jmp meta6

.macro nativeMeta NAME,W
.local row,done
NAME:
row:
 lda my
 .repeat W,I
 sta oam+4*I,x
 .endrepeat
 lda basetile
 .repeat W,I
 sta oam+4*I+1,x
 clc
 adc #1
 .endrepeat
 sta basetile
 lda mflags
 .repeat W,I
 sta oam+4*I+2,x
 .endrepeat
 lda mx
 .repeat W,I
 sta oam+4*I+3,x
 clc
 adc #8
 .endrepeat
 txa
 clc
 adc #(4*W)
 tax
 lda my
 clc
 adc #8
 sta my
 dec mheight
 beq done
 jmp row
done:
 stx oamidx
 rts
.endmacro
 nativeMeta meta1,1
 nativeMeta meta2,2
 nativeMeta meta3,3
 nativeMeta meta6,6

.segment "UPLOADBANK"
vwrite:
 bit $2002
 lda mode
 cmp prevStatus
 beq vwrite_scene
  lda #$3f
 sta $2006
 lda #1
 sta $2006
 ldx mode
 beq vwrite_logo
 lda #$2d
 sta $2007
 lda #$00
 sta $2007
 lda #$17
 sta $2007
 jmp vwrite_scene
vwrite_logo: lda #$07
 sta $2007
 lda #$16
 sta $2007
 lda #$28
 sta $2007
vwrite_scene:
 lda mode
 bne :+
 jmp vwrite_titleScene
:
 lda #$28
 sta attrDirty ; scratch: HUD nametable high byte
 lda #$c0
 sta leftPat
 lda #2
 sta $5104 ; CPU read/write ordinary ExRAM while PPU forced blank
 lda dirtyCount
 bne :+
 jmp vwrite_floorOnly
:
 lda #$ff
 sta crossBank
.macro wideColumn C
.local dirty,upper,done,bankok
 lda prevMeta+C
 and #$40
 bne dirty
 jmp done
dirty:
 ldy stepKey+C
 lda appearanceBank,y
 cmp crossBank
 beq bankok
 pha
 ora #$80
 sta $5115
 pla
 sta crossBank
bankok:
 ldx raySpan+C
 lda stepKey+C
 and #1
 bne upper
.repeat 15,I
 lda $a000+I*256,x
 sta $5c60+I*32+C
.endrepeat
 jmp done
upper:
.repeat 15,I
 lda $b000+I*256,x
 sta $5c60+I*32+C
.endrepeat
done:
.endmacro
.repeat 32,C
 wideColumn C
.endrepeat
vwrite_floorOnly:
 lda viewReuse
 beq :+
 jmp vwrite_floorNear
:
.repeat 32,I
 lda display+416+I
 sta $5e40+I
.endrepeat
vwrite_floorNear:
.repeat 64,I
 lda display+448+I
 sta $5e60+I
.endrepeat
 jmp vwrite_status
vwrite_titleScene:
 lda #0
 sta $5104
 lda #$20
 sta attrDirty
 lda #0
 sta leftPat
 lda #$20
 bit $2002
 sta $2006
 lda #$a0
 sta $2006
vwrite_drawtitle:
 lda titlepainted
 bne vwrite_status
 inc titlepainted
 ldx #0
: lda display,x
 sta $2007
 inx
 bne :-
: lda display+256,x
 sta $2007
 inx
 bne :-
vwrite_status:
 lda mode
 beq :+
 jmp gameHUDStatus
: cmp prevStatus
 bne vwrite_newHUD
 lda hp
 cmp oldHP
 beq vwrite_ammoHUD
 sta oldHP
 lda attrDirty
 sta $2006
 lda #$65
 clc
 adc leftPat
 sta $2006
 ldx hp
 jsr number
vwrite_ammoHUD:
 lda ammo
 cmp oldAmmo
 beq vwrite_fragHUD
 sta oldAmmo
 lda attrDirty
 sta $2006
 lda #$6d
 clc
 adc leftPat
 sta $2006
 ldx ammo
 jsr number
vwrite_fragHUD:
 lda frags
 cmp oldFrags
 beq vwrite_noHUD
 sta oldFrags
 lda attrDirty
 sta $2006
 lda #$75
 clc
 adc leftPat
 sta $2006
 ldx frags
 jsr number
vwrite_noHUD:rts
vwrite_newHUD:
 sta prevStatus
 lda hp
 sta oldHP
 lda ammo
 sta oldAmmo
 lda frags
 sta oldFrags
 lda attrDirty
 sta $2006
 lda #$62
 clc
 adc leftPat
 sta $2006
 lda #'H'-32
 sta $2007
 lda #'P'-32
 sta $2007
 lda #0
 sta $2007
 ldx hp
 jsr number
 lda #0
 sta $2007
 sta $2007
 lda #'A'-32
 sta $2007
 lda #'M'-32
 sta $2007
 sta $2007
 lda #'O'-32
 sta $2007
 lda #0
 sta $2007
 ldx ammo
 jsr number
 lda #0
 sta $2007
 sta $2007
 lda #'F'-32
 sta $2007
 lda #'R'-32
 sta $2007
 lda #'A'-32
 sta $2007
 lda #'G'-32
 sta $2007
 lda #0
 sta $2007
 ldx frags
 jsr number
 lda attrDirty
 sta $2006
 lda #$80 ; control line row4 title, row2 gameplay
 clc
 adc leftPat
 sta $2006
 ldx mode
 lda msglo,x
 sta strptr
 lda msghi,x
 sta strptr+1
 ldy #0
: lda (strptr),y
 sec
 sbc #32
 sta $2007
 iny
 cpy #32
 bne :-
 rts
.segment "CODE"
vstatic:
 ; Original status header bands. Codes = ASCII - $20.
 lda #$20
 sta $2006
 lda #$21
 sta $2006
 ldx #0
: lda title,x
 beq :+
 sec
 sbc #32
 sta $2007
 inx
 bne :-
: ; Sprite-zero anchor at x=248, y=192. OAM marker uses nontransparent tile 0 on SPR table.
 lda #$22
 sta $2006
 lda #$df
 sta $2006
 lda #255
 sta $2007
 ; header palette only; default bank for the view
 lda #$23
 sta $2006
 lda #$c0
 sta $2006
 ldx #8
 lda #$ff
: sta $2007
 dex
 bne :-
 rts
gameStatic:
 lda #$28
 sta $2006
 lda #0
 sta $2006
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
@hudInit:
 lda hudMap,x
 sta $2007
 inx
 cpx #96
 bne @hudInit
lda #$28
 sta $2006
 lda #$60
 sta $2006
 ldx #0
@row:
 txa
 clc
 adc #160
 ldy #32
: sta $2007
 dey
 bne :-
 inx
 cpx #18
 bne @row
 lda #$2a
 sta $2006
 lda #$df
 sta $2006
 lda #255
 sta $2007
 lda #2
 sta $5104
 lda #$c0
 ldx #0
: sta $5c00,x
 sta $5d00,x
 sta $5e00,x
 sta $5f00,x
 inx
 bne :-
 ldx #0
@hudAttr:
 lda hudAttrs,x
 sta $5c00,x
 inx
 cpx #96
 bne @hudAttr
 lda #0
 sta $5104
 rts
gameHUDStatus:
 ; Mode change updates the actual fixed 24px status panel. All changes
 ; are normal PPU nametable writes, within the existing blank interval.
 cmp prevStatus
 beq @hp
 sta prevStatus
 lda #$ff
 sta oldHP
 sta oldAmmo
 sta oldFrags
 sta hudFaceState
 jsr hudMessage
@hp:
 lda hp
 cmp oldHP
 beq @ammo
 sta oldHP
 tax
 ldy #9
 jsr hudNumber
 jsr hudFace
@ammo:
 lda ammo
 cmp oldAmmo
 beq @frags
 sta oldAmmo
 tax
 ldy #2
 jsr hudNumber
@frags:
 lda frags
 cmp oldFrags
 beq @done
 sta oldFrags
 tax
 ldy #20
 jsr hudNumber
@done:
 rts
hudNumber:
 ; X=live two-digit number, Y=tile column. Real original Doom glyphs
 ; occupy two 8px rows; no prerecorded HUD frame or fake counters.
 lda tens,x
 and #$0f
 sta hudDigitA
 lda units,x
 and #$0f
 sta hudDigitB
 sty hudColumn
 lda #$28
 sta $2006
 sty $2006
 ldx hudDigitA
 lda hudDigitTop,x
 sta $2007
 ldx hudDigitB
 lda hudDigitTop,x
 sta $2007
 lda #$28
 sta $2006
 lda hudColumn
 clc
 adc #32
 sta $2006
 ldx hudDigitA
 lda hudDigitBottom,x
 sta $2007
 ldx hudDigitB
 lda hudDigitBottom,x
 sta $2007
 rts
hudFace:
 ; Choose the owner's actual healthy, damaged, critical or dead face.
 ; Update only on live HP tier changes, not every simulation tick.
 ldx #3
 lda hp
 beq @chosen
 dex
 cmp #35
 bcc @chosen
 dex
 cmp #75
 bcc @chosen
 dex
@chosen:
 txa
 cmp hudFaceState
 beq @done
 sta hudFaceState
 asl a
 asl a
 sta temps
 asl a
 clc
 adc temps
 tax
 .repeat 3,R
 lda #$28
 sta $2006
 lda #(14+R*32)
 sta $2006
 .repeat 4,C
 lda hudFaces,x
 sta $2007
 inx
 .endrepeat
 .endrepeat
@done:
 rts
hudMessage:
 ; Mode-dependent E1M1 / controls / CLEARED / YOU DIED status.
 ldx mode
 lda hudMsgOffsets,x
 tax
 .repeat 3,R
 lda #$28
 sta $2006
 lda #(24+R*32)
 sta $2006
 .repeat 8,C
 lda hudMessages,x
 sta $2007
 inx
 .endrepeat
 .endrepeat
 rts
number:lda tens,x
 sta $2007
 lda units,x
 sta $2007
 rts
.segment "RODATA"
.include "tables.inc"
.include "region.inc"
.segment "RODATA"
.include "use.inc"
.include "pickup.inc"
.include "enemygraph.inc"
.include "hud.inc"
hudMsgOffsets:.byte 0,0,24,48
appearanceBank: .byte 106,106,107,107,108,108,109,109,110,110,111,111,112,112,113,113,114,114,115,115,116,116,117,117,118,118,119,119,120,120,121,121,94,94
palettes:
.byte $0f,$07,$16,$28, $0f,$2d,$08,$19, $0f,$01,$11,$21, $0f,$2d,$00,$20
.byte $0f,$2d,$10,$30, $0f,$06,$16,$27, $0f,$2d,$00,$10, $0f,$17,$28,$30

bits:.byte 1,2,4,8,16,32,64,128
mbases:.byte 40,64,88
idleBases:.byte 78,70,58,81,40,123,115,103,123,85,78,70,58,81,40
walkBases:.byte 78,70,58,81,217,123,115,103,123,235,78,70,58,81,217
phaseRemain4:.byte 4,4,3,3,3,2,2,2,1,1,1,0,0
subline:.byte "EPISODE 1 - E1M1",0
subline2:.byte "  THE HANGAR",0
title:.byte "DOOM   /   E1M1   /   HANGAR",0
msglo:.byte <introm,<playm,<winm,<deadm
msghi:.byte >introm,>playm,>winm,>deadm
introm:.byte "        PRESS START TO DROP     "
playm: .byte "  A FIRE   B USE   D-PAD MOVE   "
winm:  .byte "  HANGAR CLEARED  -  PRESS START"
deadm: .byte "   SIGNAL LOST   -   PRESS START"
tens:.repeat 100,I
.byte 16+I/10
.endrepeat
units:.repeat 100,I
.byte 16+I .mod 10
.endrepeat
 .segment "BOOTCODE"
power:
 sei
 lda #3
 sta $5100 ; four independently selected 8 KiB PRG ROM banks
 lda #$fe
 sta $5116
 lda #$ff
 sta $5117
 lda #0
 sta $5101 ; 8 KiB CHR mode, normal pattern tables
 sta $5104
 lda #31
 sta $5127 ; no extended attribute, ExRAM not used
 lda #$50
 sta $5105 ; ordinary horizontal nametable mirroring
 jmp reset
.segment "VECTORS"
.word nmi, power, irq
.segment "CHRDATA0"
.incbin "tiles-exram-hud.chr",0,8192
.segment "CHRDATA1"
.incbin "tiles-exram-hud.chr",8192,8192
.segment "CHRDATA2"
.incbin "tiles-exram-hud.chr",16384,8192
.segment "CHRDATA3"
.incbin "tiles-exram-hud.chr",24576,8192
.segment "CHRDATA4"
.incbin "tiles-exram-hud.chr",32768,8192
.segment "CHRDATA5"
.incbin "tiles-exram-hud.chr",40960,8192
.segment "CHRDATA6"
.incbin "tiles-exram-hud.chr",49152,8192
.segment "CHRDATA7"
.incbin "tiles-exram-hud.chr",57344,8192
.segment "CHRDATA8"
.incbin "tiles-exram-hud.chr",65536,8192
.segment "CHRDATA9"
.incbin "tiles-exram-hud.chr",73728,8192
.segment "CHRDATA10"
.incbin "tiles-exram-hud.chr",81920,8192
.segment "CHRDATA11"
.incbin "tiles-exram-hud.chr",90112,8192
.segment "CHRDATA12"
.incbin "tiles-exram-hud.chr",98304,8192
.segment "CHRDATA13"
.incbin "tiles-exram-hud.chr",106496,8192
.segment "CHRDATA14"
.incbin "tiles-exram-hud.chr",114688,8192
.segment "CHRDATA15"
.incbin "tiles-exram-hud.chr",122880,8192
.segment "CHRDATA16"
.incbin "tiles-exram-hud.chr",131072,8192
.segment "CHRDATA17"
.incbin "tiles-exram-hud.chr",139264,8192
.segment "CHRDATA18"
.incbin "tiles-exram-hud.chr",147456,8192
.segment "CHRDATA19"
.incbin "tiles-exram-hud.chr",155648,8192
.segment "CHRDATA20"
.incbin "tiles-exram-hud.chr",163840,8192
.segment "CHRDATA21"
.incbin "tiles-exram-hud.chr",172032,8192
.segment "CHRDATA22"
.incbin "tiles-exram-hud.chr",180224,8192
.segment "CHRDATA23"
.incbin "tiles-exram-hud.chr",188416,8192
.segment "CHRDATA24"
.incbin "tiles-exram-hud.chr",196608,8192
.segment "CHRDATA25"
.incbin "tiles-exram-hud.chr",204800,8192
.segment "CHRDATA26"
.incbin "tiles-exram-hud.chr",212992,8192
.segment "CHRDATA27"
.incbin "tiles-exram-hud.chr",221184,8192
.segment "CHRDATA28"
.incbin "tiles-exram-hud.chr",229376,8192
.segment "CHRDATA29"
.incbin "tiles-exram-hud.chr",237568,8192
.segment "CHRDATA30"
.incbin "tiles-exram-hud.chr",245760,8192
.segment "CHRDATA31"
.incbin "tiles-exram-hud.chr",253952,8192
