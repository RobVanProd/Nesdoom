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
.ifndef SECTORS
fresh:
 lda #SPAWNX
 sta px
 lda #SPAWNFX
 sta fx
 lda #SPAWNY
 sta py
 lda #SPAWNFY
 sta fy
.ifdef DETAIL
 sta lastFY
 lda fx
 sta lastFX
 lda #0
 sta bob
 sta hurt
 sta paused
 sta hitflash
.endif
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
 ldx #ENCOUNT-1
 lda #1
: sta alive,x
 dex
 bpl :-
 rts
logic:
 lda pressed
 and #$10
 beq @active
 lda mode
 cmp #1
.ifdef DETAIL
 bne @restart
 lda paused
 eor #1
 sta paused
 rts
@restart:
.else
 beq @active
.endif
 jsr fresh
.ifdef DETAIL
 lda #$ff
 sta target
 lda #0
 sta hitwall+16
.endif
 lda #1
 sta mode
 inc games
@active:
.ifdef DETAIL
 lda paused
 beq :+
 rts
:
.endif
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
 lda pressed
 and #$40
 beq @fire
 jsr use
@fire:
 lda cool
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
.ifdef DETAIL
 lda #1
 sta fxRequest
.endif
 lda #12
 sta cool
 ldx target
 bmi @done
 lda alive,x
 beq @done
 lda #0
 sta alive,x
 inc frags
.ifdef DETAIL
 inc fxRequest
 lda #4
 sta hitflash
.endif
@done:rts
; Cell read with per-door persistent state. Only four real source door groups.
getcell:
.ifdef DETAIL
 ; Columns are padded to 64 bytes to keep vertical steps within one page.
 ldx tx
 lda coll,x
 sta rowptr
 lda colh,x
 sta rowptr+1
 ldy ty
.else
 ldx ty
 lda rowl,x
 sta rowptr
 lda rowh,x
 sta rowptr+1
 ldy tx
.endif
 lda (rowptr),y
 cmp #$c0
 bcc :+
 and #7
 tax
 lda bits,x
 and doors
 beq @door
 lda #0
:
.ifdef DETAIL
 ; Return N from the cell itself, not from the door comparison.
 ; Bit 6 marks an open sector with sky.
 ora #0
.endif
 rts
@door:lda #$83
 rts
move:
 stx ang
 lda py
 sta ty
 clc
 lda fx
 adc mvx,x
 sta tf
 lda px
 adc sgx,x
 sta tx
 jsr getcell
 bmi @bx
 lda tx
 sta px
 lda tf
 sta fx
 jmp @y
@bx:inc blocks
@y:ldx ang
 clc
 lda fy
 adc mvy,x
 sta tf
 lda py
 adc sgy,x
 sta ty
 lda px
 sta tx
 jsr getcell
 bmi @by
 lda ty
 sta py
 lda tf
 sta fy
 rts
@by:inc blocks
 rts
use:
 ; Only reachable door if a central ray hit it within two tile widths.
 ldx #16
 lda hitwall,x
 cmp #$c0
 bcc @ex
 lda zbuf,x
 cmp #11
 bcs @ex
 lda hitwall,x
 and #7
 tax
 lda bits,x
 ora doors
.ifdef DETAIL
 cmp doors
 beq @end
 ldx #4
 stx fxRequest
.endif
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
 cmp #3
 bcs @end
 lda #2
 sta mode
.ifdef DETAIL
 lda #5
 sta fxRequest
.endif
@end:rts
.endif
absacc:
 bpl :+
 eor #$ff
 clc
 adc #1
: rts
