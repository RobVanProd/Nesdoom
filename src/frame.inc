.include "memory.inc"

inputWrite=$55
inputRead=$56
keyQueue=$0680
.ifdef SECTORS
pressQueue=$06a0
queueMask=31
.else
pressQueue=$0688
queueMask=7
.endif
front=$57             ; PPUCTRL for the completed page
dest=$58              ; high byte of the hidden page
destAttr=$59
half=$5a              ; 0 or 16
attrOffset=$5b        ; 0 or 4
missed=$5c            ; missed sprite-zero windows, separate from late NMIs
endCol=$5d
startPage=$5e
startIndex=$5f
colors=$60            ; eight bytes, each contains four 16x16 palettes
digits=$68            ; eight pairs of tile numbers, top then bottom
depthX=$78
depthY=$79
phaseU=$7a
phaseV=$7b
nearest=$7c
hurt=$7d
lastHP=$7e
bob=$7f
zone=$86
skyPhase=$87
upperColors=$88
lowerColors=$90
profileKey=$98
heightId=$99
poolOffset=$9a
fxRequest=$9b
muted=$9c
lastFX=$9d
lastFY=$9e
ceilingMode=$9f
upperMask=$a0
paused=$a1
hitflash=$a2
playMask=$a3
surface=$a4

.ifdef SECTORS
oam=$6c00             ; construct sprites in WRAM, DMA only from NES RAM
.else
oam=$0200
.endif
viewh=$0300           ; 22 x 32 tile IDs, through $05bf
zbuf=$0600
alive=$0620
hitwall=$0640
shades=$0660
raylimit=20
.assert raylimit*8<192,error,"height lookup would overlap a packed table"
.assert viewh+22*32<=zbuf,error,"view buffer overlaps depths"
.assert <viewh=0,error,"indexed tile uploads require a page boundary"
.ifndef SECTORS
.assert oam+$100<=viewh,error,"DMA buffer overlaps the view"
.endif
.assert shades+32<=keyQueue,error,"palette choices overlap the input ring"
.assert pressQueue+queueMask+1<=$0800,error,"input ring exceeds internal RAM"
