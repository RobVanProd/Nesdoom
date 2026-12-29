; Vault layout. The CPU uses a fourfold finer depth index than the wall
; texture sampler. The illuminated edges are evaluated afresh every view.
; R6 and R7 map adjacent banks during the sweep. All code here runs fixed.
deckSize=12 ; grid band metadata shared with the cast bank
highLine=$7e01
lowLine =$7e41
topTable=$20
bottomTable=$22
zPage=$24
profile=$26
nextRow=$28
nextInk=$29

; Indexed absolute writes never depend on a page crossing. Columns are
; interleaved in pairs of halves so the DMA source layout stays identical.
.macro wash row
 .repeat 32,C
 sta columns+128*(C .mod 16)+32*(C / 16)+row,x
 .endrepeat
.endmacro
gridPlanes:
 ldx paintOffset
 lda #237
 .repeat 9,R
 wash R
 .endrepeat
 ldy viewMid
 .repeat 6,R
 lda horizonLine+5-R,y
 wash 9+R
 .endrepeat
 lda #238
 .repeat 10,R
 wash 15+R
 .endrepeat
 rts
horizonLine:
 .repeat 24,I
 .byte 238-(I>14)
 .endrepeat

; Each of the two banks holds 32 rows of the edge dictionary. The high
; six bits of the pointer come from the right vertex. The left selects
; a three-byte row, primary tile and optional second tile.
.macro edges series,bank,bottom
 .local next,loop,done,store,off,ready
 lda #bank
 jsr switch8
 lda #bank+1
 jsr switchA
 lda series
 sta series-1
 lda series+31
 sta series+32
 ldx #31
loop:
 lda doorDepth,x
 bpl next
 .if bottom
 lda crossCount,x
 bne next
 .endif
 lda series,x
 clc
 adc series+1,x
 lsr a
 lsr a
 ora #128
 sta profile+1
 lda series,x
 clc
 adc series-1,x
 lsr a
 lsr a
 tay
 lda triple,y
 tay
 lda (profile),y
 clc
 adc viewMid
 cmp #23
 bcc ready
 cmp #255
 bne next
ready:
 sta nextRow
 iny
 lda (profile),y
 sta nextInk
 iny
 lda (profile),y
 pha
 lda screenLo,x
 ora paintOffset
 sta outPtr
 lda screenHi,x
 sta outPtr+1
 ldy nextRow
 bmi off
 lda nextInk
 sta (outPtr),y
off:
 pla
 beq next
 iny
 cpy #23
 bcs next
 sta (outPtr),y
next:
 dex
 bpl loop
.endmacro

vaultEdges:
 lda #0
 sta topTable
 sta bottomTable
 sta profile
 lda feetZ
 sec
 sbc #32
 lsr a
 lsr a
 clc
 adc #>eaves
 sta topTable+1
 clc
 adc #4
 sta zPage
 ldx #31
@sample:
 ldy rayAbs,x
 lda (topTable),y
 sta highLine,x
 lda wallBase,x
 .repeat 5
 lsr a
 .endrepeat
 clc
 adc zPage
 sta bottomTable+1
 lda (bottomTable),y
 sta lowLine,x
 dex
 bpl @sample
 edges highLine,24,0
 edges lowLine,26,1
 rts
triple:
.repeat 64,I
 .byte I*3
.endrepeat
