; Boundary planes for the 12 connected power bays. Indices zero and
; thirteen are sentinel bulkheads. A stair/lift bay always opens into a
; flat cross-passage, so there is at most one bank of risers per ray.
BAYS=12
bayLength:
 .byte 96, 96,72,120,96, 96,120,96,72, 120,72,96,120, 96
bayNorth:
 .byte 0, 0,18,10,24, 8,6,0,14, 0,18,16,4, 0
baySouth:
 .byte 96, 96,74,96,90, 96,74,84,68, 78,84,96,86, 96
; 1 / 2 = steps N / S. 3 / 4 = freight lift N / S.
bayProfile:
 .byte 0, 1,0,4,0, 2,0,3,0, 1,0,4,0, 0
; The illuminated breaker is always on a walkable landing.
bayPanel:
 .byte 48, 48,48,72,24, 24,96,72,24, 48,48,48,96, 48
bayEnd:
 .byte 0, 0,1,1,0, 1,0,0,1, 0,1,1,0, 0
bayTheme:
 .byte 0, 0,2,1,4, 3,5,2,1, 5,3,4,0, 0
.ifdef WALL_BANKS
; MMC3 R0 selects the low 128 background patterns in 2 KiB pairs.
; Foundry, Turbines, Switchyard, Clean room, Freight, Boilers,
; Coolant and Arc core all retain identical navigation landmarks.
baySkin:
 .byte 48, 48,50,52,54,56,58,60,50,54,52,58,62, 48
.endif
bayWaves:
 .byte 0, 1,1,2,1, 2,2,2,2, 3,2,3,3, 0
