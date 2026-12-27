-- Optional read-only FCEUX cross-check for the input movie. The emulator
-- runs unthrottled on the host, with its standard emulated clock.
local output = assert(io.open(assert(os.getenv("NESDOOM_TRACE")), "w"))
local m = memory.readbyte
emu.speedmode("nothrottle")
local sectors = os.getenv("NESDOOM_SECTORS") == "1"
output:write("frame,mode,keys,x,y,yaw,hp,ammo,frags,doors,shots,blocks,late,missed,pub,paused,busy")
if sectors then
    output:write(",front,bad,fault,show_x,show_y,show_yaw,show_sector,show_eye,show_feet,show_pitch,door_1,door_2,door_3,door_4,secret,lift,lift_stage,id0,z0,id1,z1,show_mode")
end
output:write("\n")
local frames = assert(tonumber(os.getenv("NESDOOM_INPUTS")))
for i = 1,frames + 12 do
    emu.frameadvance()
    local state = {
        movie.framecount() - 1, m(6), m(7), m(10)*256 + m(11), m(12)*256 + m(13),
        m(14), m(15), m(16), m(17), m(18), m(20), m(21), m(3), m(92),
        m(5) + 256*m(75), m(161), m(4)
    }
    if sectors then
        local base = 0x640 + 32 * (m(0x57) % 2)
        local function r(i) return m(base+i) end
        local function z(i) return (r(i)-32)*8 end
        local tilt = r(9)
        if tilt >= 128 then tilt = tilt - 256 end
        local view = {m(0x57),m(0xc6),m(0xf5),r(0)*256+r(1),r(2)*256+r(3),r(4),
            r(6),z(7),z(8),tilt,z(10),z(11),z(12),z(13),z(14),z(15),r(16),
            r(18),z(19),r(22),z(23),r(26)}
        for _,v in ipairs(view) do table.insert(state,v) end
    end
    output:write(table.concat(state, ","), "\n")
end
output:close()
emu.exit()
