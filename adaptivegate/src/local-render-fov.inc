; Portal-local radial geometry material codebook. The global world and
; source collision state are still maintained by the original game.
; At 8u camera cells and 128 absolute ray headings, native 6502 selects
; shared 512 source column profiles. State grid includes closed/open gate.
 .include "adaptive-constants.inc"
localFind:
 lda #0
 sta localFine
 sta deltaDecoded
 lda #1
 sta localGroup
 lda localX
 cmp #ADAPT_BANDS
 bcc @adapt
 cmp #(26-ADAPT_BANDS)
 bcc @coarse
 sec
 sbc #(26-ADAPT_BANDS)
 clc
 adc #ADAPT_BANDS
@adapt:
 sta temps
 lda #1
 sta localFine
 lda fx
 and #$20
 beq @coarse
 inc localFine
 lda localY
 asl a
 asl a
 asl a
 ora temps
 ldx doors
 beq :+
 ora #$80
: tay
 lda localAltBank,y
 cmp #$ff
 beq @badNear
 jsr @setBank
 lda localAltLo,y
 sta localRowLo
 lda localAltHi,y
 sta localRowHi
 sec
 rts
@badNear:
 clc
 rts
@coarse:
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
 jsr @setBank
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
 sta localRowHi
 sec
 rts
@setBank:
 ldx #0
 cmp #$80
 bcs :+
 inx
: stx localDelta
 ora #$80
 sta localRowBank
 rts
@bad:
 clc
 rts

; Decode a sparse 4u sibling row exactly into the existing inactive
; global block cache. On leaving local rendering, the fixed driver
; invalidates atlas cell/stamp before global ray decode.
decodeDelta:
 lda deltaValid
 beq @decode
 lda localRowBank
 cmp lastDeltaBank
 bne @decode
 lda localRowLo
 cmp lastDeltaLo
 bne @decode
 lda localRowHi
 cmp lastDeltaHi
 bne @decode
 rts
@decode:
 inc deltaDecoded
 lda localRowBank
 sta lastDeltaBank
 sta $5114
 lda localRowLo
 sta lastDeltaLo
 sta rowptr
 lda localRowHi
 sta lastDeltaHi
 sta rowptr+1
 lda #1
 sta deltaValid
 ldy #0
 lda (rowptr),y
 sta tx
 iny
 lda (rowptr),y
 sta spanRead
 iny
 lda (rowptr),y
 sta spanRead+1
 iny
 lda (rowptr),y
 sta stepcount
 lda tx
 sta $5114
 ldy #0
@copy:
 lda (spanRead),y
 sta blockCacheLo,y
 iny
 cpy #144
 bne @copy
 lda localRowBank
 sta $5114
 lda localRowLo
 clc
 adc #20
 sta strptr
 lda localRowHi
 adc #0
 sta strptr+1
 lda strptr
 clc
 adc stepcount
 sta spanRead
 lda strptr+1
 adc #0
 sta spanRead+1
 lda localRowLo
 clc
 adc #4
 sta rowptr
 lda localRowHi
 adc #0
 sta rowptr+1
 lda #0
 sta temps
 sta rdir
 ldx #0
@group:
 ldy temps
 lda (rowptr),y
 beq @skip
 sta wid
 lda blockCacheLo+128,y
 sta mat
 lda #1
 sta sl
@bit:
 lsr wid
 bcc @nextBit
 ldy rdir
 lda (strptr),y
 sta blockCacheLo,x
 tya
 and #7
 tay
 lda bits,y
 sta rayleft
 lda rdir
 lsr a
 lsr a
 lsr a
 tay
 lda (spanRead),y
 and rayleft
 beq @clear
 lda mat
 ora sl
 sta mat
 jmp @nextPatch
@clear:
 lda sl
 eor #$ff
 and mat
 sta mat
@nextPatch:
 inc rdir
@nextBit:
 inx
 asl sl
 bne @bit
 ldy temps
 lda mat
 sta blockCacheLo+128,y
 jmp @nextGroup
@skip:
 txa
 clc
 adc #8
 tax
@nextGroup:
 inc temps
 lda temps
 cmp #16
 bne @group
 rts

localDraw:
 lda localDelta
 beq @direct
 jsr decodeDelta
 lda #<blockCacheLo
 sta rowptr
 lda #>blockCacheLo
 sta rowptr+1
 lda #<(blockCacheLo+128)
 sta strptr
 lda #>(blockCacheLo+128)
 sta strptr+1
 jmp @ready
@direct:
 lda localRowBank
 sta $5114
 lda localRowLo
 sta rowptr
 clc
 adc #128
 sta strptr
 lda localRowHi
 sta rowptr+1
 adc #0
 sta strptr+1
@ready:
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
 clc
 adc #1
 lsr a
 tay
 sta rdir
 lda (rowptr),y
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
 beq :+
 lda #1
: sta fdir
 jsr projectZone
 lda rayleft
 sta raySpan,x
 sta prevShape,x
 lda fdir
 bne @hi
 lda #32
 sta stepKey,x
 ora #$40
 sta prevMeta,x
 ldy rayleft
 lda localBottom0,y
 sta display+416,x
 lda localBottom1,y
 sta display+448,x
 lda localBottom2,y
 sta display+480,x
 jmp @next
@hi:
 lda #33
 sta stepKey,x
 ora #$40
 sta prevMeta,x
 ldy rayleft
 lda localBottom0+256,y
 sta display+416,x
 lda localBottom1+256,y
 sta display+448,x
 lda localBottom2+256,y
 sta display+480,x
@next:
 inx
 cpx #32
 beq :+
 jmp @col
: rts
; Real source-derived perspective factor based on screen ray offset.
; Keep middle zone identity; center/outer map shared across all states.
; Input base low in rayleft, high bit in fdir. X=screen column.
projectZone:
 lda localProjectionZone,x
 cmp #1
 beq @done
 bne :+
: cmp #0
 bne @outer
 lda #<localCenterLo
 sta crossPtr
 lda #>localCenterLo
 clc
 adc fdir
 sta crossPtr+1
 lda #<localCenterHi
 sta spanRead
 lda #>localCenterHi
 sta spanRead+1
 jmp @resolve
@outer:
 lda #<localOuterLo
 sta crossPtr
 lda #>localOuterLo
 clc
 adc fdir
 sta crossPtr+1
 lda #<localOuterHi
 sta spanRead
 lda #>localOuterHi
 sta spanRead+1
@resolve:
 lda rayleft
 sta faceid0
 tay
 lda (crossPtr),y
 sta rayleft
 lda faceid0
 and #7
 tay
 lda bits,y
 sta wid
 lda fdir
 asl a
 asl a
 asl a
 asl a
 asl a
 sta mat
 lda faceid0
 lsr a
 lsr a
 lsr a
 ora mat
 tay
 lda (spanRead),y
 and wid
 beq :+
 lda #1
: sta fdir
@done:
 rts
.align 256
localGridBank: .incbin "local-bank.bin"
localGridLo: .incbin "local-lo.bin"
localGridHi: .incbin "local-hi.bin"
localBottom0: .incbin "local-bottom0.bin"
localBottom1: .incbin "local-bottom1.bin"
localBottom2: .incbin "local-bottom2.bin"

.align 256
localAltBank: .incbin "local-alt-bank.bin"
localAltLo: .incbin "local-alt-lo.bin"
localAltHi: .incbin "local-alt-hi.bin"

localProjectionZone: .incbin "local-proj-zones.bin"
localCenterLo: .incbin "local-center-low.bin"
localCenterHi: .incbin "local-center-high.bin"
localOuterLo: .incbin "local-outer-low.bin"
localOuterHi: .incbin "local-outer-high.bin"
