# NESDOOM Hardware Lab player

Open the self-contained HTML in a browser that allows local JavaScript and WebAssembly. If a phone's document viewer only shows a preview, choose a browser or serve the file over HTTP from a local machine. There are no network requests, tracking, installation, save states, frame recordings or external libraries to load.

The emulator starts paused, after pressing Start on refresh 92 (counting from zero). Play now resumes that game. Watch run boots from reset and follows a controller recording. A direction or fire button takes over an ongoing replay. Seeking restarts from power-on and processes all earlier inputs. The longer jumps may take several seconds. The background tab pauses. Use the sound button to enable audio. A standard gamepad, keyboard and on-screen controls are supported.

With the optional **Hangar Lights** cartridge installed, the player opens to it. Try **Watch run** and choose a chapter. During an ordinary replay you can switch between Lights and Standard at the same controller sample. The cartridge boots again and plays the input from the beginning. The two renderers sometimes finish on different refreshes.

* **Compare lamps** pauses at refresh 1,500. Tap **Show lamps off** to replay the same route with a single Select + B input at 1,422. Watch the ceiling, floor and the guard’s shadow.
* **Compare shots** pauses at 1,710. Tap **Show no shot** to remove only the A press at 1,635. Check the guard, health, ammunition and kill count. Step backward with the timeline and take over to try your own shot.
* **L** sends Select + B during play. Release directions first. In Hangar Lights this toggles the lamps. Use B alone at a door. **Corridor** plays the route from the reference comparison. Choose the first scene to start at the same point as the film. Press a direction to take over. The exit, all 29 enemies and the stair overlook are separate controller runs.

The Arc Fault graphics menu starts on Vault. Its sloped edges, ceiling lamps and shaded instrument panel share the 30 FPS option with Meter, which uses a gridded floor, and Lit, which gives the world 16 more scanlines. Pause a replay and choose a different edition to see the same refresh on another cartridge. Each change replays the inputs from power-on. During live play a cartridge change starts a new game. Choosing 20 or 25 FPS switches to Lit with a different input recording. Select Up to 30 to restore the previous 30 FPS choice.

On the keyboard, arrows or WASD move, Z fires (NES A), X uses (NES B), C or Shift is Select and Enter is Start. Space or P pauses the emulator. A period steps one TV refresh. M toggles audio. In Arc Fault, L cycles the lamp positions. In the scene menu, open either Lamp test, pause and select the other test to compare the same refresh. Both tests switch to the selected 30 FPS cartridge. Select Full run for the complete challenge. In Arc Fault, select the 72-sentry new game in the scene menu to begin the endurance game. The ordinary start has fewer waves.

The graph shows the most recent 50 intervals between changes in the ROM's published page count. Each bar measures the time spent on a single view in NES refreshes. The readout divides 60.0988139 Hz by the mean refresh interval. Host speed is displayed separately. A fast-moving PPU scroll, two visually identical views and multiple renders on the same monitor refresh can all make perceived motion differ from this figure.

Use the ROM and FM2 buttons to download the current cartridge and controller movie. After taking over, the movie contains the original input prefix and the new inputs up to the button click. Replay it with FCEUX using New PPU and the matching NTSC ROM. A browser tab on its own cannot establish physical-console timing.

## Build

The source ZIP in the info panel includes the web directory, GPL license and Nestopia libretro f7f5868 source archive. Extract it to an empty directory. From the parent directory of web, put Emscripten 4.0.22, make, tar and Python 3 on PATH. Then run

```sh
sh web/build.sh
python3 web/pack.py NES-Lab.html build/player/nestopia.js build/arc build/sectors/Nesdoom.nes check/inputs check/inputs/arc
```

To include Hangar Lights, build both NTSC Hangar editions and run the following commands with the Nestopia test frontend installed. The film recipe also creates these gallery files. Running the packer without `--lights` keeps the smaller selection above.

```sh
python3 check/gallery.py build/sectors-lit/Nesdoom.nes build/sectors-lit/gallery > build/sectors-lit/gallery.json
python3 web/pack.py NESDOOM-Play.html build/player/nestopia.js build/arc \
  build/sectors/Nesdoom.nes check/inputs check/inputs/arc --lights build/sectors-lit
```

In the basic build, the first command builds the emulator independently. The second command embeds the emulator, its source, five Arc Fault ROMs (vault.nes, meter.nes, lit20.nes, lit25.nes, lit30.nes), the Hangar cartridge and nine single-controller recordings when corridor.pad is available. Use the companion game source and proof package for these separate cartridge and input files. The last positional argument is the folder containing lit20.pad, lit25.pad, lit30.pad, light.pad and dark.pad. The other recordings are demo.pad, sweep.pad, overlook.pad and the optional corridor.pad. Each file has one byte per NTSC refresh, with R L D U Start Select B A from bit 0 to bit 7.

Nestopia is distributed under the GNU GPL. See COPYING and the original license and attribution notices in the included source archive. The game images are separate programs. No rights to original game content are granted by the emulator license.
