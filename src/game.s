; E1M1 / NES. Native 2A03 raycasting engine, stock NROM-256. No music or host code.
.setcpu "6502"
.segment "HEADER"
.byte $4e,$45,$53,$1a,2,1,0,0,0,0,0,0,0,0,0,0
; Public telemetry in internal NES RAM for reproducible, frame-by-frame validation.
nmic=$00
simtick=$01
prevnmi=$02
late=$03
publishing=$04
pubtick=$05
mode=$06      ; 0 title,1 play,2 exit,3 dead
keys=$07
lastkeys=$08
pressed=$09
px=$0a
fx=$0b
py=$0c
fy=$0d
yaw=$0e
hp=$0f
ammo=$10
frags=$11
doors=$12
cool=$13
shots=$14
blocks=$15
hits=$16
rays=$17
rowptr=$18
xphase=$1a
yphase=$1c
htptr=$1e
rdir=$20
sl=$21
err=$22
col=$23
ry=$24
rayleft=$25
wid=$26
mat=$27
dx=$28
dy=$29
tx=$2a
ty=$2b
tf=$2c
ang=$2d
vx8=$2e
vy8=$2f
temps=$30
strptr=$32
oamidx=$34
mob=$35
mdx=$36
mdy=$37
sxsign=$38
sysign=$39
bearing=$3a
screenx=$3b
dist=$3c
basetile=$3d
mx=$3e
my=$3f
mwidth=$40
mheight=$41
target=$42
viscount=$43
attackclk=$44
maxsteps=$45
stepcount=$46
phasekey=$47
nmi_hi=$48
sim_hi=$49
proof=$4a
pub_hi=$4b
games=$4c
mflags=$4d
floU=$4e
floV=$4f
floD=$50
floE=$51
camU=$52
camV=$53
titlepainted=$54
oam=$0200
display=$0300
zbuf=$0500
alive=$0520
hitwall=$0540
hity=$0560
hitx=$0580
fullness=$05a0
viewh=$0600
hudtxt=$05c0
.segment "CODE"
reset:
 sei
 cld
 ldx #$40
 stx $4017
 ldx #$ff
 txs
 inx
 stx $2000
 stx $2001
 stx $4010
 stx $4015
 bit $2002
: bit $2002
 bpl :-
 lda #0
 tax
: sta $00,x
 sta $0100,x
 sta $0200,x
 sta $0300,x
 sta $0400,x
 sta $0500,x
 sta $0600,x
 sta $0700,x
 inx
 bne :-
: bit $2002
 bpl :-
 ; Screen off; palette and nametable are written only by this 6502.
 lda #$3f
 sta $2006
 lda #0
 sta $2006
 ldx #0
: lda palettes,x
 sta $2007
 inx
 cpx #32
 bne :-
 lda #$20
 sta $2006
 lda #0
 sta $2006
 ldx #4
 ldy #0
: sta $2007
 iny
 bne :-
 dex
 bne :-
 jsr fresh
 lda #0
 sta mode
 jsr titleview
 jsr sprites
 jsr vwrite
 jsr vstatic
 lda #$88 ; NMI on, sprites second pattern table, BG first
 sta $2000
 lda #0
 sta $2005
 sta $2005
 lda #$1e
 sta $2001
loop:
 lda nmic
 cmp prevnmi
 beq loop
 sta prevnmi
 lda #1
 sta proof
 inc simtick
 bne :+
 inc sim_hi
: jsr joy
 jsr logic
 lda #2
 sta proof
 lda mode
 bne :+
 jsr titleview
 jmp :++
: jsr render
 jsr floor
: lda #3
 sta proof
 jsr sprites
 lda #4
 sta proof
 ; Sprite zero pins the bottom of the picture. Wait only if render completed early.
 ; No forced blank covers the first-person playfield; the lower 56 scanlines are border.
: bit $2002
 bvc :-
 lda #0
 sta $2001
 inc publishing
 lda #5
 sta proof
 jsr vwrite
 lda #6
 sta proof
 dec publishing
 inc pubtick
 bne :+
 inc pub_hi
: jmp loop
nmi:
 pha
 txa
 pha
 tya
 pha
 inc nmic
 bne :+
 inc nmi_hi
: lda publishing
 beq :+
 inc late
 jmp n_done
: lda #0
 sta $2003
 lda #2
 sta $4014
 bit $2002
 lda #0
 sta $2005
 sta $2005
 lda #$88
 sta $2000
 lda #$1e
 sta $2001
n_done:
 pla
 tay
 pla
 tax
 pla
irq: rti
joy:
 lda keys
 sta lastkeys
 lda #1
 sta $4016
 sta keys
 lsr a
 sta $4016
: lda $4016
 lsr a
 rol keys
 bcc :-
 lda lastkeys
 eor #$ff
 and keys
 sta pressed
 rts
fresh:
 lda #SPAWNX
 sta px
 lda #SPAWNFX
 sta fx
 lda #SPAWNY
 sta py
 lda #SPAWNFY
 sta fy
 lda #SPAWNYAW
 sta yaw
 lda #99
 sta hp
 lda #40
 sta ammo
 lda #0
 sta frags
 sta doors
 sta cool
 sta shots
 sta hits
 sta blocks
 sta maxsteps
 sta attackclk
 ldx #ENCOUNT-1
 lda #1
: sta alive,x
 dex
 bpl :-
 rts
logic:
 lda pressed
 and #$10
 beq @active
 lda mode
 cmp #1
 beq @active
 jsr fresh
 lda #1
 sta mode
 inc games
@active:
 lda mode
 cmp #1
 beq :+
 rts
: lda keys
 and #2
 beq :+
 dec yaw
: lda keys
 and #1
 beq :+
 inc yaw
: lda keys
 and #8
 beq :+
 ldx yaw
 jsr move
 jmp @use
: lda keys
 and #4
 beq @use
 lda yaw
 eor #$80
 tax
 jsr move
@use:
 lda pressed
 and #$40
 beq @fire
 jsr use
@fire:
 lda cool
 beq :+
 dec cool
 bne @done
: lda keys
 and #$80
 beq @done
 lda ammo
 beq @done
 dec ammo
 inc shots
 lda #12
 sta cool
 ldx target
 bmi @done
 lda alive,x
 beq @done
 lda #0
 sta alive,x
 inc frags
@done:rts
; Cell read with per-door persistent state. Only four real source door groups.
getcell:
 ldx ty
 lda rowl,x
 sta rowptr
 lda rowh,x
 sta rowptr+1
 ldy tx
 lda (rowptr),y
 cmp #$c0
 bcc :+
 and #7
 tax
 lda bits,x
 and doors
 beq @door
 lda #0
: rts
@door:lda #$83
 rts
move:
 stx ang
 lda py
 sta ty
 clc
 lda fx
 adc mvx,x
 sta tf
 lda px
 adc sgx,x
 sta tx
 jsr getcell
 bmi @bx
 lda tx
 sta px
 lda tf
 sta fx
 jmp @y
@bx:inc blocks
@y:ldx ang
 clc
 lda fy
 adc mvy,x
 sta tf
 lda py
 adc sgy,x
 sta ty
 lda px
 sta tx
 jsr getcell
 bmi @by
 lda ty
 sta py
 lda tf
 sta fy
 rts
@by:inc blocks
 rts
use:
 ; Only reachable door if a central ray hit it within two tile widths.
 ldx #16
 lda hitwall,x
 cmp #$c0
 bcc @ex
 lda zbuf,x
 cmp #11
 bcs @ex
 lda hitwall,x
 and #7
 tax
 lda bits,x
 ora doors
 sta doors
 rts
@ex:
 lda px
 sec
 sbc #EXITX
 jsr absacc
 cmp #3
 bcs @end
 lda py
 sec
 sbc #EXITY
 jsr absacc
 cmp #3
 bcs @end
 lda #2
 sta mode
@end:rts
absacc:
 bpl :+
 eor #$ff
 clc
 adc #1
: rts
titleview:
 ldx #0
 lda #0
: sta display,x
 sta display+$100,x
 inx
 bne :-
 .repeat 5,R
 ldx #0
: txa
 clc
 adc #(168+16*R)
 sta display+32*(2+R)+8,x
 inx
 cpx #16
 bne :-
 .endrepeat
 ldx #0
: lda subline,x
 beq :+
 sec
 sbc #32
 sta display+32*10+8,x
 inx
 bne :-
: ldx #0
: lda subline2,x
 beq :+
 sec
 sbc #32
 sta display+32*12+9,x
 inx
 bne :-
: rts
; 16 live rays every frame. Four octants collapsed to four signed DDA kernels.
render:
 lda fx
 lsr a
 lsr a
 lsr a
 lsr a
 lsr a
 sta vx8
 lsr a
 clc
 adc #>phasex0
 sta xphase+1
 lda fy
 lsr a
 lsr a
 lsr a
 lsr a
 lsr a
 sta vy8
 lsr a
 clc
 adc #>phasey0
 sta yphase+1
 lda #0
 sta xphase
 sta yphase
 sta htptr
 sta col
 sta rays
rendercolumn:
 ldx col
 clc
 lda yaw
 adc rayoff,x
 sta rdir
 tay
 lda slope,y
 sta sl
 lda (xphase),y
 clc
 adc (yphase),y
 sta err
 ldx py
 stx ry
 lda rowl,x
 sta rowptr
 lda rowh,x
 sta rowptr+1
 ldx #32  ; max Manhattan crossings; beyond 32 cells becomes fog
 ldy px
 lda rdir
 bmi @north
 cmp #64
 bcs @sw
 jmp dqSE
@sw:jmp dqSW
@north:cmp #192
 bcs @ne
 jmp dqNW
@ne:jmp dqNE

; Per step: carry chooses a Y grid crossing vs X. Both axes sampled separately,
; avoiding diagonal tunnel-through. Actual cartridge reads merged E1M1 cell grid.
.macro dda label,inxdir,inyrow
.local loop,yy,xhit,yhit,same,doorx,doory,advance,far
label:
loop:
 lda err
 clc
 adc sl
 sta err
 bcs yy
 .if inxdir=1
 iny
 .else
 dey
 .endif
 lda (rowptr),y
 bmi xhit
advance:
 dex
 bne loop
 jmp far
yy:
 .if inyrow=1
 inc ry
 .else
 dec ry
 .endif
 lda rowptr
 eor #$80
 sta rowptr
 .if inyrow=1
 bmi same
 inc rowptr+1
 .else
 bpl same
 dec rowptr+1
 .endif
same:
 lda (rowptr),y
 bmi yhit
 dex
 bne loop
far:
 lda #0
 sta mat
 lda #31
 sta wid
 ldx col
 sta zbuf,x
 lda #$80
 sta hitwall,x
 lda #0
 jmp drawcol
xhit:
 cmp #$c0
 bcc :+
 stx rayleft
 and #7
 tax
 lda bits,x
 and doors
 ldx rayleft
 cmp #0
 beq :+
 jmp advance
: lda (rowptr),y
 stx rayleft
 ldx col
 sta hitwall,x
 and #3
 asl a
 asl a
 asl a
 asl a
 asl a
 asl a
 sta mat
 tya
 .if inxdir=1
 sec
 sbc px
 asl a
 asl a
 asl a
 sec
 sbc vx8
 .else
 sta temps
 sec
 lda px
 sbc temps
 sec
 sbc #1
 asl a
 asl a
 asl a
 clc
 adc vx8
 .endif
 sta wid
 ldx rdir
 lda absx,x
 jmp depth
yhit:
 cmp #$c0
 bcc :+
 stx rayleft
 and #7
 tax
 lda bits,x
 and doors
 ldx rayleft
 cmp #0
 beq :+
 jmp advance
: lda (rowptr),y
 stx rayleft
 ldx col
 sta hitwall,x
 and #3
 asl a
 asl a
 asl a
 asl a
 asl a
 asl a
 ora #32
 sta mat
 .if inyrow=1
 sec
 lda ry
 sbc py
 asl a
 asl a
 asl a
 sec
 sbc vy8
 .else
 sec
 lda py
 sbc ry
 sec
 sbc #1
 asl a
 asl a
 asl a
 clc
 adc vy8
 .endif
 sta wid
 ldx rdir
 lda absy,x
 jmp depth
.endmacro
dda dqSE,1,1
dda dqSW,0,1
dda dqNW,0,0
dda dqNE,1,0
depth:
 clc
 adc #>height
 sta htptr+1
 ; Wall occlusion range in quarter-cell Chebyshev distance, including fractional position.
 ldx col
 tya
 sta hitx,x
 sec
 sbc px
 jsr absacc
 sta dx
 lda ry
 sta hity,x
 sec
 sbc py
 jsr absacc
 cmp dx
 bcs :+
 lda dx
: asl a
 asl a
 sta zbuf,x
 lda #32
 sec
 sbc rayleft
 cmp maxsteps
 bcc :+
 sta maxsteps
: ldy wid
 lda (htptr),y
drawcol:
 ora mat
 tax
 lda col
 lsr a
 tay
.repeat 16,I
 lda profiles+I*256,x
 sta viewh+I*16,y
.endrepeat
 inc rays
 inc col
 inc col
 lda col
 cmp #32
 beq :+
 jmp rendercolumn
: rts
floor:
 lda fx
 sta camU
 lda fy
 sta camV
.macro floorrow R,U,V,D,E
.local loop,next
 ldy yaw
 clc
 lda U,y
 adc camU
 sta floU
 clc
 lda V,y
 adc camV
 sta floV
 lda D,y
 sta floD
 lda E,y
 sta floE
 ldx #0
loop:
 lda viewh+16*R,x
 cmp #152
 bcc next
 lda floV
 and #$f0
 ldy floU
 ora shiftr4,y
 tay
 lda floorlut,y
 sta viewh+16*R,x
next:
 clc
 lda floU
 adc floD
 sta floU
 clc
 lda floV
 adc floE
 sta floV
 inx
 cpx #16
 bne loop
.endmacro
 floorrow 13,floor0U,floor0V,floor0D,floor0E
 floorrow 14,floor1U,floor1V,floor1D,floor1E
 floorrow 15,floor2U,floor2V,floor2D,floor2E
 rts
sprites:
 ; Keep marker in slot zero; remaining slots get only live, projected content.
 lda #$ff
.repeat 64,I
 sta oam+I*4
.endrepeat
 lda #183
 sta oam
 lda #0
 sta oam+1
 lda #$20
 sta oam+2
 lda #248
 sta oam+3
 lda #4
 sta oamidx
 lda #$ff
 sta target
 lda #0
 sta viscount
 lda mode
 cmp #1
 beq :+
 rts
: lda attackclk
 beq :+
 dec attackclk
: ldx #0
mobloop:
 stx mob
 lda alive,x
 bne :+
 jmp mobnext
: sec
 lda enX,x
 sbc px
 jsr absacc
 cmp #9
 bcc :+
 jmp mobnext
: sec
 lda enY,x
 sbc py
 jsr absacc
 cmp #9
 bcc :+
 jmp mobnext
: lda px
 asl a
 asl a
 sta temps
 lda vx8
 lsr a
 ora temps
 sta temps
 lda enQX,x
 sec
 sbc temps
 sta sxsign
 jsr absacc
 cmp #32
 bcc :+
 jmp mobnext
: sta mdx
 lda py
 asl a
 asl a
 sta temps
 lda vy8
 lsr a
 ora temps
 sta temps
 lda enQY,x
 sec
 sbc temps
 sta sysign
 jsr absacc
 cmp #32
 bcc :+
 jmp mobnext
: sta mdy
 cmp mdx
 bcs :+
 lda mdx
: sta dist
 lda mdy
 lsr a
 lsr a
 lsr a
 clc
 adc #>polar
 sta htptr+1
 lda #0
 sta htptr
 lda mdy
 and #7
 asl a
 asl a
 asl a
 asl a
 asl a
 ora mdx
 tay
 lda (htptr),y
 ldx sxsign
 bpl :+
 eor #$ff
 clc
 adc #129
: ldx sysign
 bpl :+
 eor #$ff
 clc
 adc #1
: sec
 sbc yaw
 sta bearing
 jsr absacc
 cmp #23
 bcc :+
 jmp mobnext
: lda bearing
 asl a ; 5px/bearing unit near center. Scale before distance check.
 asl a
 clc
 adc bearing
 clc
 adc #124
 sta screenx
 lsr a
 lsr a
 lsr a
 and #$fe
 tax
 lda zbuf,x
 clc
 adc #2
 cmp dist
 bcs :+
 jmp mobnext
: lda bearing
 jsr absacc
 cmp #4
 bcs :+
 lda target
 bpl :+
 lda mob
 sta target
: lda dist
 cmp #18
 bcs @draw
 lda attackclk
 bne @draw
 lda #90
 sta attackclk
 lda hp
 sec
 sbc #4
 bcs :+
 lda #0
: sta hp
 bne @draw
 lda #3
 sta mode
@draw:
 lda viscount
 cmp #2
 bcs mobnext
 inc viscount
 ldx mob
 ldy enType,x
 lda mbases,y
 sta basetile
 lda dist
 cmp #12
 bcs @med
 lda #3
 sta mwidth
 lda #4
 sta mheight
 lda #8
 jmp @place
@med:cmp #23
 bcs @small
 lda #2
 sta mwidth
 lda #3
 sta mheight
 lda #2
 jmp @place
@small:lda #1
 sta mwidth
 lda #2
 sta mheight
 lda #0
@place:clc
 adc basetile
 sta basetile
 lda mwidth
 asl a
 asl a
 sta temps
 lda screenx
 sec
 sbc temps
 sta mx
 lda #94
 sta my
 lda #1
 sta mflags
 jsr meta
mobnext:
 ldx mob
 inx
 cpx #ENCOUNT
 beq @gun
 jmp mobloop
@gun:
 ; A single four-wide gun row respects eight sprites/scanline in ordinary encounters.
 lda #4
 sta mwidth
 sta mheight
 lda #112
 sta mx
 lda #134
 sta my
 lda #2
 sta mflags
 lda cool
 cmp #8
 bcc @idle
 lda #17
 sta basetile
 jsr meta
 lda #2
 sta mwidth
 sta mheight
 lda #120
 sta mx
 sta my
 lda #3
 sta mflags
 lda #33
 jmp @g
@idle:lda #1
@g:sta basetile
 jsr meta
 ldx oamidx
 lda #99
 sta oam,x
 lda #120
 sta oam+1,x
 lda #3
 sta oam+2,x
 lda #124
 sta oam+3,x
 rts
meta:ldx oamidx
@mr:ldy #0
 lda mx
 sta temps
@mc:lda my
 sta oam,x
 lda basetile
 sta oam+1,x
 inc basetile
 lda mflags
 sta oam+2,x
 lda temps
 sta oam+3,x
 clc
 adc #8
 sta temps
 inx
 inx
 inx
 inx
 iny
 cpy mwidth
 bne @mc
 lda my
 clc
 adc #8
 sta my
 dec mheight
 bne @mr
 stx oamidx
 rts
; Outside the playfield below the marker, while rendering is disabled:
; 512 bytes for the independently computed 16 live rays expanded into a 32 x 16 tile projection.
vwrite:
 bit $2002
 lda #$3f
 sta $2006
 lda #1
 sta $2006
 ldx mode
 beq @logo
 lda #$0b
 sta $2007
 lda #$00
 sta $2007
 lda #$27
 sta $2007
 jmp @scene
@logo: lda #$07
 sta $2007
 lda #$16
 sta $2007
 lda #$28
 sta $2007
@scene:
 bit $2002
 lda #$20
 sta $2006
 lda #$a0
 sta $2006
 lda mode
 bne :+
 jmp @drawtitle
: .repeat 256,I
 lda viewh+I
 sta $2007
 sta $2007
 .endrepeat
 jmp @status
@drawtitle:
 lda titlepainted
 bne @status
 inc titlepainted
 ldx #0
: lda display,x
 sta $2007
 inx
 bne :-
: lda display+256,x
 sta $2007
 inx
 bne :-
@status: 
 lda #$20
 sta $2006
 lda #$62
 sta $2006
 lda #'H'-32
 sta $2007
 lda #'P'-32
 sta $2007
 lda #0
 sta $2007
 ldx hp
 jsr number
 lda #0
 sta $2007
 sta $2007
 lda #'A'-32
 sta $2007
 lda #'M'-32
 sta $2007
 sta $2007
 lda #'O'-32
 sta $2007
 lda #0
 sta $2007
 ldx ammo
 jsr number
 lda #0
 sta $2007
 sta $2007
 lda #'F'-32
 sta $2007
 lda #'R'-32
 sta $2007
 lda #'A'-32
 sta $2007
 lda #'G'-32
 sta $2007
 lda #0
 sta $2007
 ldx frags
 jsr number
 lda #$22
 sta $2006
 lda #$c0 ; row 22
 sta $2006
 ldx mode
 lda msglo,x
 sta strptr
 lda msghi,x
 sta strptr+1
 ldy #0
: lda (strptr),y
 sec
 sbc #32
 sta $2007
 iny
 cpy #32
 bne :-
 rts
vstatic:
 ; Original status header bands. Codes = ASCII - $20.
 lda #$20
 sta $2006
 lda #$21
 sta $2006
 ldx #0
: lda title,x
 beq :+
 sec
 sbc #32
 sta $2007
 inx
 bne :-
: ; Sprite-zero anchor at x=248, y=184. OAM marker uses nontransparent tile 0 on SPR table.
 lda #$22
 sta $2006
 lda #$ff
 sta $2006
 lda #255
 sta $2007
 ; header palette only; default bank for the view
 lda #$23
 sta $2006
 lda #$c0
 sta $2006
 ldx #8
 lda #$55
: sta $2007
 dex
 bne :-
 rts
number:lda tens,x
 sta $2007
 lda units,x
 sta $2007
 rts
.segment "RODATA"
.include "tables.inc"
palettes:
.byte $0f,$07,$16,$28, $0f,$01,$10,$28, $0f,$0b,$00,$27, $0f,$0b,$00,$27
.byte $0f,$10,$20,$30, $0f,$06,$25,$37, $0f,$00,$10,$30, $0f,$17,$28,$30
bits:.byte 1,2,4,8,16,32,64,128
mbases:.byte 40,64,88
subline:.byte "EPISODE 1 - E1M1",0
subline2:.byte "  THE HANGAR",0
title:.byte "DOOM   /   E1M1   /   HANGAR",0
msglo:.byte <introm,<playm,<winm,<deadm
msghi:.byte >introm,>playm,>winm,>deadm
introm:.byte "        PRESS START TO DROP     "
playm: .byte "  A FIRE   B USE   D-PAD MOVE   "
winm:  .byte "  HANGAR CLEARED  -  PRESS START"
deadm: .byte "   SIGNAL LOST   -   PRESS START"
tens:.repeat 100,I
.byte 16+I/10
.endrepeat
units:.repeat 100,I
.byte 16+I .mod 10
.endrepeat
.segment "VECTORS"
.word nmi, reset, irq
.segment "CHRDATA"
.incbin "tiles.chr"
