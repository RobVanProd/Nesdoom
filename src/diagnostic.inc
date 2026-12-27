; Optional TV test. Only the JSR at the end of NMI changes in the game.
; Keep the usual controller read, then replace the sample with an offline
; run-length encoded pad script. No recording or game states are in the
; interactive builds. Normal code and tables stay at the same addresses.
testPos   = $a6
testTime  = $a7
testKeys  = $a8
testColor = $a9
testRow   = $aa

testInput:
 jsr joy
 lda late
 ora missed
 bne testFail
 lda testTime
 bne @apply
 ldx testPos
 lda testPad,x
 beq testCheck
 sta testTime
 lda testPad+1,x
 sta testKeys
 inx
 inx
 stx testPos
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
 ; The input stream ends just after the 2,415th page flip. Check the
 ; result before accepting it, including both halves of the page count.
 ldx #testCount-1
: ldy testAddr,x
 lda $0000,y
 cmp testValues,x
 bne testFail
 dex
 bpl :-
 ldx #0
 lda #$2a                  ; green
 bne testResult
.include "test-result.inc"
