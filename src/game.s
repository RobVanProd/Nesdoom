; E1M1 / NES. Native 2A03 raycasting engine, stock NROM-256. No music or host code.
.setcpu "6502"
.segment "HEADER"
.byte $4e,$45,$53,$1a,8,0,$20,0,0,0,0,0,0,0,0,0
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
mapbank=$55
jumpL=$56
jumpH=$57
tmpY=$58
tmpX=$59
skipY=$5a
currentFloor=$5b
xc=$5c
xf=$5d
yc=$5e
yf=$5f
cornerX0=$60
cornerX1=$61
cornerY0=$62
cornerY1=$63
rayfloor=$64
rayclass=$65
locceil=$66
eye=$67
calcs=$68
lastAxis=$7a
skipN=$69
skipLo=$6a
skipHi=$6b
sched=$6c
commitOAM=$6d
drawDepth=$6e
projKey=$6f
wallTop=$70
wallBot=$71
oldcol=$72
floor0=$73
ceil0=$74
topIndex=$75
botIndex=$76
physX=$77
physY=$78
camEye=$79
stepScale=$0640
stepHeight=$0660
stepSeen=$7b
stepRayX=$7c
stepRayY=$7d
stepTmpX=$7e
stepTmpY=$7f
raySpan=$05a0
raySector=$05c0
attrs=$0700
distances=$06a0
raymats=$06c0
rayclasses=$06e0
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
 ; Standard UxROM CHR-RAM load (ordinary $2007 writes, screen disabled).
 ldx #2
 jsr switch
 lda #0
 sta $2006
 sta $2006
 sta rowptr
 lda #$80
 sta rowptr+1
 ldy #0
: lda (rowptr),y
 sta $2007
 iny
 bne :-
 inc rowptr+1
 lda rowptr+1
 cmp #$a0
 bne :-
 ldx #0
 jsr switch
 jsr fresh
 lda #0
 sta mode
 inc commitOAM
 jsr titleview
 ldx #1
 jsr switch
 jsr sprites
 ldx #4
 jsr switch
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
 sec
 sbc prevnmi
 cmp #2
 bcc loop
 lda nmic
 sta prevnmi
 lda #1
 sta proof
 inc simtick
 bne :+
 inc sim_hi
: ldx #3
 jsr switch
 jsr joy
 jsr logic
 lda #2
 sta proof
 lda mode
 bne :+
 jsr titleview
 ldx #1
 jsr switch
 jmp :++
: jsr render
 ldx #1
 jsr switch
 jsr expand
 jsr floor
 jsr colors
: lda #3
 sta proof
 jsr sprites
 lda #4
 sta proof
 lda prevnmi
 clc
 adc #1
 sta sched
@waitsecond:
 lda nmic
 sec
 sbc sched
 bmi @waitsecond
 ; Avoid a stale sprite-zero hit from the prior retrace.
: bit $2002
 bvs :-
 ; Sprite zero pins the bottom of the picture. Wait only if render completed early.
 ; No forced blank covers the first-person playfield; the lower 48 scanlines are border.
: bit $2002
 bvc :-
 lda #0
 sta $2001
 inc publishing
 lda #5
 sta proof
 ldx #4
 jsr switch
 jsr vwrite
 lda #6
 sta proof
 dec publishing
 inc commitOAM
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
: lda commitOAM
 beq :+
 lda #0
 sta commitOAM
 sta $2003
 lda #2
 sta $4014
: bit $2002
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
switch:
 txa
 sta bank_select,x
 rts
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
 bmi @solid
 and #$3f
 tax
 lda ceilH,x
 sec
 sbc floorH,x
 cmp #7
 bcc @wall
 lda floorH,x
 cmp currentFloor
 bcc @pass
 sec
 sbc currentFloor
 cmp #4
 bcs @wall
@pass: lda #0
 rts
@solid:cmp #$c0
 bcc @wall
 and #7
 tax
 lda bits,x
 and doors
 bne @pass
@wall:lda #$80
 rts
; Current exact rasterized floor, used for movement and the camera eye.
getfloor:
 ldx py
 lda rowl,x
 sta rowptr
 lda rowh,x
 sta rowptr+1
 ldy px
 lda (rowptr),y
 bmi @door
 and #$3f
 tax
 lda floorH,x
 sta currentFloor
 lda ceilH,x
 sta locceil
 rts
@door:and #7
 tax
 lda doorH,x
 sta currentFloor
 lda #26
 sta locceil
 rts
move:
 stx ang
 jsr getfloor
 ldx ang
 lda py
 sta yc
 lda fy
 sta yf
 clc
 lda fx
 adc mvx,x
 sta xf
 lda px
 adc sgx,x
 sta xc
 jsr boxcheck
 bmi @bx
 lda xc
 sta px
 lda xf
 sta fx
 jmp @y
@bx:inc blocks
@y:ldx ang
 lda px
 sta xc
 lda fx
 sta xf
 clc
 lda fy
 adc mvy,x
 sta yf
 lda py
 adc sgy,x
 sta yc
 jsr boxcheck
 bmi @by
 lda yc
 sta py
 lda yf
 sta fy
 rts
@by:inc blocks
 rts
; 12-world-unit radius box (96/256 of a 32-unit cell).
; Every corner must pass the exact same grid/door/step tests.
boxcheck:
 lda xf
 sec
 sbc #96
 lda xc
 sbc #0
 sta cornerX0
 lda xf
 clc
 adc #96
 lda xc
 adc #0
 sta cornerX1
 lda yf
 sec
 sbc #96
 lda yc
 sbc #0
 sta cornerY0
 lda yf
 clc
 adc #96
 lda yc
 adc #0
 sta cornerY1
 lda cornerX0
 sta tx
 lda cornerY0
 sta ty
 jsr getcell
 bmi @blocked
 lda cornerX1
 cmp cornerX0
 beq @next
 sta tx
 jsr getcell
 bmi @blocked
@next:
 lda cornerY1
 cmp cornerY0
 beq @accept
 sta ty
 jsr getcell
 bmi @blocked
 lda cornerX0
 cmp cornerX1
 beq @accept
 sta tx
 jsr getcell
 bmi @blocked
@accept:lda #0
@blocked:rts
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
 cmp #2
 bcs @end
 lda yaw
 sec
 sbc #128
 jsr absacc
 cmp #32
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
 jsr getfloor
 lda currentFloor
 clc
 adc #5
 sta camEye
 ldx #0
 jsr switch
 lda fx
 lsr a
 lsr a
 lsr a
 lsr a
 lsr a
 sta vx8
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
 clc
 adc #>phasey0
 sta yphase+1
 lda #$ff
 sta rayclass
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
 lda jumpLo,y
 sta jumpL
 lda jumpHi,y
 sta jumpH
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
 ldx #38
 ldy px
 lda #0
 sta stepSeen
 ldx col
 sta stepScale,x
 ldx #38
 lda #$ff
 sta rayclass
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
.local loop,yy,xhit,yhit,same,doorx,doory,advance,far,checkx,checky,skip,skipdone,yjump,xjump,testjump,stepdone,unsafe,checkraise,floorok,raisedx,raisedy,raisehit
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
 bpl :+
 jmp xhit
:
checkx:
 pha
 lda #0
 sta lastAxis
 pla
 jmp checky
yy:
 .if inyrow=1
 inc ry
 clc
 lda rowptr
 adc #160
 sta rowptr
 bcc same
 inc rowptr+1
 .else
 dec ry
 sec
 lda rowptr
 sbc #160
 sta rowptr
 bcs same
 dec rowptr+1
 .endif
same:
 lda #1
 sta lastAxis
 lda (rowptr),y
 bpl :+
 jmp yhit
:
checky:
 ; A too-high step cannot be walked through. Its near face is a visible ledge.
 sta calcs
 and #$1f
 cmp rayclass
 beq floorok
 sta rayclass
 stx tmpX
 tax
 lda rayFloorH,x
 sec
 sbc currentFloor
 bcc :+
 cmp #4
 bcc :+
 ; A solid raised face occupies the same horizontal barrier as movement.
 lda stepSeen
 bne :+
 inc stepSeen
 lda rayFloorH,x
 ldx col
 sta stepHeight,x
 ldx tmpX
 jsr recordStep
: ldx tmpX
floorok:
 lda calcs
 ; safe4 bit applies to the current open cell only; skip exactly four
 ; crossings in the same height class, then resume from the destination.
 sta calcs
 and #$40
 bne :+
 jmp advance
: cpx #5
 bcs :+
 jmp advance
:
 lda #4
 sta skipN
 lda jumpL
 sta skipLo
 lda jumpH
 sta skipHi
 lda calcs
 and #$20
 beq skip
 cpx #9
 bcc skip
 asl skipN
 asl skipLo
 rol skipHi
skip:
 stx tmpX
 lda err
 clc
 adc skipLo
 sta err
 lda skipHi
 adc #0
 sta skipY
 .if inyrow=1
 clc
 adc ry
 .else
 lda ry
 sec
 sbc skipY
 .endif
 sta ry
 tax
 lda rowl,x
 sta rowptr
 lda rowh,x
 sta rowptr+1
 sty tmpY
 lda skipN
 sec
 sbc skipY
 .if inxdir=1
 clc
 adc tmpY
 .else
 sta skipY
 lda tmpY
 sec
 sbc skipY
 .endif
 tay
 lda tmpX
 sec
 sbc skipN
 tax
 ; safe4 requires distance at least five (all skipped endpoints free).
 lda (rowptr),y
 bmi unsafe
 jmp checky
raisehit:
 pha
 lda lastAxis
 bne raisedy
 pla
 jmp xhit
raisedy:
 pla
 jmp yhit
unsafe:
 ; Converter promises impossible; treat unexpected endpoint conservatively.
 jmp xhit
advance:
 dex
 beq :+
 jmp loop
:
far:
 lda #0
 sta mat
 ldx col
 lda #96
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
 cmp #$c0
 bcc :+
 lda #3
: and #3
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
 cmp #$c0
 bcc :+
 lda #3
: and #3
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
recordStep:
 stx stepTmpX
 sty stepTmpY
 lda lastAxis
 bne @sy
 lda rdir
 clc
 adc #64
 bmi @xminus
 tya
 sec
 sbc px
 asl a
 asl a
 asl a
 sec
 sbc vx8
 jmp @xdone
@xminus:
 lda px
 sec
 sbc stepTmpY
 sec
 sbc #1
 asl a
 asl a
 asl a
 clc
 adc vx8
@xdone:
 tax
 ldy rdir
 lda absx,y
 jmp @proj
@sy:
 lda rdir
 bmi @yminus
 lda ry
 sec
 sbc py
 asl a
 asl a
 asl a
 sec
 sbc vy8
 jmp @ydone
@yminus:
 lda py
 sec
 sbc ry
 sec
 sbc #1
 asl a
 asl a
 asl a
 clc
 adc vy8
@ydone:
 tax
 ldy rdir
 lda absy,y
@proj:
 clc
 adc #>height
 sta htptr+1
 lda #0
 sta htptr
 txa
 tay
 lda (htptr),y
 ldx col
 sta stepScale,x
 ldx stepTmpX
 ldy stepTmpY
 rts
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
 sta zbuf,x
 lda #38
 sec
 sbc rayleft
 cmp maxsteps
 bcc :+
 sta maxsteps
: ldy wid
 lda (htptr),y
drawcol:
 ldx col
 sta distances,x
 lda mat
 sta raymats,x
 inc rays
 inc col
 lda col
 cmp #32
 beq :+
 jmp rendercolumn
: rts
; Read the sector on the visible side of each hit. This uses the exact
; BSP-rasterized floor/ceiling pair, from the same map as collision.
expand:
 lda #0
 sta col
@loop:
 ldx col
 lda distances,x
 bne :+
 lda #$87
 sta raySpan,x
 jmp @fill
:
 lda hitx,x
 sta physX
 lda hity,x
 sta physY
 lda yaw
 clc
 adc rayoff,x
 sta ang
 lda raymats,x
 and #$20
 bne @yface
 lda ang
 clc
 adc #64
 bmi @minusX
 dec physX
 jmp @sect
@minusX:inc physX
 jmp @sect
@yface:lda ang
 bmi @minusY
 dec physY
 jmp @sect
@minusY:inc physY
@sect:
 ldx #3
 jsr switch
 ldx physY
 lda rowl,x
 sta rowptr
 lda rowh,x
 sta rowptr+1
 ldy physX
 lda (rowptr),y
 bmi @default
 and #$3f
 tax
 lda floorH,x
 sta floor0
 lda ceilH,x
 sta ceil0
 jmp @got
@default:
 lda currentFloor
 sta floor0
 lda locceil
 sta ceil0
@got:
 ldx #1
 jsr switch
@project:
 ldx col
 ldy distances,x
 lda projLo,y
 sta htptr
 lda projHi,y
 sta htptr+1
 lda camEye
 sec
 sbc ceil0
 and #$7f
 tay
 lda (htptr),y
 cmp #16
 bcc :+
 lda #15
: asl a
 asl a
 asl a
 asl a
 sta wallTop
 lda camEye
 sec
 sbc floor0
 and #$7f
 tay
 lda (htptr),y
 bne :+
 lda #1
: sec
 sbc #1
 ora wallTop
 ldx col
 sta raySpan,x
@fill:
 ; Material palette + phase selected at the actual surface, not a screen overlay.
 ldx col
 lda raymats,x
 and #$c0
 lsr a
 lsr a
 ora #64
 sta mat
 lda hitx,x
 eor hity,x
 and #1
 asl a
 asl a
 asl a
 ora mat
 sta mat
 lda raySpan,x
 tax
 ldy col
.repeat 16,I
 lda profiles+I*256,x
 ora mat
 sta display+I*32,y
.endrepeat
 ldx col
 lda stepScale,x
 beq @noStep
 tay
 lda projLo,y
 sta htptr
 lda projHi,y
 sta htptr+1
 lda camEye
 sec
 sbc stepHeight,x
 and #$7f
 tay
 lda (htptr),y
 cmp #16
 bcs @noStep
 sta wallTop
 lda camEye
 sec
 sbc currentFloor
 and #$7f
 tay
 lda (htptr),y
 sta wallBot
 lda wallTop
 cmp wallBot
 bcs @noStep
 ; Clear vertical row inside nearest step's projected extent, not above.
 asl a
 asl a
 asl a
 asl a
 asl a
 sta rowptr
 lda wallTop
 lsr a
 lsr a
 lsr a
 clc
 adc #>display
 sta rowptr+1
 ldy col
@stepDraw:
 lda #90
 sta (rowptr),y
 inc wallTop
 lda wallTop
 cmp wallBot
 bcs @noStep
 clc
 lda rowptr
 adc #32
 sta rowptr
 bcc @stepDraw
 inc rowptr+1
 jmp @stepDraw
@noStep:
 inc col
 lda col
 cmp #32
 beq :+
 jmp @loop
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
 lda display+32*R,x
 and #7
 cmp #1
 bne next
 lda floV
 and #$f0
 ldy floU
 ora shiftr4,y
 tay
 lda floorlut,y
 sta display+32*R,x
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
 cpx #32
 bne loop
.endmacro
 floorrow 13,floor0U,floor0V,floor0D,floor0E
 floorrow 14,floor1U,floor1V,floor1D,floor1E
 floorrow 15,floor2U,floor2V,floor2D,floor2E
 rts
colors:
 ldx #0
 ldy #0
@ac:
 lda raymats+1,x
 and #$c0
 rol a
 rol a
 rol a
 and #3
 sta mat
 lda raymats+3,x
 and #$c0
 rol a
 rol a
 rol a
 and #3
 asl a
 asl a
 ora mat
 sta mat
 asl a
 asl a
 asl a
 asl a
 ora mat
 sta attrs,y
 inx
 inx
 inx
 inx
 iny
 cpy #8
 bne @ac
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
 cmp #17
 bcc :+
 jmp mobnext
: sec
 lda enY,x
 sbc py
 jsr absacc
 cmp #17
 bcc :+
 jmp mobnext
: lda px
 asl a
 sta temps
 lda vx8
 lsr a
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
 sta temps
 lda vy8
 lsr a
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
 lda #6
 sta mwidth
 lda #5
 sta mheight
 lda #104
 sta mx
 lda #126
 sta my
 lda #2
 sta mflags
 lda cool
 cmp #8
 bcc @idle
 lda #158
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
@idle:lda #128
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
; 512 bytes for the independently computed 32 x 16 tile projection.
.segment "UPLOADBANK"
vwrite:
 bit $2002
 lda #$3f
 sta $2006
 lda #1
 sta $2006
 ldx mode
 beq @logo
 lda #$00
 sta $2007
 lda #$17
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
:
 .repeat 512,I
 lda display+I
 sta $2007
 .endrepeat
 ; rows 1..5 of attribute table are the actual room colors.
 lda #$23
 sta $2006
 lda #$c8
 sta $2006
.repeat 5,R
.repeat 8,I
 lda attrs+I
 sta $2007
.endrepeat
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
.segment "CODE"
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
: ; Sprite-zero anchor at x=248, y=192. OAM marker uses nontransparent tile 0 on SPR table.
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
.segment "RODATA"
palettes:
.byte $0f,$07,$16,$28, $0f,$00,$07,$27, $0f,$00,$0c,$2c, $0f,$00,$10,$30
.byte $0f,$10,$20,$30, $0f,$06,$25,$37, $0f,$00,$10,$30, $0f,$17,$28,$30
bank_select:.byte 0,1,2,3,4,5,6,7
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
