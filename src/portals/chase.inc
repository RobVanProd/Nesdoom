; The two visible hostiles close in once per 16 controller polls.
; Use the same collision atlas and headroom as the player. A monster
; can climb a stair but cannot step up the side of a tall platform.
.macro closeAxis low,high,pos
 sec
 lda low,x
 sbc pos
 sta temps
 lda high,x
 sbc pos+1
 beq :+
 cmp #255
 bne @next
 lda temps
 cmp #253
 bcc @next
 bcs :++
: lda temps
 cmp #4
 bcs @next
:
.endmacro

chase:
 ldx onScreen
 jsr chaseOne
 ldx onScreen+4
chaseOne:
 cpx #ENCOUNT
 bcs @ignore
 lda objectAlive,x
 bne :+
@ignore: rts
: stx mob
 jsr getPosition
 ; A projected actor is within 96 samples on each axis. The low
 ; byte of the difference is consequently a signed displacement.
 sec
 lda qx
 sbc objectX,x
 sta sxsign
 jsr absacc
 sta dx
 sec
 lda qy
 sbc objectY,x
 sta sysign
 jsr absacc
 sta dy
 cmp dx
 bcs :+
 lda dx
: cmp #14
 bcc @done
 cmp #64
 bcs @done
 lsr a
 sta dist
 lda objectX,x
 sta qx
 lda objectXH,x
 sta qx+1
 lda objectY,x
 sta qy
 lda objectYH,x
 sta qy+1
 lda dx
 cmp dist
 bcc @testY
 ldy #0
 lda sxsign
 jsr approach
@testY:
 lda dy
 cmp dist
 bcc @testCell
 ldy #2
 lda sysign
 jsr approach
@testCell:
 jsr locate
 cpx #255
 beq @done
 lda cellToSector,x
 tax
 lda ceilZ,x
 sec
 sbc floorZ,x
 cmp #7
 bcc @done
 ldy mob
 lda objectSector,y
 tay
 lda floorZ,x
 sec
 sbc floorZ,y
 jsr absacc
 cmp #3
 bcc @clear
@done:
 rts
@clear:
 ; Check separation on both axes in the full 16-bit coordinates.
 stx oldCell
 ldx #ENCOUNT-1
@others:
 cpx mob
 beq @next
 lda objectAlive,x
 beq @next
 closeAxis objectX,objectXH,qx
 closeAxis objectY,objectYH,qy
 rts
@next:
 dex
 bpl @others
 ldx mob
 lda oldCell
 sta objectSector,x
 lda qx
 sta objectX,x
 lda qx+1
 sta objectXH,x
 lda qy
 sta objectY,x
 lda qy+1
 sta objectYH,x
 jsr whichBin
 ldx mob
 cmp objectBin,x
 beq :+
 sta objectBin,x
 lda #0
 sta objectMask
: lda #0
 sta actorTag
 inc mobSteps
 rts

approach:
 bmi @less
 lda qx,y
 clc
 adc #1
 sta qx,y
 bcc :+
 lda qx+1,y
 adc #0
 sta qx+1,y
: rts
@less:
 lda qx,y
 sec
 sbc #1
 sta qx,y
 bcs :+
 lda qx+1,y
 sbc #0
 sta qx+1,y
: rts
