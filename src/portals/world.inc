; Keep the fixed banks for the strip kernels and interrupt handlers.
; The simulation runs with R6 mapped to bank 55 and R7 to bank 5.
; locate temporarily borrows both, returning the cell ID in X.
fresh:
 lda #BANK_WORLD
 jsr switch8
 jmp newPlayer
inputs:
 lda #BANK_WORLD
 jsr switch8
 jmp pollInputs

.segment "PHYSICS"
newPlayer:
 lda #>INIT_X
 sta px
 lda #<INIT_X
 sta fx
 lda #>INIT_Y
 sta py
 lda #<INIT_Y
 sta fy
 lda #INIT_YAW
 sta yaw
 lda #99
 sta hp
 sta lastHP
 lda #40
 sta ammo
 lda #255
 sta target
 sta attacker
 lda #6
 sta actorBank
 sta actorBank+1
 lda #0
 sta validSpans
 sta objectMask
 sta lastElevation
 sta dirtyPlanes
 sta fallingTime
 sta mobSteps
 sta frags
 sta shots
 sta doors
 sta cool
 sta useLine
 sta paused
 sta hurt
 sta vel
 sta pitch
 sta lookTimer
 sta heldSelect
 sta blocks
 sta bob
 sta armor
 sta openTick
 sta tookItem
 sta triggerBits
 sta liftClock
 sta liftStage
 sta clock
 sta attackclk
 sta hitflash
 ldx #0
: lda actorData,x
 sta objectX,x
 inx
 bne :-
 ldx #31
: lda actorData+256,x
 sta objectX+256,x
 dex
 bpl :-
 ldx #ACTOR_COUNT-1
: lda binStart,x
 sta objectBin,x
 lda #1
 sta objectAlive,x
 dex
 bpl :-
 ldx #NS-1
: lda sectorFloor,x
 sta floorZ,x
 lda sectorCeil,x
 sta ceilZ,x
 lda sectorFlags,x
 sta planeType,x
 dex
 bpl :-
 ldx #0
: lda sectorCell,x
 sta cellToSector,x
 inx
 cpx #CELL_COUNT
 bne :-
 jsr getPosition
 jsr locate
 stx cellID
 lda cellToSector,x
 sta currentSector
 tax
 lda floorZ,x
 sta feetZ
 clc
 adc #5
 sta eyeZ
 jmp startMusic

.segment "CODE"
; The block directory at $8000 splits 88 rows across two PRG banks.
; Each entry holds the 15-bit byte offset of a shared 8x4 block.
locate:
 lda qy+1
 lsr a
 lda qy
 ror a
 lsr a
 tay
 cpy #44
 lda #6
 adc #0
 jsr switch8
 lda blockRowLo,y
 sta ptr
 lda blockRowHi,y
 sta ptr+1
 lda qx+1
 lsr a
 sta dPtr
 lda qx
 ror a
 lsr dPtr
 ror a
 lsr a
 tay
 lda (ptr),y
 sta dPtr
 lda ptr+1
 ora #$10
 sta ptr+1
 lda (ptr),y
 pha
 and #31
 ora #$a0
 sta dPtr+1
 pla
 .repeat 5
 lsr a
 .endrepeat
 ora #8
 jsr switchA
 lda qy
 and #3
 asl a
 asl a
 asl a
 sta ptr
 lda qx
 and #7
 ora ptr
 tay
 lda (dPtr),y
 tay
 lda #5
 jsr switchA
 lda #BANK_WORLD
 jsr switch8
 tya
 tax
 rts

blockRowLo: .repeat 88,I
 .byte <(72*(I .mod 44))
.endrepeat
blockRowHi: .repeat 88,I
 .byte >($8000+72*(I .mod 44))
.endrepeat

.segment "PHYSICS"
getPosition:
 lda fx
 sta qx
 lda px
 asl qx
 rol a
 asl qx
 rol a
 sta qx
 lda px
 lsr a
 lsr a
 lsr a
 lsr a
 lsr a
 lsr a
 sta qx+1
 lda fy
 sta qy
 lda py
 asl qy
 rol a
 asl qy
 rol a
 sta qy
 lda py
 lsr a
 lsr a
 lsr a
 lsr a
 lsr a
 lsr a
 sta qy+1
 rts

pollInputs:
 lda inputWrite
 sta padEnd
@next:
 ldx inputRead
 cpx padEnd
 beq @done
 lda keyQueue,x
 sta keys
 lda pressQueue,x
 sta pressed
 inx
 txa
 and #queueMask
 sta inputRead
 jsr logic
 jmp @next
@done:
 jsr getPosition
 ldx currentSector
 lda planeType,x
 sta zone
 rts

logic:
 lda mode
 cmp #1
 beq @play
 lda pressed
 and #16
 beq @return
 jsr newPlayer
 lda #1
 sta mode
 inc games
@return:
 rts
@play:
 lda pressed
 and #16
 beq @active
 lda paused
 eor #1
 sta paused
 rts
@active:
 lda paused
 bne @return
 jsr movers
 lda fallingTime
 beq :+
 dec fallingTime
: lda clock
 and #15
 bne :+
 jsr chase
: lda attackclk
 beq :+
 dec attackclk
: jsr cameraControl
 lda keys
 and #1
 beq :+
 inc yaw
 bit keys
 bvc :+
 inc yaw
: lda keys
 and #2
 beq :+
 dec yaw
 bit keys
 bvc :+
 dec yaw
: lda keys
 and #$20
 bne @elevation
 lda keys
 and #8
 beq :+
 lda yaw
 jsr move
 jmp @elevation
: lda keys
 and #4
 beq @elevation
 lda yaw
 eor #$80
 jsr move
@elevation:
 ; A step up raises the feet immediately. On a drop, accelerate until
 ; the actor lands, then approach the normal view height above the floor.
 ldx currentSector
 lda feetZ
 cmp floorZ,x
 bcc @land
 beq @land
 inc vel
 lda vel
 lsr a
 lsr a
 beq @camera
 sta stepTemp
 lda feetZ
 sec
 sbc stepTemp
 cmp floorZ,x
 bcc @land
 sta feetZ
 jmp @camera
@land:
 lda floorZ,x
 sta feetZ
 lda #0
 sta vel
@camera:
 lda feetZ
 clc
 adc #5
 cmp eyeZ
 beq @door
 bcc @down
 inc eyeZ
 jmp @door
@down:
 dec eyeZ
@door:
 lda keys
 .ifdef HANGAR_LIGHTS
 and #$2f
 .else
 and #15
 .endif
 bne @cool
 lda pressed
 and #$40
 beq @cool
 ldy useLine
 beq @cool
 cpy #5
 beq @finish
 dey
 lda bits,y
 ora doors
 sta doors
 lda #4
 sta fxRequest
 jmp @cool
@finish:
 lda #2
 sta mode
 lda #5
 sta fxRequest
@cool:
 lda cool
 beq @fire
 dec cool
 rts
@fire:
 lda keys
 bpl @done
 lda ammo
 beq @done
 dec ammo
 inc shots
 lda #1
 sta fxRequest
 lda #12
 sta cool
 ldx target
 bmi @done
 lda objectAlive,x
 beq @done
 lda #0
 sta objectAlive,x
 stx fallingID
 lda #22
 sta fallingTime
 inc frags
 lda #2
 sta fxRequest
 lda #3
 sta hitflash
@done:
 rts

.pushseg
.segment "CODE"
doorIds: .byte 4,68,76,81
.popseg
doorHeight: .byte 41,38,38,38

move:
 sta direction
 tax
 lda stepX,x
 ldy #0
 jsr axisMove
 ldx direction
 lda stepY,x
 ldy #2
axisMove:
 bit keys
 bvc :+
 asl a
: cmp #0
 beq @done
 sty dirAxis
 ldx #0
 cmp #$80
 bcc :+
 dex
: clc
 adc fx,y
 sta stepTemp
 lda fx,y
 sta oldFrac
 lda px,y
 sta oldWhole
 txa
 adc px,y
 sta px,y
 lda stepTemp
 sta fx,y
 jsr getPosition
 jsr locate
 cpx #255
 beq @blocked
 stx oldCell
 lda cellToSector,x
 cmp currentSector
 beq @allow
 tax
 sec
 lda floorZ,x
 sbc feetZ
 bcc @drop
 cmp #4
 bcs @blocked
 lda floorZ,x
 jmp @fit
@drop:
 lda feetZ
@fit:
 clc
 adc #7
 cmp ceilZ,x
 beq @pass
 bcs @blocked
@pass:
 jsr crossing
 stx currentSector
@allow:
 ldx oldCell
 stx cellID
@done:
 rts
@blocked:
 ldy dirAxis
 lda oldWhole
 sta px,y
 lda oldFrac
 sta fx,y
 inc blocks
 rts



; Select by itself toggles audio on release. A chord with Up or Down
; moves the horizon by up to ten tiles. Release Select to level the view.
cameraControl:
 lda keys
 and #$20
 beq @level
 lda pressed
 and #$20
 beq :+
 lda #1
 sta heldSelect
:
 .ifdef HANGAR_LIGHTS
 ; The chord is edge-triggered, including when Select was pressed
 ; first. Any other chord cancels the pending solo audio action,
 ; even when turning fast with Select and B at the same time.
 lda keys
 cmp #$20
 beq @done
 ldx #0
 stx heldSelect
 cmp #$60
 bne :+
 lda pressed
 and #$60
 beq @done
 lda ambientOnly
 eor #1
 sta ambientOnly
 rts
:
 .endif
 lda keys
 and #12
 beq @done
 lda #0
 sta heldSelect
 lda lookTimer
 beq @change
 dec lookTimer
 rts
@change:
 lda #3
 sta lookTimer
 lda keys
 and #8
 beq @down
 lda pitch
 cmp #10
 beq @done
 inc pitch
 rts
@down:
 lda pitch
 cmp #246
 beq @done
 dec pitch
@done:
 rts
@level:
 lda heldSelect
 beq :+
 lda #0
 sta heldSelect
 ; Cycle music + effects, effects only, silence.
 lda #128
 sta musicActive
 lda #0
 sta $4015
 lda muted
 beq @sound
 lda #0
 sta muted
 jmp @release
@sound:
 lda onlyFX
 eor #1
 sta onlyFX
 bne @release
 lda #9
 sta muted
@release:
 lda #0
 sta musicActive
: lda pitch
 beq @done
 lda lookTimer
 beq :+
 dec lookTimer
 rts
: lda #2
 sta lookTimer
 lda pitch
 bmi @up
 dec pitch
 rts
@up:
 inc pitch
 rts

; Detect crossings of the original two-sided triggers. These sector
; pairs each share only one linedef in Hangar.
crossing:
 lda currentSector
 cmp #60
 bne :+
 cpx #71
 beq @lift
: cmp #71
 bne :+
 cpx #60
 beq @lift
: cmp #72
 bne :+
 cpx #73
 beq @wall
: cmp #73
 bne @out
 cpx #72
 bne @out
@wall:
 lda #1
 sta triggerBits
 rts
@lift:
 lda liftStage
 bne @out
 inc liftStage
 lda #4
 sta fxRequest
@out:
 rts

movers:
 inc clock
 lda clock
 and #1
 beq :+
 jmp @hazard
:
 dec openTick
 bpl @lift
 lda #2
 sta openTick
 ldy #3
@door:
 lda doors
 and bits,y
 beq @next
 ldx doorIds,y
 lda ceilZ,x
 cmp doorHeight,y
 bcs @next
 inc dirtyPlanes
 inc ceilZ,x
 lda #0
 sta validSpans
@next:
 dey
 bpl @door
@lift:
 lda triggerBits
 beq @checkLift
 lda floorZ+59
 cmp #27                 ; type 36 lowers to eight above the lowest neighbor
 beq @checkLift
 inc dirtyPlanes
 dec floorZ+59
@checkLift:
 lda liftStage
 beq @hazard
 cmp #2
 beq @hold
 bcs @rise
 lda clock
 and #2
 bne @hazard
 dec floorZ+70
 lda floorZ+70
 cmp #26                 ; -48
 bne @ride
 inc liftStage
 lda #90
 sta liftClock
 jmp @ride
@hold:
 dec liftClock
 bne @hazard
 inc liftStage
 lda #4
 sta fxRequest
 jmp @hazard
@rise:
 lda clock
 and #2
 bne @hazard
 inc floorZ+70
 lda floorZ+70
 cmp #45                 ; +104
 bne @ride
 lda #0
 sta liftStage
@ride:
 inc dirtyPlanes
 lda currentSector
 cmp #70
 bne @hazard
 lda floorZ+70
 sta feetZ
@hazard:
 lda clock
 and #63
 bne @out
 ldx currentSector
 lda planeType,x
 and #32
 beq @out
 lda hp
 sec
 sbc #5
 bcc @dead
 beq @dead
 sta hp
 lda #3
 sta fxRequest
 rts
@dead:
 lda #3
 sta mode
 lda #6
 sta fxRequest
 lda #0
 sta hp
@out:
 rts

.include "chase.inc"
.segment "CODE"
finishText:
 lda mode
 cmp #2
 bcc @done
 ldx #31
@next:
 lda screenLo,x
 ora paintOffset
 sta columnPtr
 lda screenHi,x
 sta columnPtr+1
 ldy #9
 lda #0
 sta (columnPtr),y
 iny
 lda mode
 cmp #2
 beq :+
 lda deadText,x
 jmp :++
: lda winText,x
: sta (columnPtr),y
 iny
 lda #0
 sta (columnPtr),y
 iny
 lda restartText,x
 sta (columnPtr),y
 iny
 lda #0
 sta (columnPtr),y
 dex
 bpl @next
@done:
 rts
