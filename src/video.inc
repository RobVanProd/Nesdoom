; The visible page is unchanged until both halves and the corresponding OAM
; are ready. PPUCTRL increment 32 streams a complete column at a time.
initTitle:
 ; Load colors at the start of vblank. Even during forced blank the
 ; PPU can show the palette entry under its address on a visible line.
 lda #$3f
 sta $2006
 lda #0
 sta $2006
 tax
: lda titlePalette,x
 sta $2007
 inx
 cpx #16
 bne :-
 jsr leavePalette
 ldx #$20
 stx $2006
 sta $2006
 ldx #4
 tay
: sta $2007
 iny
 bne :-
 dex
 bne :-
 ; Title data is a list of (high,low,length,tiles...) runs.
 lda #<titleRuns
 sta strptr
 lda #>titleRuns
 sta strptr+1
@run:
 ldy #0
 lda (strptr),y
 beq titleDone
 sta $2006
 iny
 lda (strptr),y
 sta $2006
 iny
 lda (strptr),y
 tax
: iny
 lda (strptr),y
 sta $2007
 dex
 bne :-
 tya
 sec
 adc strptr
 sta strptr
 bcc @run
 inc strptr+1
 jmp @run
 ; Leave palette space via $3f00 to avoid corrupting the palette on
 ; early PPUs. Both writes to $2006 are paired.
leavePalette:
 lda #$3f
 sta $2006
 lda #0
 sta $2006
 sta $2006
 sta $2006
titleDone:
 rts

initGame:
 lda #0
 sta $2001
 bit $2002
 ; The palette fits in the current vblank. The 2 KiB nametable
 ; clear can then run into the active picture with a black backdrop.
 lda #$3f
 sta $2006
 lda #0
 sta $2006
 tax
: lda palettes,x
 sta $2007
 inx
 cpx #32
 bne :-
 jsr leavePalette
 lda #$20
 sta $2006
 lda #0
 sta $2006
 ; Both nametables, including attributes, under forced blank.
 ldx #8
 ldy #0
: sta $2007
 iny
 bne :-
 dex
 bne :-
 .repeat 2,P
 lda #$23+4*P
 sta $2006
 lda #0
 sta $2006
 tax
: lda dashboard,x
 sta $2007
 inx
 bpl :-
 lda #$23+4*P
 sta $2006
 lda #$f0
 sta $2006
 ldx #0
: lda panelColors,x
 sta $2007
 inx
 cpx #8
 bne :-
 .endrepeat
.ifdef SECTORS
 lda #2
 sta playCHR
.endif
 lda #$1e
 sta playMask
 jsr hideSprites
 lda #$ff
 sta target
 lda #$24
 sta dest
 lda #$27
 sta destAttr
 lda #$a0
 sta front
 rts

; Buffers use 32-byte strides so the indexed reads never cross a
; page. The two regions split their transfers at different rows.
.ifdef SECTORS
 FIRST_ROW=1
 .ifdef INSTRUMENTS
 VIEW_ROWS=23
 .else
 VIEW_ROWS=25
 .endif
 ATTR_ROWS=7
.else
 FIRST_ROW=2
 VIEW_ROWS=22
 ATTR_ROWS=6
.endif
.macro pushColumns begin, count, lastRows
 ldy dest
 .repeat count,I
 sty $2006
 lda #32*FIRST_ROW+begin+I
 ora half
 sta $2006
 .repeat VIEW_ROWS,R
 .if I+1 < count .or R < lastRows
 .ifdef SECTORS
 lda columns+128*(begin+I)+R,x
 .else
 lda viewh+32*R+begin+I,x
 .endif
 sta $2007
 .endif
 .endrepeat
 .endrepeat
.endmacro

.ifdef BANK_UPLOAD
.pushseg
.segment "UPLOAD"
.endif
sendHalf:
 ; If drawing ever overruns, keep the old display for another refresh.
 ; A set flag at entry might be arbitrarily old. Only accept a fresh hit.
 bit $2002
 bvc @hit
.ifndef SECTORS
 inc missed
.endif
 lda nmic
: cmp nmic
 beq :-
: bit $2002
 bvs :-
@hit:
 bit $2002
 bvc @hit
 lda #0
.ifdef SECTORS
 ; The dashboard IRQ has already restored plain colors. Match its
 ; border on upload frames. Keep the calibrated three-cycle delay.
 bit playMask
.endif
 sta $2001
 lda #5
 sta proof
 inc publishing
 lda #$a4
 sta $2000
.ifdef SECTORS
 ldx copyOffset
.else
 ldx half
.endif
.ifdef SECTORS
 .ifdef PAL
 pushColumns 0,11,18
 .elseif .defined(INSTRUMENTS)
 ; 11 x 23 + 20 before the NMI. Keep 95 playfield tiles for vblank.
 pushColumns 0,12,20
 .else
 pushColumns 0,12,9
 .endif
.elseif .defined(PAL)
 pushColumns 0,10,22
.else
 pushColumns 0,11,12
.endif
.ifdef SECTORS
 lda half
 beq :+
 ; Update the two enemy banks only when the matching OAM and
 ; nametable are ready. Restore a possibly interrupted bank selection.
 lda #4
 sta $8000
 lda actorQueued
 sta $8001
 lda #5
 sta $8000
 lda actorQueued+1
 sta $8001
.ifdef WALL_BANKS
 ; Switch wall materials during the same forced blank as the sentries.
 lda #0
 sta $8000
 lda pendingSkin
 sta $8001
.endif
 lda bankSelect
 sta $8000
:
.endif
 inc publishing
 lda #6
 sta proof
: lda publishing
 bne :-
 rts

; Rendering stays disabled across the interrupt. Neither the PPU address
; nor its vertical increment changes. The MMC3 path finishes 132 PAL
; or 116 NTSC tiles, followed by four digits and 28 attribute bytes.
; Keep the pre-vblank burst short enough even on a PAL lower border.
finishHalf:
.ifdef SECTORS
 ldx copyOffset
 .ifdef PAL
 .repeat 7,R
 lda columns+128*10+18+R,x
 sta $2007
 .endrepeat
 pushColumns 11,5,25
 .elseif .defined(INSTRUMENTS)
 .repeat 3,R
 lda columns+128*11+20+R,x
 sta $2007
 .endrepeat
 pushColumns 12,4,23
 .else
 .repeat 16,R
 lda columns+128*11+9+R,x
 sta $2007
 .endrepeat
 pushColumns 12,4,25
 .endif
 ; Two counters per half. On the taller panel, the top digits
 ; start one tile row earlier and the lower patterns are 16 IDs later.
 lda front
 sta $2000
 ldx attrOffset
 .repeat 2,I
 .ifdef INSTRUMENTS
 lda destAttr
 sta $2006
 lda hudUpper+I,x
 sta $2006
 lda queuedDigits+I*2,x
 sta $2007
 lda queuedDigits+I*2+1,x
 sta $2007
 .endif
 lda destAttr
 sta $2006
 lda hudLeft+I,x
 sta $2006
 lda queuedDigits+I*2,x
 .ifdef INSTRUMENTS
 clc
 adc #16
 .endif
 sta $2007
 lda queuedDigits+I*2+1,x
 .ifdef INSTRUMENTS
 ; The preceding index is at most 227, so carry remains clear.
 adc #16
 .endif
 sta $2007
 .endrepeat
 ldx copyOffset
.else
 ldx half
.ifdef PAL
 ; PAL has fewer CPU cycles from sprite zero to vblank, but a much
 ; longer vblank. Complete six full columns before the attribute writes.
 pushColumns 10,6,22
.else
 .repeat 10,R
 lda viewh+32*(12+R)+10,x
 sta $2007
 .endrepeat
 pushColumns 11,5,22
.endif
 lda destAttr
 sta $2006
 ldx attrOffset
 lda hudLeft,x
 sta $2006
 .repeat 4,I
 .if I=2
 lda destAttr
 sta $2006
 lda hudRight,x
 sta $2006
 .elseif I=1 .or I=3
 lda destAttr
 sta $2006
 .if I=1
 lda hudLeft,x
 .else
 lda hudRight,x
 .endif
 clc
 adc #1
 sta $2006
 .endif
 lda digits+I,x
 sta $2007
 lda digits+8+I,x
 sta $2007
 .endrepeat
 lda front
 sta $2000
.endif
 .repeat ATTR_ROWS,R
 lda destAttr
 sta $2006
 lda #$c0+8*R
 ora attrOffset
 sta $2006
 .repeat 4,C
 .ifdef SECTORS
 lda tintGrid+4*R+C,x
 .else
 .if R<2
 lda upperColors+C,x
 .elseif R=5
 lda lowerColors+C,x
 .else
 lda colors+C,x
 .endif
 .endif
 sta $2007
 .endrepeat
 .endrepeat
 rts
.ifdef SECTORS
.ifdef PACE20
.ifdef INSTRUMENTS
hudUpper: .byte $24,$2c,0,0,$34,$3c
.endif
hudLeft: .byte $44,$4c,0,0,$54,$5c
.else
hudLeft: .byte $44,$4c,0,0,$54,$59
.endif
.else
hudLeft: .byte 3,0,0,0,20
hudRight:.byte 10,0,0,0,27
.endif

.ifdef BANK_UPLOAD
.popseg
.endif
nmi:
 pha
 txa
 pha
 tya
 pha
 lda front
 and #$10
 bne @title
 lda publishing
 beq @dma
 cmp #2
 beq @finish
 inc late
 jmp @input
@finish:
 jsr finishHalf
 lda half
 beq @dma
 lda front
 eor #1
 sta front
 lda dest
 eor #4
 sta dest
 ora #3
 sta destAttr
 ; A brief red emphasis on damage. Latch it at the page flip so both
 ; refreshes of a view are identical, including on pause and restart.
.ifdef SECTORS
 ldx pendingOam
 stx visibleOam
 lda #2
 ldx pendingPause
 beq @normal
 lda #HUD_BANK
@normal:
 sta playCHR
 .ifdef HANGAR_LIGHTS
 lda pendingMask
 .else
 txa
 bne @map
 ldx pendingHurt
@map:
 lda pendingPause
 beq :+
 lda #$fe
 bne @ready
: ; All three emphasis bits attenuate the playfield on the 2C02
 ; and 2C07. The dashboard's first black row ends that interval.
 lda #$f8
@ready:
 .endif
.else
 lda #$1e
 ldx paused
 bne :+
 ldx hurt
.endif
 .ifndef HANGAR_LIGHTS
 cpx #7
 bcc :+
 lda #damageMask
:
 .endif
 sta playMask
.ifdef PACE25
 jsr nextRate
.elseif .defined(PACE20)
 ; Keep at least one refresh free after the visible page changes.
 ; The decrement below leaves a value of one until the next NMI.
 lda #2
 sta cooldown20
.endif
 inc pubtick
 bne @dma
 inc pub_hi
@dma:
 lda #0
 sta $2003
.ifdef SECTORS
 ; R1 selects patterns $80..$ff. Only the map shares the HUD
 ; patterns at the top of the frame.
 lda #1
 sta $8000
 lda playCHR
 sta $8001
 lda bankSelect
 sta $8000
 lda visibleOam
.else
 lda #2
.endif
 sta $4014
 ldx playMask
 bne @scroll
@title:
 ldx #$0a
@scroll:
 bit $2002
.ifdef SECTORS
 lda scrollNext
 sta scrollNow
 sta $2005
 lda #0
.else
 lda #0
 sta $2005
.endif
 sta $2005
 lda front
.ifdef SECTORS
 ; Negative scroll starts in the other page under the clipped
 ; leftmost eight pixels, then wraps into the active field.
 ldy scrollNow
 bpl :+
 eor #1
:
.endif
 sta $2000
 stx $2001
 lda #7
 sta proof
 lda #0
 sta publishing
.ifdef SECTORS
 ; The first IRQ selects the dashboard. A second IRQ wakes the
 ; transfer routine in advance of the sprite-zero hit.
 lda mode
 beq :+
.ifdef INSTRUMENTS
 lda #192
.else
 lda #208
.endif
 sta hudIRQ
 sta $c000
 sta $c001
 sta $e001
:
.endif
@input:
.ifdef SECTORS
 lda keys
 pha
 lda pressed
 pha
 lda physical
 sta keys
.endif
.ifdef DIAGNOSTIC
 jsr testInput
.else
 jsr joy
.endif
 jsr audio
 ldx inputWrite
 lda keys
 sta keyQueue,x
 lda pressed
 sta pressQueue,x
 inx
 txa
 and #queueMask
 sta inputWrite
.ifdef SECTORS
 ; A zero difference after writing is an overrun, not an empty queue.
 ldy mode
 beq @stored
 sec
 sbc inputRead
 and #queueMask
 bne :+
 inc cpuFault
: cmp maxLag
 bcc @stored
 sta maxLag
@stored:
 lda keys
 sta physical
 pla
 sta pressed
 pla
 sta keys
.endif

.ifdef PACE20
 lda cooldown20
 beq :+
 dec cooldown20
:
.endif
 inc nmic
 bne :+
 inc nmi_hi
: pla
 tay
 pla
 tax
 pla
.ifndef SECTORS
irq:
.endif
 rti
