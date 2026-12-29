; Only draw full sky tiles that are exposed above a wall. Half tiles at a
; boundary share the same packed upper/lower codes as the other surfaces.
skyStrip:
 lda clipMax
 lsr a
 sta decoded
 bcc @head
 tay
 lda (columnPtr),y
 and #$0f
 ora #$40
 sta (columnPtr),y
@head:
 lda clipMin
 lsr a
 tay
 bcc @full
 lda (columnPtr),y
 and #$f0
 ora #4
 sta (columnPtr),y
 iny
@full:
 tya
 sec
 sbc decoded
 bcs @end
 sty runStart
 tay
 lda copyJump+25-256,y
 sta jumpTo
 txa
 clc
 adc skyPhase
 and #31
 tay
 ; The wall scale rows already have the sky's 32-byte stride.
 ; 31 + (255 >> 1) fits in a byte, so the addition left C clear.
 lda scaleByte,y
 adc scrollY
 sta texturePtr
 lda scalePage,y
 ora #$1c
 sta texturePtr+1
 ; The scale rows live in R6. Switch only after both reads.
 lda #31
 sta $8001
 ldy runStart
 jmp (jumpTo)
@end:
 rts

; The overlay pass executes from PRG bank 12 at $8000. The interrupt
; handlers stay fixed and restore any temporarily switched banks.
ground:
 lda #12
 jsr switch8
 lda #7
 sta bankSelect
 sta $8000
 .ifdef HANGAR_LIGHTS
 lda #0
 sta poolDepth
 lda ambientOnly
 bne :+
 jsr lightCeiling
: jsr projectDeck
 .else
 .ifdef ceilingReach
 lda ceilingReach
 beq @deckOnly
 .endif
 jsr lightCeiling
 jsr projectDeck
 jsr selectRoof
 .ifdef ceilingReach
 jmp @ready
@deckOnly:
 jsr projectDeck
 lda #0
 sta nextClip
@ready:
 .endif
 .endif
 lda #4
 jsr switch8
 lda #7
 sta bankSelect
 sta $8000
 .ifndef HANGAR_LIGHTS
 lda nextClip
 beq :+
 jsr projectRoof
:
 .endif
 lda #13
 sta mappedA
 sta $8001
 ldx paintOffset
 jsr chooseColors
 txa
 ora #32
 tax
 jmp chooseColors

.ifdef HANGAR_LIGHTS
; Steel seams share CHR codes with roof beams. Add the beams only
; after the floor lighting pass. Ceiling and beam ink both vote zero,
; so this cannot change any palette. The sprite and light passes leave
; deckRow and ceilingReach live. Return with R6 ready for the HUD.
finishRoof:
 lda ceilingReach
 beq @restore
 ; drawActor borrows clipMin, the biased origin of crosswise beams.
 lda z:deckRow
 ora #128
 sta z:deckOrigin
 lda #12
 jsr switch8
 lda #7
 sta bankSelect
 sta $8000
 jsr selectRoof
 lda nextClip
 beq @restore
 lda #4
 jsr switch8
 lda #7
 sta bankSelect
 sta $8000
 jsr projectRoof
@restore:
 lda #60
 jmp switch8
.endif

; Each tile casts a four-bit material vote in one 16 x 16 cell.
; Keep adjacent cells in opposite nibbles and resolve both at once.
; X selects a half of one of the two pictures in work RAM.
.macro cellVote operation,table,first,row
 ldy columns+128*(first)+.max(0,row),x
 operation table,y
 .if row >= 0
 ldy columns+128*(first)+(row)+1,x
 ora table,y
 .endif
.endmacro

.macro votePair first,row,pair
 cellVote lda,voteLeft,first,row
 cellVote ora,voteLeft,first+1,row
 cellVote ora,voteRight,first+2,row
 cellVote ora,voteRight,first+3,row
 tay
 lda pair,y
.endmacro

.segment "COLORS"
chooseColors:
 .repeat 7,R
 .repeat 4,C
 ; The top two cells share a row with the blank upper border.
 votePair C*4,4*R-1,pairTop
 .if R < 6
 sta decoded
 votePair C*4,4*R+1,pairBottom
 ora decoded
 .else
 ; Preserve the two status palettes in the lower quadrants.
 ora hudPalette+2*C,x
 .endif
 sta tintGrid+R*4+C,x
 .endrepeat
 .endrepeat
 rts

; Four health/ammo/armor/kill blocks, repeated for both CPU buffers.
hudPalette:
.repeat 2
 .byte $f0,0,$f0,0,$50,0,$50,0
 .res 24,0
 .byte $a0,0,$a0,0,$00,0,$00,0
 .res 24,0
.endrepeat

.segment "SURFACES"
.include "lights.inc"
.include "floors.inc"
.segment "COLORS"
.include "roof.inc"

.segment "CODE"
