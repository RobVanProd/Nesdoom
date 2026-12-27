; Native 2A03/2A07 music. A fractional accumulator advances the
; 96-second song at the same tempo on either region. There is no DMC.
; NMI runs this after the PPU deadline. Preserve both the PRG mapping
; and the register selection in case a foreground switch was interrupted.
startMusic:
 ; Keep NMI out of the two-byte pointer while restarting a game.
 lda #128
 sta musicActive
 lda #<song
 sta songPtr
 lda #>song
 sta songPtr+1
 lda #0
 sta beat
 sta beat+1
 sta reserveFX
 sta musicActive
 rts

playMusic:
 lda mode
 beq @done
 lda muted
 bne @done
 lda onlyFX
 bne @done
 lda musicActive
 bne @next
 lda #15
 sta $4015
 lda #8
 sta $4005
 inc musicActive
@next:
 lda reserveFX
 beq :+
 dec reserveFX
: lda beat
 clc
 adc #<TEMPO
 sta beat
 lda beat+1
 adc #>TEMPO
 sta beat+1
 bcs playRow
@done:
 rts

playRow:
 lda #7
 sta $8000
 lda #5
 sta $8001
 ldy #0
 lda (songPtr),y
 sta harmony
 iny
 lda (songPtr),y
 sta melody
 lda songPtr
 and #2
 bne @map
 ldy #2
 lda (songPtr),y
 and #64
 sta drum
 lda harmony
 and #192
 asl a
 rol a
 rol a
 sta tone
 lda drum
 lsr a
 lsr a
 lsr a
 lsr a
 ora tone
 tax
 beq @map
 ; The linear counter gates the bass pluck independently of the pulses.
 lda #32
 sta $4008
 lda bassL,x
 sta $400a
 lda bassH,x
 ora #8
 sta $400b
@map:
 lda mappedA
 sta $8001
 lda bankSelect
 sta $8000
 lda melody
 and #63
 beq @fx
 cmp #1
 bne @lead
 lda #$30
 sta $4004
 jmp @fx
@lead:
 tax
 lda #$99
 sta $4004
 lda pulseL,x
 sta $4006
 lda pulseH,x
 ora #$10
 sta $4007
@fx:
 lda reserveFX
 bne @advance
 lda harmony
 and #63
 beq @percussion
 cmp #1
 bne @second
 lda #$30
 sta $4000
 jmp @percussion
@second:
 tax
 lda #8
 sta $4001
 lda #$56
 sta $4000
 lda pulseL,x
 sta $4002
 lda pulseH,x
 ora #$10
 sta $4003
@percussion:
 lda melody
 and #192
 beq @advance
 asl a
 rol a
 rol a
 tax
 lda drumVolume-1,x
 sta $400c
 lda drumPitch-1,x
 sta $400e
 lda #0
 sta $400f
@advance:
 clc
 lda songPtr
 adc #2
 sta songPtr
 bcc :+
 inc songPtr+1
: cmp #<songEnd
 bne @done
 lda songPtr+1
 cmp #>songEnd
 bne @done
 lda #<song
 sta songPtr
 lda #>song
 sta songPtr+1
@done:
 rts

drumVolume: .byte $10+2,$10+6,$10+5
drumPitch: .byte 3,13,8
.include "tones.inc"
