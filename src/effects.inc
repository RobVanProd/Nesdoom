; Effects use pulse 1 and noise. Sector builds share them with the score.
; The APU envelopes run independently of the renderer.
; These writes follow the final PPU access in NMI.
audio:
.ifdef SECTORS
 lda musicActive
 bmi @done
 jsr playMusic
.else
 lda pressed
 and #$20
 beq @event
 lda muted
 eor #9
 sta muted
 eor #9
 sta $4015
@event:
 lda half
 beq @done
.endif
 ldx fxRequest
 beq @done
 lda #0
 sta fxRequest
 lda muted
 bne @done
.ifdef SECTORS
 lda #11
 sta reserveFX
 lda onlyFX
 beq :+
 lda #9
 bne :++
: lda #15
:
.else
 lda #9
.endif
 sta $4015
 lda pulseShape-1,x
 sta $4000
 lda pitchSweep-1,x
 sta $4001
 lda pitchLo-1,x
 sta $4002
 lda pitchHi-1,x
 sta $4003
 lda noiseDecay-1,x
 sta $400c
 lda noiseRate-1,x
 sta $400e
 lda #$08
 sta $400f
@done:
 rts

;                shot hit  pain door win  death
pulseShape: .byte $81, $82, $44, $04, $87, $89
pitchSweep: .byte $82, $83, $a3, $9d, $aa, $c3
pitchLo:    .byte $c0, $20, $e0, $00, $a9, $40
pitchHi:    .byte $09, $09, $08, $0a, $08, $09
noiseDecay: .byte $02, $03, $01, $07, $00, $08
noiseRate:  .byte $0b, $0c, $08, $8b, $04, $0d
