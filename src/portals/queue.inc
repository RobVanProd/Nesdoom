; The CPU can project the next view while the preceding one is on its
; way to the PPU. Each RAM page holds four pairs of 22-byte columns.
; A page crossing would spoil the fixed transfer time.
submitView:
 lda queued
 bne submitView
 lda #0
 sta half
 sta attrOffset
 lda paintOffset
 sta copyOffset
 eor #64
 sta paintOffset
 ldx #7
: lda digits,x
 sta queuedDigits,x
 lda digits+8,x
 sta queuedDigits+8,x
 lda colors,x
 sta queuedColors,x
 lda upperColors,x
 sta queuedUpper,x
 lda lowerColors,x
 sta queuedLower,x
 dex
 bpl :-
 lda actorBank
 sta actorQueued
 lda actorBank+1
 sta actorQueued+1
 lda hurt
 sta pendingHurt
 lda paused
 sta pendingPause
 lda visibleOam
 eor #(2 ^ 7)
 sta pendingOam
 cmp #7
 bne @alt
 jsr saveOam
 jmp @arm
@alt:
 ldx #0
: .repeat 8,I
 lda oam+32*I,x
 sta $0200+32*I,x
 .endrepeat
 inx
 cpx #32
 bne :-
@arm:
 jsr describeView
 lda #8
 sta proof
 lda #1
 sta queued
 rts

irq:
 pha
 txa
 pha
 tya
 pha
 sta $e000
 inc irqCount
 lda queued
 beq @done
 bit $2002
 bvs @over
 jsr sendHalf
 lda half
 beq @right
 lda #0
 sta queued
 jmp @done
@right:
 lda #16
 sta half
 lda #4
 sta attrOffset
 lda copyOffset
 ora #32
 sta copyOffset
 jmp @done
@over:
 inc missed
@done:
 pla
 tay
 pla
 tax
 pla
 rti

; Each PPU page owns one small record. A capture device can read the
; corresponding camera and actors without guessing the renderer's latency.
describeView:
 ldx #32
 lda front
 and #1
 beq :+
 ldx #0
: .repeat 5,I
 lda px+I
 sta cameraInfo+I,x
 .endrepeat
 .repeat 4,I
 lda cellID+I
 sta cameraInfo+5+I,x
 .endrepeat
 lda pitch
 sta cameraInfo+9,x
 lda ceilZ+4
 sta cameraInfo+10,x
 lda ceilZ+68
 sta cameraInfo+11,x
 lda ceilZ+76
 sta cameraInfo+12,x
 lda ceilZ+81
 sta cameraInfo+13,x
 lda floorZ+59
 sta cameraInfo+14,x
 lda floorZ+70
 sta cameraInfo+15,x
 lda liftStage
 sta cameraInfo+16,x
 lda target
 sta cameraInfo+17,x
 .repeat 8,I
 lda onScreen+I
 sta cameraInfo+18+I,x
 .endrepeat
 lda mode
 sta cameraInfo+26,x
 lda paused
 sta cameraInfo+27,x
 .repeat 4,I
 lda hp+I
 sta cameraInfo+28+I,x
 .endrepeat
 rts
