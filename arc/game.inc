; The controller is sampled once per vblank. Move for every sample and
; retain button edges, even when a tap starts and ends within one view.
fresh:
 lda #0
 sta frags
.ifdef LIGHTING
 sta lightSetting
.endif
 sta doors
 sta nextWave
 sta relayCount
 sta shots
 sta hits
 sta respawns
 sta killHigh
 sta yaw
 sta stride
 sta paused
 sta bobFrame
 sta progress
 ldx #BAYS
: sta switchMask,x
 sta clearedWaves,x
 sta removedBots,x
 dex
 bpl :-
 lda #1
 sta room
 sta zone
 sta risk
 lda roomEntry
 beq :+
 inc risk
: lda #6
 sta actorBank
 sta actorQueued
 lda #7
 sta actorBank+1
 sta actorQueued+1
newLife:
 lda #0
 sta simClock
 sta fireEdge
 sta gatePos
 sta gateDir
 sta gateEdge
 sta pitch
 sta hurt
 sta hitflash
 sta cool
 sta fy
 sta fx
 sta yaw
 sta paused
 lda #16
 sta px
 lda #48
 sta py
 lda #32
 sta feetZ
 lda #46
 sta eyeZ
 lda #99
 sta hp
 lda #60
 sta ammo
 jmp enterRoom

enterRoom:
 ldx room
 stx zone
 lda bayLength,x
 sta length
 lda bayNorth,x
 sta lowY
 lda baySouth,x
 sta highY
 lda bayProfile,x
 sta ramp
 lda bayEnd,x
 sta powerDir
 lda bayPanel,x
 sta power
 lda switchMask,x
 sta activeRelay
 lda #0
 sta wave
 sta liftZ
 sta liftStage
 sta liftClock
 sta bayClock
 sta lockTick
 sta nextWave
 sta struck
 sta msg
 sta unitCount
 sta enemyHp
 sta enemyHp+1
 sta enemyFlash
 sta enemyFlash+1
 sta underFire
 lda #$ff
 sta target
 sta onScreen
 sta onScreen+4
 jsr buildFloor
 lda activeRelay
 bne :+
 ldy room
 lda clearedWaves,y
 sta wave
 lda bayWaves,y
 clc
 adc risk
 sec
 sbc #1
 cmp wave
 beq :+
 jsr beginWave
: rts

inputs:
 lda inputWrite
 sta tickInput
 lda #0
 sta pressed
 sta motion
 ; Start applies to a whole input batch. Don't move before freezing the
 ; clock, even if Up and Start arrived on different vblanks.
 ldx inputRead
@scan:
 cpx tickInput
 beq @next
 lda pressQueue,x
 and #$10
 bne @toggle
 inx
 txa
 and #queueMask
 tax
 jmp @scan
@toggle:
 ldx tickInput
 stx inputRead
 jmp @switch
@next:
 ldx inputRead
 cpx tickInput
 beq @done
 lda keyQueue,x
 sta keys
.ifdef LIGHTING
 ; Latch Select with the B edge in this sample. A tap can be over
 ; before the renderer consumes the rest of the controller queue.
 lda pressQueue,x
 and #$40
 beq @ordinary
 lda keys
 and #$2f
 cmp #$20
 bne @ordinary
 txa
 pha
 jsr cycleLamp
 pla
 tax
 jmp @masked
@ordinary:
 lda keys
.endif
 ; Qualify B on the sample which raised it. A later release can't
 ; change a strafe into an interaction (or erase a deliberate tap).
 and #3
 beq :+
@masked:
 lda pressQueue,x
 and #$bf
 jmp :++
: lda pressQueue,x
: ora pressed
 sta pressed
 inx
 txa
 and #queueMask
 sta inputRead
 lda mode
 cmp #1
 bne @next
 lda paused
 bne @next
 inc simClock
 jsr move
 jmp @next
@done:
 jmp @play
@switch:
 lda mode
 cmp #1
 bne @start
 lda paused
 eor #1
 sta paused
 rts
@start:
 inc games
 lda mode
 cmp #2
 bne @continue
 jsr fresh
 jmp @revive
@continue:
 inc respawns
 jsr newLife
@revive:
 lda #1
 sta mode
 rts
@play:
 lda paused
 beq @active
.ifdef LIGHTING
 lda pressed
 and #$40
 beq :+
 jsr cycleLamp
:
.endif
 lda pressed
 and #$80
 beq @quiet
 lda muted
 eor #1
 sta muted
@quiet:
 rts
@active:
 lda mode
 cmp #1
 bne @exit
 ; Movement responds to every sample. Enemy attack, lift and weapon clocks
 ; must not accelerate on a faster renderer. Keep short shots across views.
 lda pressed
 and #$80
 ora fireEdge
 sta fireEdge
 lda simClock
 cmp #3
 bcs @timed
 jsr senseFeet
 jmp @interact
@timed:
 sbc #3
 sta simClock
 lda fireEdge
 ora pressed
 sta pressed
 lda #0
 sta fireEdge
 inc bayClock
 inc timeLo
 bne :+
 inc timeHi
: lda motion
 beq :+
 inc stride
: jsr tilt
 jsr elevator
 jsr senseFeet
 jsr updateGate
 jsr fight
 lda lockTick
 beq :+
 dec lockTick
: lda mode
 cmp #1
 bne @exit
@interact:
 lda pressed
 and #$40
 beq @exit
 jmp action
@exit:
 rts

.ifdef LIGHTING
cycleLamp:
 ldx lightSetting
 inx
 cpx #3
 bcc :+
 ldx #0
: stx lightSetting
 rts
.endif

senseFeet:
 ldy py
 lda heightMap,y
 asl a
 asl a
 clc
 adc #32
 sta feetZ
 adc #14
 sta eyeZ
 rts

tilt:
 lda keys
 and #$20
 beq @restore
 lda keys
 and #8
 beq :+
 lda pitch
 cmp #3
 beq @done
 inc pitch
 rts
: lda keys
 and #4
 beq @done
 lda pitch
 cmp #253
 beq @done
 dec pitch
 rts
@restore:
 lda pitch
 beq @done
 bmi :+
 dec pitch
 rts
: inc pitch
@done:
 rts

move:
 lda yaw
 sta travelYaw
 lda keys
 and #3
 beq @walk
 lda keys
 and #$40
 bne @strafe
 lda keys
 lsr a
 bcc :+
 inc yaw
: lsr a
 bcc :+
 dec yaw
: lda yaw
 sta travelYaw
@walk:
 lda keys
 and #$20
 bne @stay
 lda keys
 and #$0c
 beq @stay
 and #4
 beq @step
 lda travelYaw
 eor #$80
 jmp @turned
@stay:
 rts
@strafe:
 lda keys
 lsr a
 lda travelYaw
 bcc :+
 clc
 adc #64
 jmp @turned
: sec
 sbc #64
@turned:
 sta travelYaw
@step:
 ldx travelYaw
 lda sinMove,x
 jsr sign
 clc
 adc fy
 sta temp
 txa
 adc py
 tay
 sec
 sbc lowY
 cmp #4
 bcc @x
 lda highY
 sty temp2
 sec
 sbc temp2
 cmp #5
 bcc @x
 ; Keep the collision radius within the jambs during a crossing.
 lda length
 sec
 sbc px
 cmp #5
 bcc @throat
 lda px
 cmp #4
 bcs @stepY
@throat:
 cpy #40
 bcc @x
 cpy #56
 bcs @x
@stepY:
 ldx py
 lda heightMap,y
 sec
 sbc heightMap,x
 cmp #2
 bcc @allowY
 cmp #$fe
 bcc @x
@allowY:
 sty py
 lda temp
 sta fy
 inc motion
@x:
 lda travelYaw
 clc
 adc #64
 tax
 lda sinMove,x
 jsr sign
 clc
 adc fx
 sta temp
 txa
 adc px
 tay
 cmp #255
 beq @west
 cmp #4
 bcc @west
 lda length
 sec
 sty temp2
 sbc temp2
 cmp #5
 bcs @allowX
 lda #1
 bne @test
@west:
 lda #2
@test:
 cmp gateEdge
 bne @exit
 lda gatePos
 cmp #14
 bcc @exit
 lda py
 cmp #40
 bcc @exit
 cmp #56
 bcs @exit
 cpy #255
 beq @left
 cpy length
 bcc @allowX
 lda length
 sta otherWidth
 inc room
 lda #2
 sta gateEdge
 ldy #0
 beq @transition
@left:
 ldy length
 sty otherWidth
 dec room
 ldx room
 ldy bayLength,x
 dey
 lda #1
 sta gateEdge
@transition:
 ldx room
 cpy #0
 beq :+
 inx
 bne :++
: dex
: stx otherRoom
 sty px
 lda temp
 sta fx
 inc motion
 lda #22
 sta doorHold
 jmp enterRoom
@allowX:
 sty px
 lda temp
 sta fx
 inc motion
@exit:
 rts

sign:
 ldx #0
 cmp #128
 bcc :+
 dex
: rts

; Only one interlock may be in motion. A contact switch holds it while
; the player is in the aperture, even if movement stops between bays.
updateGate:
 lda gateEdge
 beq @done
 lda gateDir
 beq @hold
 bmi @closing
 lda gatePos
 clc
 adc #2
 sta gatePos
 cmp #16
 bcc @done
 lda #0
 sta gateDir
 rts
@hold:
 lda py
 cmp #40
 bcc @away
 cmp #56
 bcs @away
 jsr gateDistance
 cmp #9
 bcc @done
 cmp #27
 bcs @away
 dec doorHold
 bne @done
@away:
 lda #255
 sta gateDir
@closing:
 jsr gateDistance
 cmp #6
 bcs @drop
 lda py
 cmp #40
 bcc @drop
 cmp #56
 bcs @drop
 lda #1
 sta gateDir
 lda #60
 sta doorHold
 rts
@drop:
 lda gatePos
 sec
 sbc #4
 bcc :+
 sta gatePos
 bne @done
: lda #0
 sta gatePos
 sta gateDir
 sta gateEdge
@done:
 rts

gateDistance:
 lda gateEdge
 cmp #1
 beq :+
 lda px
 rts
: lda length
 sec
 sbc px
 rts

action:
 lda activeRelay
 bne @hatch
 lda px
 sec
 sbc power
 jsr absacc
 cmp #16
 bcs @hatch
 lda powerDir
 bne :+
 lda py
 sec
 sbc lowY
 jmp :++
: lda highY
 sec
 sbc py
: cmp #16
 bcs @hatch
 jmp relay
@hatch:
 lda py
 cmp #36
 bcc @exit
 cmp #60
 bcs @exit
 lda gateEdge
 bne @exit
 ldx room
 lda px
 cmp #24
 bcs @east
 cpx #1
 beq locked
 dex
 lda #2
 bne @open
@east:
 lda length
 sec
 sbc px
 cmp #25
 bcs @exit
 lda activeRelay
 beq locked
 cpx #BAYS
 beq @won
 inx
 lda #1
@open:
 sta gateEdge
 stx otherRoom
 lda bayLength,x
 sta otherWidth
 lda #96
 sta doorHold
 lda #1
 sta gateDir
 inc doors
 lda #4
 sta fxRequest
@exit:
 rts
@won:
 lda #1
 sta paused
 lda #2
 sta mode
 lda #5
 sta fxRequest
 rts
locked:
 lda #20
 sta lockTick
 lda #3
 sta fxRequest
 rts

relay:
 lda ramp
 beq @online
 lda feetZ
 cmp #44
 bcc locked
@online:
 lda unitCount
 ora nextWave
 bne locked
 ldx room
 lda #1
 sta switchMask,x
 sta activeRelay
 inc relayCount
 lda #60
 sta ammo
 lda hp
 clc
 adc #24
 cmp #100
 bcc :+
 lda #99
: sta hp
 lda #5
 sta fxRequest
@done:
 rts

; A freight lift waits for the player at the foot of the high bay.
; Every change updates both collision and rendering before the next view.
elevator:
 lda ramp
 cmp #3
 bcc elevatorExit
 jsr platformY
 cmp #24
 bcs @off
 lda liftStage
 bne @go
 lda #1
 sta liftStage
 lda #9
 sta liftClock
 rts
@off:
 lda liftStage
 beq elevatorExit
@go:
 dec liftClock
 bne elevatorExit
 lda liftStage
 cmp #2
 beq @down
 bcs @lower
 lda liftZ
 clc
 adc #4
 sta liftZ
 cmp #12
 bcc @motion
 lda #2
 sta liftStage
 lda #64
 bne @wait
@down:
 lda #3
 sta liftStage
@lower:
 lda liftZ
 sec
 sbc #4
 sta liftZ
 bne @motion
 sta liftStage
 sta liftClock
 jmp writeLift
@motion:
 lda #4
@wait:
 sta liftClock
 jmp writeLift
elevatorExit:
 rts
writeLift:
 lda liftZ
 lsr a
 lsr a
 ldx ramp
 cpx #3
 bne @south
 .repeat 24,I
 sta heightMap+I
 .endrepeat
 rts
@south:
 .repeat 24,I
 sta heightMap+72+I
 .endrepeat
@exit:
 rts
platformY:
 lda py
 ldx ramp
 cpx #2
 beq :+
 cpx #4
 bne @exit
: lda #95
 sec
 sbc py
@exit:
 rts

buildFloor:
 lda #0
 .repeat 96,I
 sta heightMap+I
 .endrepeat
 ldx ramp
 dex
 cpx #2
 bcc :+
 rts
: cpx #1
 bne :+
 jmp @south
:
 .repeat 32,I
 lda #(4-I/8-(I<8))
 sta heightMap+I
 .endrepeat
 rts
@south:
 .repeat 32,I
 lda #(4-I/8-(I<8))
 sta heightMap+95-I
 .endrepeat
@done:
 rts

.include "combat.inc"
