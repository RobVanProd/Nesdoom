; Native sparse changed-plane scripts. Called only inside existing
; sprite-zero forced blank upload, with CPU-writable ExRAM mode2.
; A000 directory; C000 actual native binding/code. Every selected
; patch writes ONLY differing common plane bytes at actual column X.
.setcpu "6502"
.segment "CODE"
.include "config.inc"
col=$20
gid=$21
dirptr=$22
bindptr=$24
codeptr=$26
bank=$28
count=$29
dirty=$a0
gPlaneIDs=$05a0
planeShape=$05c0
stepKey=$0580
unsupported=$0493
.proc patchCommonPlanes
 lda $8e
 bne :+
 rts
:
 lda #(PATCHDIRBANK|$80)
 sta $5115
 ldx #0
@column:
 lda dirty,x
 beq @next
 stx col
 lda gPlaneIDs,x
 sta gid
 ldy stepKey,x
 lda $a000,y
 sta dirptr
 lda $a100,y
 sta dirptr+1
 lda planeShape,x
 asl a
 asl a
 tay
 iny ; skip bottom source category
 lda (dirptr),y
 sta $5116
 iny
 lda (dirptr),y
 sta bindptr
 iny
 lda (dirptr),y
 sta bindptr+1
 ldy #0
 lda (bindptr),y
 sta count
 bne @searchInit
 ; All reachable G profiles share exactly this native script.
 iny
 jmp @script
@searchInit:
 ; G-profile records are sorted, exact matching only. Pointer
 ; increments handle >63 bindings without wrapping Y indexing.
 inc bindptr
 bne @search
 inc bindptr+1
@search:
 ldy #0
 lda (bindptr),y
 cmp gid
 beq @found
 bcs @miss
 lda bindptr
 clc
 adc #4
 sta bindptr
 bcc :+
 inc bindptr+1
:
 dec count
 bne @search
@miss:
 inc unsupported
 jmp @restore
@found:
 iny
@script:
 lda (bindptr),y
 sta bank
 iny
 lda (bindptr),y
 sta codeptr
 iny
 lda (bindptr),y
 sta codeptr+1
 lda bank
 sta $5116
 ldx col
 jsr executePatch
@restore:
 ldx col
@next:
 inx
 cpx #32
 bcc @column
 lda #$fe
 sta $5116
 rts
.endproc
.proc executePatch
 jmp (codeptr)
.endproc
