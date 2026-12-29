; The APU is written after the time-critical PPU and DMA work.
; No DPCM transfers. The two pulses, triangle and noise use native envelopes.
duck=$05ca
holdTone=$05cb
fadeStep=$05cc
audio:
 lda muted
 bne @silence
 lda paused
 beq @music
 lda mode
 cmp #1
 bne @music
@silence:
 lda #0
 sta $4015
 sta fxRequest
 sta holdTone
 rts
@music:
 lda #15
 sta $4015
 lda duck
 beq :+
 dec duck
: ldx fxRequest
 beq @clock
 lda #0
 sta fxRequest
 lda #11
 sta duck
 lda shapes-1,x
 sta $4000
 lda sweep-1,x
 sta $4001
 lda effectLo-1,x
 sta $4002
 lda effectHi-1,x
 sta $4003
 lda fxLoud-1,x
 sta $400c
 lda fxNoise-1,x
 sta $400e
 lda #8
 sta $400f
@clock:
 lda soundTime
 beq @beat
 dec soundTime
 ldx holdTone
 beq @exit
 dex
 stx holdTone
 lda amplitude,x
 sta $4004
@exit:
 rts
@beat:
 lda #6
 sta soundTime
 ldx soundIndex
 inc soundIndex
 lda bassHi,x
 beq @lead
 tay
 lda #25
 sta $4008
 lda bassLo,x
 sta $400a
 sty $400b
@lead:
 lda leadHi,x
 beq @drum
 tay
 lda #14
 sta holdTone
 lda #$b6
 sta $4004
 lda #8
 sta $4005
 lda leadLo,x
 sta $4006
 sty $4007
@drum:
 lda duck
 bne @exit
 lda drums,x
 beq @exit
 sta $400e
 ldy #0
 cmp #9
 bcc :+
 iny
: sty $400c
 lda #8
 sta $400f
 rts
amplitude: .byte $b0,$b1,$b1,$b1,$b1,$b1,$b1,$b2,$b2,$b2,$b3,$b3,$b4,$b5
; Pulse 1: arc discharge, core collapse, interlock, door servo, restored,
; player damage and a short target-lock warning before a hit.
shapes:   .byte $81,$83,$41,$83,$44,$83,$42
sweep:    .byte $82,$83,$08,$8c,$aa,$82,$08
effectLo: .byte $7c,$9b,$48,$ff,$86,$c2,$50
effectHi: .byte $09,$09,$02,$11,$08,$09,$00
fxLoud:   .byte 1,4,0,6,0,3,$10
fxNoise:  .byte 7,12,2,138,5,10,2

.segment "RODATA"
.include "music.inc"
.segment "CODE"
hideSprites:
 ldx #0
 lda #$ff
: sta $0200,x
 sta $0700,x
 inx
 bne :-
 ldx #55
: lda staticOam,x
 sta $0200,x
 sta $0700,x
 dex
 bpl :-
 rts
staticOam:
 .byte 201,1,32,80
 .repeat 13,I
 .byte 7+16*I,3,0,248
 .endrepeat
