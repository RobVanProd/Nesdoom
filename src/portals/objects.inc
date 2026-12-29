; Bin of the current player or advancing actor, in map samples.
; Each row is 18 bins across and fits in one byte.
whichBin:
 lda qy
 .repeat 5
 lsr a
 .endrepeat
 ldy qy+1
 beq :+
 ora #8
: tax
 lda qx
 .repeat 5
 lsr a
 .endrepeat
 ldy qx+1
 clc
 adc binColumn,y
 adc binRow,x
 rts
binColumn: .byte 0,8,16
binRow: .repeat 11,I
 .byte 18*I
.endrepeat

; All 29 hard-skill enemy positions and selected supplies come from
; THINGS. Check their bearing in the same angular space as wall vertices.
actorMode=phasekey
priorActor=nearShade
actorLeft=screenx
projectActors:
 lda #60
 jsr switch8
 jmp actorsInView
.segment "OAMCODE"
actorsInView:
 lda #255
 .repeat 32,I
 sta actDepth+I
 .endrepeat
 sta pickFirst
 sta pickSecond
 sta nearest
 sta visibleD
 lda mode
 cmp #1
 beq :+
 rts
: lda yaw
 sec
 sbc #27
 sta actorLeft
 jsr whichBin
 sta decoded
 lda yaw
 clc
 adc #16
 .repeat 5
 lsr a
 .endrepeat
 tax
 lda bits,x
 cmp objectMask
 bne @scan
 ldx playerBin
 cpx decoded
 bne @scan
 ; Within a bin and one octant the same actors pass the broad
 ; visibility test. Recheck the range whenever either endpoint moves.
 lda tagFrame
 cmp actorTag
 beq @polar
 sta actorTag
 lda #1
 bne @reuse
@polar:
 lda #128
@reuse:
 sta actorMode
 ldx objectHead
 bpl objectLoop
 rts
@scan:
 sta objectMask
 lda tagFrame
 sta actorTag
 lda decoded
 sta playerBin
 lda #0
 sta actorMode
 sec
 sbc decoded
 sta binPtr
 lda #>nearBin
 adc #0
 sta binPtr+1
 ldx #ACTOR_COUNT
 stx priorActor
nextCandidate:
 dex
 bpl :+
 ldy priorActor
 lda #255
 sta objectNext,y
 rts
: ldy objectBin,x
 lda (binPtr),y
 and objectMask
 beq nextCandidate
 lda objectAlive,x
 bne @link
 cpx fallingID
 bne nextCandidate
 lda fallingTime
 beq nextCandidate
@link:
 ; Link in the original descending ID order. The final byte,
 ; indexed by ACTOR_COUNT, points to the first eligible object.
 ldy priorActor
 txa
 sta objectNext,y
 stx priorActor
 stx mob
 jmp computeObject
objectSkip:
 lda actorMode
 beq nextCandidate
 lda objectNext,x
 tax
 bpl objectLoop
 rts
objectLoop:
 stx mob
 lda objectAlive,x
 bne :+
 cpx fallingID
 bne @gone
 lda fallingTime
 bne :+
@gone:
 jmp objectSkip
: lda actorMode
 bpl computeObject
 lda objectRange,x
 bpl @bearing
 cmp #254
 beq closeItem
 jmp objectSkip
@bearing:
 lda objectAngle,x
 jmp actorBearing
computeObject:
 lda #255
 sta objectRange,x
 sec
 lda objectX,x
 sbc qx
 sta dx
 lda objectXH,x
 sbc qx+1
 sta sxsign
 beq @east
 cmp #255
 beq :+
 jmp objectSkip
: lda #0
 sec
 sbc dx
 beq rejectX
 sta dx
@east:
 lda dx
 cmp #96
 bcc :+
rejectX:
 jmp objectSkip
: sec
 lda objectY,x
 sbc qy
 sta dy
 lda objectYH,x
 sbc qy+1
 sta sysign
 beq @south
 cmp #255
 bne rejectX
 lda #0
 sec
 sbc dy
 beq rejectX
 sta dy
@south:
 lda dy
 cmp #96
 bcs rejectX
 cmp dx
 bcs :+
 lda dx
: sta dist
 cmp #4
 bcs actorPolar
 lda objectKind,x
 cmp #3
 bcc actorPolar
 cmp #8
 bcs actorPolar
 lda #254
 sta objectRange,x
closeItem:
 ; An item near the player in XY can change vertical range on a lift.
 jsr collect
 jmp nextObject

actorPolar:
 ldy dx
 ldx dy
 lda actorLog,x
 sec
 sbc actorLog,y
 tay
 lda $ae00,y
 bcc :+
 lda $af00,y
: ldx dx
 bne :+
 lda #64
: ldx dy
 bne :+
 lda #0
: ldx sxsign
 bpl :+
 eor #255
 clc
 adc #129
: ldx sysign
 bpl :+
 eor #255
 clc
 adc #1
: ldx mob
 sta objectAngle,x
 and #63
 tay
 lda radialAdjust,y
 ldy dist
 clc
 adc actorRange,y
 sta objectRange,x
 lda objectAngle,x
actorBearing:
 ; One unsigned subtraction covers the entire [-27,+27] aperture.
 ; The same index selects column, radial correction and fine sprite X.
 sec
 sbc actorLeft
 cmp #55
 bcc :+
 jmp objectSkip
: tay
 sty bearing
 lda objectRange,x
 ldx actorColumn,y
 cpx #32
 bcs nextObject
 sec
 sbc clipRadial,y
 cmp actDepth,x
 bcc @take
 ; A pickup or a fading hit must not act as cover for a live guard.
 sta temps
 ldy mob
 cpy #ENCOUNT
 bcs nextObject
 lda objectAlive,y
 beq nextObject
 ldy actIndex,x
 cpy #ENCOUNT
 bcs :+
 lda objectAlive,y
 bne nextObject
: lda temps
@take:
 sta actDepth,x
 sta actScale,x
 ldy bearing
 lda actorDeflection,y
 sta actDir,x
 lda spriteX,y
 sta actScreen,x
 ldy mob
 tya
 sta actIndex,x
 lda objectAlive,y
 beq @low
 lda objectKind,y
 cmp #3
 lda #4
 bcc :+
@low:
 lda #1
: sta actorZ
 lda objectSector,y
 tay
 lda floorZ,y
 clc
 adc actorZ
 sta actCenter,x
nextObject:
 ldx mob
 jmp objectSkip

; Test a projected center against the open aperture at its own range.
; A nearer wall closes a column before this routine can mark it visible.
.segment "CODE"
testActor:
 lda #255
 sta actDepth,x
 setPlane actCenter,dPtr
 ldy actScale,x
 lda (dPtr),y
 sec
 sbc horizon
 bcc @hide
 cmp cutTop
 bcc @hide
 cmp cutFloor
 bcs @hide
 ; Allow actors as low as the first weapon row at y=160.
 cmp #38
 bcs @hide
 sta actCenter,x
 lda cutTop
 sta actTop,x
 lda cutFloor
 sta actBottom,x
 ; Rank the two nearest visible centers as the walls pass them.
 ; The traversal order can change as the player turns. Prefer larger
 ; X on ties, exactly as in the original right-to-left final scan.
 ldy actIndex,x
 lda objectAlive,y
 bne :+
 lda actScale,x
 ora #128
 bne @rank
: lda actScale,x
@rank:
 cmp nearest
 bcc @first
 bne @more
 cpx pickFirst
 bcc @more
@first:
 ldy nearest
 sty visibleD
 ldy pickFirst
 sty pickSecond
 sta nearest
 stx pickFirst
 rts
@more:
 cmp visibleD
 bcc @second
 bne @hide
 cpx pickSecond
 bcc @hide
@second:
 sta visibleD
 stx pickSecond
@hide:
 rts

.segment "OAMCODE"
sectorActors:
 ldx pickFirst
 bmi @done
 jsr drawActor
 ldx pickSecond
 bmi @done
 jsr drawActor
@done:
 rts

drawActor:
 stx visibleID
 ldy actIndex,x
 sty mob
 lda objectAlive,y
 beq @fallen
 lda objectKind,y
 tay
 lda smallPalette,y
 sta mflags
 cpy #3
 bcs @small
 lda actScale,x
 cmp #60
 bcs @medium
 lda viscount
 bne @medium
 ; Two actors share a scanline with a sight and the right gutter.
 ; If the second could be three sprites wide, budget three for each.
 ldy pickSecond
 bmi :+
 lda actScale,y
 cmp #70
 bcs :+
 lda actIndex,y
 cmp #ENCOUNT
 bcc @medium
: lda #4
 sta mwidth
 lda #3
 sta mheight
 lda #17
 jmp @place
@medium:
 cmp #70
 bcs @small
 lda #3
 sta mwidth
 lda #2
 sta mheight
 lda #5
 jmp @place
@small:
 lda #2
 sta mwidth
 lda #1
 sta mheight
 lda tinySprite,y
@place:
 sta basetile
 ldy mob
 lda objectKind,y
 tay
 cpy #3
 bcs @project
 jsr animation
 jmp @project
@fallen:
 lda #1
 sta mheight
 lda #3
 sta mflags
 lda #2
 sta mwidth
 lda objectKind,y
 tay
 lda actorEven,y
 clc
 adc #1
 ldy viscount
 sta actorBank,y
 lda fallingTime
 cmp #13
 lda #57
 bcs :+
 lda #61
: ora actorTiles,y
 sta basetile
@project:
 lda actCenter,x
 asl a
 asl a
 clc
 adc #7
 sta my
 lda mheight
 asl a
 asl a
 asl a
 sta temps
 sec
 lda my
 sbc temps
 bcs :+
 lda #0
: sta my
 lda actTop,x
 asl a
 asl a
 clc
 adc #7
 sta clipMin
 lda actBottom,x
 asl a
 asl a
 clc
 adc #7
 cmp #159
 bcc :+
 lda #159
: sta clipMax
 ; Remove hidden rows of a large sprite rather than painting them
 ; through a ledge. Keep the muzzle rows free for the weapon.
@trimTop:
 lda my
 clc
 adc #8
 cmp clipMin
 bcs @trimBase
 lda mheight
 cmp #2
 bcc @trimBase
 lda mwidth
 asl a
 clc
 adc basetile
 sta basetile
 lda my
 clc
 adc #16
 sta my
 dec mheight
 jmp @trimTop
@trimBase:
 lda my
 cmp clipMin
 bcs :+
 lda clipMin
 sta my
: lda mheight
 asl a
 asl a
 asl a
 asl a
 sta temps
 clc
 adc my
 cmp clipMax
 bcc @position
 beq @position
 lda mheight
 cmp #2
 bcc @last
 dec mheight
 jmp @trimBase
@last:
 lda clipMax
 sec
 sbc #16
 bcc @invisible
 cmp clipMin
 bcs :+
@invisible: rts
:
 sta my
@position:
 lda mwidth
 asl a
 asl a
 sta temps
 lda actScreen,x
 sec
 sbc temps
 sta mx
 ldy viscount
 lda actorOffset,y
 tay
 ; Keep the falling image out of targeting and enemy movement.
 lda mob
 sta onScreen,y
 lda actScreen,x
 sta onScreen+2,y
 lda my
 sta onScreen+3,y
 txa
 pha
 ldx mob
 lda objectSector,x
 tax
 lda floorZ,x
 sta onScreen+1,y
 pla
 tax
 inc viscount
 ldy mob
 lda objectAlive,y
 bne :+
 ldy viscount
 dey
 lda actorOffset,y
 tay
 lda onScreen,y
 ora #128
 sta onScreen,y
 jmp @draw
: ldy mob
 cpy #ENCOUNT
 bcs @draw
 lda target
 bpl :+
 lda actDir,x
 cmp #4
 bcc @hit
 bne :+
 ; At the nearest scale, four angular units reach the edge of
 ; the 32-pixel sprite. Smaller scales retain the narrow aim cone.
 lda mwidth
 cmp #4
 bne :+
@hit:
 sty target
: lda attackclk
 bne @draw
 lda actScale,x
 cmp #62
 bcs @draw
 sty attacker
 lda #86
 sta attackclk
 lda #3
 sta fxRequest
 lda armor
 beq @full
 dec armor
 lda #2
 bne @damage
@full:
 lda #4
@damage:
 sta temps
 lda hp
 sec
 sbc temps
 bcs :+
 lda #0
: sta hp
 bne @draw
 lda #3
 sta mode
 lda #6
 sta fxRequest
@draw:
 .ifdef HANGAR_LIGHTS
 ; Use the foot actually sent to OAM after row clipping. No sprites
 ; are reserved for a shadow. Shading happens on the hidden tile page.
 ldy viscount
 ldx visibleID
 lda actScale,x
 sta shoeScale-1,y
 lda mheight
 .repeat 4
 asl a
 .endrepeat
 clc
 adc my
 sta shoeY-1,y
 ; Index the costume by the first unoccluded hardware sprite. Each
 ; actor slot has a different CHR bank, with 32 sprite pairs apiece.
 lda basetile
 bpl @supply
 ldx actorBank-1,y
 and #63
 lsr a
 clc
 adc costumeBase,x
 jmp @uniform
@supply:
 lda mflags
 asl a
 adc #192
@uniform:
 sta mflags
 .endif
 jmp meta
@hide:
 rts

collect:
 ; A pickup can be directly overhead on an adjacent platform.
 ; Require the player to be close to its floor too.
 ldy objectSector,x
 lda floorZ,y
 sec
 sbc feetZ
 jsr absacc
 cmp #4
 bcs @done
 lda objectKind,x
 cmp #5
 bcs @supply
 cmp #4
 lda #50
 bcc :+
 lda #99
: cmp armor
 bcc @done
 sta armor
 jmp @remove
@supply:
 bne @health
 lda ammo
 cmp #99
 bcs @done
 clc
 adc #10
 cmp #100
 bcc :+
 lda #99
: sta ammo
 jmp @remove
@health:
 lda hp
 cmp #99
 bcs @done
 clc
 adc #20
 cmp #100
 bcc :+
 lda #99
: sta hp
@remove:
 lda #0
 sta objectAlive,x
 inc tookItem
 lda #5
 sta fxRequest
@done:
 rts

actorOffset: .byte 0,4
tinySprite: .byte 1,1,1,1,5,9,13,17,21
smallPalette: .byte 1,0,3,1,2,2,3,3,2
.include "object-tables.inc"

; The character and pose select a bank separately for each of the two
; sprite slots. Pattern numbers stay odd, keeping the PPU's A12 timing.
.segment "OAMCODE"
animation:
 lda actorEven,y
 sta decoded
 lda mob
 cmp attacker
 bne @idle
 lda attackclk
 cmp #73
 bcc @idle
 lda #41
 sta basetile
 lda mwidth
 cmp #4
 beq @assign
 cmp #3
 bne @odd
 lda #45
 sta basetile
 bne @odd
@idle:
 lda mob
 asl a
 asl a
 asl a
 clc
 adc clock
 and #32
 beq @assign
@odd:
 inc decoded
@assign:
 ldy viscount
 lda decoded
 sta actorBank,y
 lda basetile
 ora actorTiles,y
 sta basetile
 rts

actorEven: .byte 6,12,14
actorTiles: .byte 128,192

.segment "CODE"
