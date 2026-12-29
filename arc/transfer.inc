; The CPU can project the next view while the preceding one is on its
; way to the PPU. Each RAM page holds four pairs of 25-byte columns.
; A page crossing would spoil the fixed transfer time.
; Standard build leaves one complete free refresh between upload pairs.
; Faster builds can use both available slots. No catch-up bursts.
cooldown20=$05db
.ifdef PACE25
; Start with the longer interval while the producer fills its two
; buffers. Then repeat the same five-view rhythm every twelve NMIs.
pacePattern: .byte 2,1,2,1,1
nextRate:
 ldx cadence
 lda pacePattern,x
 sta cooldown20
 inx
 cpx #5
 bcc :+
 ldx #0
: stx cadence
 rts
.endif
submitView:
 lda queued
 bne submitView
.if .not (.defined(UNCAPPED) .or .defined(PACE25))
 lda cooldown20
 bne submitView
.endif
 lda #11
 sta proof
 lda #0
 sta half
 sta attrOffset
 lda paintOffset
 sta copyOffset
 eor #64
 sta paintOffset
 ; status writes the pending digits after the previous handoff.
 ; The map deliberately keeps those values until play resumes.
 lda actorBank
 sta actorQueued
 lda actorBank+1
 sta actorQueued+1
.ifdef WALL_BANKS
 ldx room
.ifdef LIVE_PANELS
 ; Keep the eight finishes aligned to the picture about to publish.
 ; Six refreshes per phase. The game clock freezes on the field guide.
 lda bayClock
 and #6
 asl a
 asl a
 asl a
 adc #16
 adc baySkin,x
.else
 lda baySkin,x
.endif
 sta pendingSkin
.endif
 lda hurt
 sta pendingHurt
 lda paused
 sta pendingPause
 jsr describeView
 jsr planScroll
 lda #8
 sta proof
 lda #1
 sta queued
 rts

irq:
 pha
 sta $e000
 lda hudIRQ
 beq @transfer
 ; Both R1 patterns draw a blank first scanline so a prefetch
 ; from the old bank cannot leave a seam at the split.
 lda #1
 sta $8000
 lda #HUD_BANK
 sta $8001
 lda bankSelect
 sta $8000
 ; Restore normal colors and cancel horizontal motion for the HUD.
 lda #$1e
 sta $2001
 lda #0
 sta $2005
 sta $2005
 sta hudIRQ
 lda front
 sta $2000
.ifdef INSTRUMENTS
 ; The first split is now sixteen scanlines earlier. Leave the
 ; upload IRQ and sprite-zero witness at their original position.
 lda #22
.else
 lda #6
.endif
 sta $c000
 sta $c001
 sta $e001
 txa
 pha
 jsr prepScroll
 pla
 tax
 pla
 rti
@transfer:
 txa
 pha
 tya
 pha
 inc irqCount
.ifdef PACE25
 lda cooldown20
 bne @done
.endif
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
 lda gatePos
 sta cameraInfo+10,x
 lda gateEdge
 sta cameraInfo+11,x
 lda activeRelay
 sta cameraInfo+12,x
 lda wave
 sta cameraInfo+13,x
 lda bayClock
 sta cameraInfo+14,x
 lda liftZ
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

; Use at most one tile of scroll in either direction. On an ordinary
; three-refresh turn the old field leads four pixels before the flip.
; The incoming one starts four pixels behind its center. Longer turns
; can settle over more refreshes. Only pan toward an actual submission.
planScroll:
 lda #0
 sta scrollOut
 sta pendingBytes
 sta pendingPan
 sta scrollIn
 lda paused
 bne @remember
 lda mode
 cmp #1
 bne @remember
 sta pendingPan
 lda oamidx
 sec
 sbc #actorBytes
 sta pendingBytes
 lda allowPan
 beq @remember
 lda yaw
 sec
 sbc publishedYaw
 beq @remember
 bmi @left
 jsr @amount
 lda lead,x
 sta scrollOut
 lda #0
 sec
 sbc follow,x
 sta scrollIn
 jmp @remember
@left:
 eor #255
 clc
 adc #1
 jsr @amount
 lda follow,x
 sta scrollIn
 lda #0
 sec
 sbc lead,x
 sta scrollOut
@remember:
 lda yaw
 sta publishedYaw
 rts
@amount:
 cmp #7
 bcc :+
 lda #7
: tax
 rts
lead:   .byte 0,1,2,4,4,5,6,8
follow: .byte 0,1,2,4,7,8,8,8

; This runs after the HUD split. DMA has already copied the active
; page to OAM. Correct only world-object X positions for the next
; refresh. Gun, reticle, border, map and status text stay fixed.
prepScroll:
.ifdef PACE25
 lda cooldown20
 bne @settle
.endif
 lda queued
 beq @settle
 lda half
 beq @advance
 lda pendingOam
 sta shiftPage
 lda pendingBytes
 sta activeBytes
 tax
 lda scrollIn
 sta scrollNext
 lda pendingPan
 sta allowPan
 lda #0
 sec
 sbc scrollNext
 jmp @shift
@advance:
 lda scrollOut
 jmp @active
@settle:
 ; The outermost position settles over three refreshes. This
 ; table is only used until there is a new view to lead into.
 lda scrollNow
 clc
 adc #8
 tax
 lda residual,x
@active:
 sta scrollNext
 lda visibleOam
 sta shiftPage
 ldx activeBytes
 lda scrollNow
 sec
 sbc scrollNext
@shift:
 beq @done
 cpx #0
 beq @done
 sta scrollDiff
 lda shiftPage
 cmp #2
 beq @pageA
@pageB:
 lda $0700+actorBytes-1,x
 clc
 adc scrollDiff
 sta $0700+actorBytes-1,x
 txa
 sec
 sbc #4
 tax
 bne @pageB
 rts
@pageA:
 lda $0200+actorBytes-1,x
 clc
 adc scrollDiff
 sta $0200+actorBytes-1,x
 txa
 sec
 sbc #4
 tax
 bne @pageA
@done:
 rts

residual: .byte 251,253,0,254,0,0,0,0,0,0,0,0,0,2,0,3,5
