; Optional cartridge test. This is the only pad substitution, assembled
; after the playable code and called after the NMI's final PPU write.
; A rolling set of checks uses the camera record of the *displayed* page.
testPos   = $c0
testColor = $ce
testRow   = $cf
testBits  = $05da
testTime  = $06fe
testKeys  = $06ff

testInput:
 jsr joy
 lda late
 ora missed
 ora cpuFault
 ora traversalError
 bne testFail
 jsr testPage
 lda testTime
 bne @apply
 lda testPos+1
 bne @read
 lda #<testPad
 sta testPos
 lda #>testPad
 sta testPos+1
@read:
 ldy #0
 lda (testPos),y
 beq testCheck
 sta testTime
 iny
 lda (testPos),y
 sta testKeys
 clc
 lda testPos
 adc #2
 sta testPos
 bcc @apply
 inc testPos+1
@apply:
 dec testTime
 lda testKeys
 sta keys
 lda lastkeys
 eor #$ff
 and keys
 sta pressed
 rts

testCheck:
 lda testBits
 cmp #255
 bne testFail
 ldx #testCount-1
: ldy testAddr,x
 lda $0000,y
 cmp testValues,x
 bne testFail
 dex
 bpl :-
 ldx #0
 lda #$2a
 bne testResult
.include "test-result.inc"

testPage:
 ldx #0
 lda front
 and #1
 beq :+
 ldx #32
: lda cameraInfo+26,x
 cmp #1
 bne @done
 lda cameraInfo+27,x
 bne @done
 ; See enemies both below and above the player on the way up.
 lda cameraInfo+6,x
 cmp #25
 bne @higher
 lda cameraInfo+8,x
 cmp #37
 bne @done
 ldy #31
 jsr testEnemy
 bcc @done
 lda #1
 bne @track
@higher:
 cmp #27
 bne @landing
 lda cameraInfo+8,x
 cmp #41
 bne @done
 ldy #45
 jsr testEnemy
 bcc @done
 lda #2
 bne @track
@landing:
 cmp #35
 bne @return
 lda cameraInfo+7,x
 cmp #50
 bne @done
 lda cameraInfo+4,x
 bne @done
 lda cameraInfo+9,x
 bpl @done
 lda #4
 bne @track
@return:
 cmp #24
 bne @others
 lda testBits
 and #4
 beq @done
 lda cameraInfo+8,x
 cmp #31
 bne @done
 lda #8
@track:
 ora testBits
 sta testBits
@done:
 rts
@others:
 cmp #70
 beq @lift
 ; Door 1 must be seen partway through its travel from 0 to +72.
 lda cameraInfo+10,x
 cmp #33
 bcc @done
 cmp #41
 bcs @done
 lda #16
 bne @track
@lift:
 ; Feet must follow the deck and the camera must remain 40 units up.
 lda cameraInfo+8,x
 cmp cameraInfo+15,x
 bne @done
 clc
 adc #5
 cmp cameraInfo+7,x
 bne @done
 cmp #31
 beq @bottom
 cmp #50
 beq @top
 lda cameraInfo+16,x
 cmp #3
 bne @done
 lda #64
 bne @track
@bottom:
 lda #32
 bne @track
@top:
 lda #128
 bne @track

testEnemy:
 ; Both sprite slots are eligible. Reject pickups and death frames.
 lda cameraInfo+18,x
 cmp #ENCOUNT
 bcs @second
 tya
 cmp cameraInfo+19,x
 beq @found
@second:
 lda cameraInfo+22,x
 cmp #ENCOUNT
 bcs @none
 tya
 cmp cameraInfo+23,x
 beq @found
@none:
 clc
@found:
 rts
