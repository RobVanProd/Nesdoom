; Two live sentries per wave. A sweep drone moves along the bay.
; A heavier guard patrols the landing, riding the same floor as the player.
beginWave:
 inc wave
 lda #2
 sta unitCount
 ldx #1
@unit:
 lda #0
 sta enemyFlash,x
 sta enemyWind,x
 sta enemyAlert,x
 sta enemyFace,x
 lda length
 sec
 sbc #21
 sta enemyX,x
 lda room
 clc
 adc wave
 adc timeLo
 and #31
 clc
 adc #46
 cpx #1
 bne :+
 adc #20
: sta enemyCharge,x
 lda wave
 eor room
 and #1
 sta enemyKind,x
 lda #48
 cpx #0
 beq @front
 lda #1
 sta enemyFace,x
 lda #1
 sta enemyKind,x
 lda powerDir
 bne @south
 lda lowY
 clc
 adc #11
 jmp @front
@south:
 lda highY
 sec
 sbc #12
@front:
 sta enemyY,x
 tay
 lda heightMap,y
 asl a
 asl a
 sta enemyZ,x
 lda enemyKind,x
 asl a
 clc
 adc risk
 adc #2
 sta enemyHp,x
 ldy room
 lda removedBots,y
 and botBit,x
 beq :+
 lda #0
 sta enemyHp,x
 dec unitCount
: dex
 bmi :+
 jmp @unit
:
 rts
botBit:
 .byte 1,2

fight:
 lda hurt
 beq :+
 dec hurt
: lda hitflash
 beq :+
 dec hitflash
: lda cool
 beq @ready
 dec cool
 beq @ready
 jmp @bots
@ready:
 lda keys
 ora pressed
 and #$80
 beq @recharge
 lda ammo
 beq @recharge
 dec ammo
 inc shots
 lda #1
 sta fxRequest
 lda #4
 sta cool
 ldx target
 bmi @bots
 lda enemyHp,x
 beq @bots
 inc hits
 lda #3
 sta hitflash
 sta enemyFlash,x
 dec enemyHp,x
 bne @bots
 inc frags
 lda frags
 cmp #100
 bcc :+
 lda #0
 sta frags
 inc killHigh
: lda #5
 sta enemyFlash,x
 ldy room
 lda removedBots,y
 ora botBit,x
 sta removedBots,y
 dec unitCount
 bne @kill
 lda wave
 sta clearedWaves,y
 lda #0
 sta removedBots,y
 lda bayWaves,y
 clc
 adc risk
 sec
 sbc #1
 cmp wave
 beq @kill
 lda #22
 sta nextWave
@kill:
 lda #2
 sta fxRequest
 jmp @bots
@recharge:
 lda timeLo
 and #3
 bne @bots
 lda ammo
 cmp #60
 bcs @bots
 inc ammo
@bots:
 lda nextWave
 beq @active
 dec nextWave
 bne @active
 jmp beginWave
@active:
 lda #0
 sta underFire
 ldx #1
@agent:
 lda enemyFlash,x
 beq :+
 dec enemyFlash,x
: lda enemyHp,x
 beq @next
 jsr patrol
 jsr combat
@next:
 dex
 bpl @agent
 rts

patrol:
 lda timeLo
 and #3
 bne @height
 lda enemyFace,x
 beq @east
 dec enemyX,x
 lda enemyX,x
 cmp #15
 bcs @height
 lda #0
 sta enemyFace,x
 beq @height
@east:
 inc enemyX,x
 lda length
 sec
 sbc enemyX,x
 cmp #12
 bcs @height
 lda #1
 sta enemyFace,x
@height:
 ldy enemyY,x
 lda heightMap,y
 asl a
 asl a
 sta enemyZ,x
 rts

; A warning flashes before the sentry hits the point it aimed at.
; A short run or strafe after the lock will carry the player clear.
combat:
 lda enemyWind,x
 beq @track
 inc underFire
 dec enemyWind,x
 bne @done
 lda px
 sec
 sbc oldX,x
 jsr absacc
 cmp #6
 bcs @done
 lda py
 sec
 sbc oldY,x
 jsr absacc
 cmp #6
 bcs @done
 lda hp
 beq @done
 lda #13
 sta hurt
 lda #6
 sta fxRequest
 lda risk
 asl a
 clc
 adc enemyKind,x
 adc #4
 sta temp
 lda hp
 sec
 sbc temp
 bcc @dead
 bne @hurt
@dead:
 lda #1
 sta paused
 lda #3
 sta mode
 lda #0
@hurt:
 sta hp
 rts
@track:
 dec enemyCharge,x
 bne @done
 lda px
 sta oldX,x
 lda py
 sta oldY,x
 lda #16
 sta enemyWind,x
 lda #7
 sta fxRequest
 lda timeLo
 eor enemyX,x
 and #31
 clc
 adc #61
 ldy risk
 cpy #1
 beq :+
 sec
 sbc #19
: sta enemyCharge,x
@done:
 rts
