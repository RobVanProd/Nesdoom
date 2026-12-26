; Portal-local radial geometry material codebook. The global world and
; source collision state are still maintained by the original game.
; At 8u camera cells and 128 absolute ray headings, native 6502 selects
; shared 512 source column profiles. State grid includes closed/open gate.
localFind:
 lda localY
 asl a
 asl a
 asl a
 asl a
 asl a
 ora localX
 tay
 lda localY
 lsr a
 lsr a
 lsr a
 sta temps
 lda doors
 and #1
 asl a
 ora temps
 clc
 adc #>localGridBank
 sta rowptr+1
 lda #0
 sta rowptr
 lda (rowptr),y
 cmp #$ff
 beq @bad
 ldx #0
 cmp #$80
 bcs :+
 inx
: stx localEdge
 ora #$80
 sta localRowBank
 lda rowptr+1
 clc
 adc #4
 sta rowptr+1
 lda (rowptr),y
 sta localRowLo
 lda rowptr+1
 clc
 adc #4
 sta rowptr+1
 lda (rowptr),y
 pha
 and #$20
 sta localGroup
 pla
 and #$df
 sta localRowHi
 sec
 rts
@bad:
 clc
 rts

localDraw:
 lda localRowBank
 sta $5114
 lda localRowLo
 sta rowptr
 lda localRowHi
 sta rowptr+1
 lda localEdge
 bne @edgePtr
 lda rowptr
 clc
 adc #128
 sta strptr
 lda rowptr+1
 adc #0
 sta strptr+1
 jmp @drawSetup
@edgePtr:
 lda rowptr
 sta strptr
 lda rowptr+1
 clc
 adc #1
 sta strptr+1
@drawSetup:
 lda #1
 sta localFlag
 lda #0
 sta viewReuse
 sta fallbackRays
 sta cacheHits
 sta patchCount
 lda #32
 sta rays
 sta cachedRays
 sta dirtyCount
 ldx #0
@col:
 lda yaw
 clc
 adc rayoff,x
 ldy localEdge
 bne :+
 clc
 adc #1
 lsr a
: tay
 sta rdir
 lda (rowptr),y
 sta raySpan,x
 sta prevShape,x
 sta rayleft
 tya
 and #7
 tay
 lda bits,y
 sta wid
 lda rdir
 lsr a
 lsr a
 lsr a
 tay
 lda (strptr),y
 and wid
 bne @hi
 lda localGroup
 beq :+
 jmp @lowGroup1
: lda #32
 sta stepKey,x
 ora #$40
 sta prevMeta,x
 ldy rayleft
 lda localEdgeMeta,y
 sta rayMeta,x
 lda localBottom0,y
 sta display+416,x
 lda localBottom1,y
 sta display+448,x
 lda localBottom2,y
 sta display+480,x
 jmp @next
@hi:
 lda localGroup
 beq :+
 jmp @highGroup1
: lda #33
 sta stepKey,x
 ora #$40
 sta prevMeta,x
 ldy rayleft
 lda localEdgeMeta+256,y
 sta rayMeta,x
 lda localBottom0+256,y
 sta display+416,x
 lda localBottom1+256,y
 sta display+448,x
 lda localBottom2+256,y
 sta display+480,x
 jmp @next
@lowGroup1:
 lda #34
 sta stepKey,x
 ora #$40
 sta prevMeta,x
 ldy rayleft
 lda localEdgeMeta,y
 sta rayMeta,x
 lda localBottom0g1,y
 sta display+416,x
 lda localBottom1g1,y
 sta display+448,x
 lda localBottom2g1,y
 sta display+480,x
 jmp @next
@highGroup1:
 lda #35
 sta stepKey,x
 ora #$40
 sta prevMeta,x
 ldy rayleft
 lda localEdgeMeta+256,y
 sta rayMeta,x
 lda localBottom0g1+256,y
 sta display+416,x
 lda localBottom1g1+256,y
 sta display+448,x
 lda localBottom2g1+256,y
 sta display+480,x
@next:
 inx
 cpx #32
 beq :+
 jmp @col
:
 rts
.align 256
localGridBank: .incbin "local-bank.bin"
localGridLo: .incbin "local-lo.bin"
localGridHi: .incbin "local-hi.bin"
localBottom0: .incbin "local-bottom0.bin"
localBottom1: .incbin "local-bottom1.bin"
localBottom2: .incbin "local-bottom2.bin"

localEdgeMeta: .incbin "local-edge-meta.bin"
localBottom0g1: .incbin "local-bottom0g1.bin"
localBottom1g1: .incbin "local-bottom1g1.bin"
localBottom2g1: .incbin "local-bottom2g1.bin"
