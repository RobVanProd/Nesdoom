// SPDX-License-Identifier: GPL-2.0-or-later
// Controller-only frontend. All image and sound data come from the core.
(() => {
  'use strict';
  const el = (id) => document.getElementById(id);
  const decode = (s) => Uint8Array.from(atob(s), (c) => c.charCodeAt(0));
  const text = (id, s) => {
    if (el(id).textContent !== String(s)) el(id).textContent = s;
  };
  const tabs = [...document.querySelectorAll('[data-mode]')];
  const keys = [...document.querySelectorAll('[data-bit]')];
  const runs = {
    door: decode(config.door),
    corridor: decode(config.corridor),
    tour: decode(config.tour),
  };
  const ctx = el('game').getContext('2d', { alpha: false });
  const rgba = ctx.createImageData(256, 240);
  const contacts = new Map();
  const keyboard = {
    KeyW: 8,
    KeyS: 4,
    KeyA: 2,
    KeyD: 1,
    ArrowUp: 8,
    ArrowDown: 4,
    ArrowLeft: 2,
    ArrowRight: 1,
    KeyZ: 64,
    KeyX: 128,
    ShiftRight: 32,
    ShiftLeft: 32,
    Enter: 16,
    NumpadEnter: 16,
  };
  let core,
    clock,
    rom,
    generation = 0,
    previousTime = 0,
    elapsed = 0;
  let mode,
    phase = 'loading',
    stream,
    paused = false,
    chosen = false;
  let pending = 0,
    held = 0,
    history = [],
    shown = -1;
  let sound,
    nextAudio = 0,
    gain,
    soundOn = false;
  const decision = 1154;
  const pointFields = ['step', 'yaw', 'tilt'];
  let destination;

  // Plan the complete run before boot. Only buttons, no saved states or RAM writes.
  function stairWalk() {
    const [step, yaw, tilt] = pointFields.map((id) => el(id).valueAsNumber);
    const x = [141, 133, 130, 126, 122, 119, 114, 106][step];
    const sector = [24, 42, 43, 25, 26, 27, 36, 35][step];
    const buttons = [];
    const hold = (n, mask) => {
      for (let i = 0; i < n; i++) buttons.push(mask);
    };
    hold(92, 0);
    hold(1, 16); // Start
    hold(52, 0);
    hold(96, 8); // North from Y 196 to 148
    hold(64, 2); // West
    hold(2 * (228 - x), 8);
    hold(Math.abs(yaw - 128), yaw < 128 ? 2 : 1);
    hold(4 * Math.abs(tilt), 32 | (tilt > 0 ? 8 : 4));
    hold(42, tilt ? 32 : 0); // Let both transfers settle, keep the chosen look.
    return { step, x, yaw, tilt, sector, eye: 32 + 16 * step, buttons };
  }

  const direction = (yaw) => ['E', 'SE', 'S', 'SW', 'W', 'NW', 'N', 'NE'][Math.round(yaw / 32) % 8];
  function describeView(setMessage) {
    const { x, step, sector, eye, yaw, tilt } = destination;
    const expected = [64 * x, 64 * 148, sector, eye, yaw, tilt, 0];
    const actual = [6, 7, 1, 2, 8, 10, 9].map((id) => core._reading(id));
    if (actual.some((v, i) => v !== expected[i])) {
      setMessage(
        'View check failed',
        'The displayed camera or error flags differed. Save the inputs to reproduce it.',
      );
      return;
    }
    setMessage(
      `Step ${step} · eye +${eye}`,
      `Facing ${yaw} (${direction(yaw)}), look ${tilt}. Position, sector, eye, facing and look match.`,
    );
  }

  for (const id of pointFields) {
    const box = el(id);
    const slider = el(id + 'Range');
    const sync = () => {
      if (box.validity.valid) {
        slider.value = box.value;
        if (id === 'yaw') text('compass', direction(box.valueAsNumber));
      }
    };
    box.oninput = sync;
    slider.oninput = () => {
      box.value = slider.value;
      sync();
    };
    sync();
  }

  function fail(error) {
    phase = 'error';
    text('state', 'Stopped');
    el('setup').hidden = false;
    text('loadText', error.message || String(error));
    if (core) core._shutdown_core();
    core = null;
    el('pause').disabled = true;
    el('point').hidden = el('actions').hidden = el('choices').hidden = true;
    console.error(error);
  }

  function enableSound() {
    try {
      if (!sound) {
        sound = new (window.AudioContext || window.webkitAudioContext)();
        gain = sound.createGain();
        gain.gain.value = 0.58;
        gain.connect(sound.destination);
      }
      soundOn = !soundOn;
      if (soundOn) {
        nextAudio = 0;
        sound.resume().catch(() => {});
      } else {
        sound.suspend().catch(() => {});
      }
      el('mute').setAttribute('aria-pressed', String(soundOn));
      text('mute', soundOn ? 'Sound on' : 'Sound off');
    } catch {
      text('mute', 'No audio');
      el('mute').disabled = true;
    }
  }

  function enqueueAudio(n) {
    if (!n || !soundOn || sound.state !== 'running') return;
    const now = sound.currentTime;
    if (nextAudio > now + 0.18) return;
    if (nextAudio < now + 0.003) nextAudio = now + 0.045;
    const buf = sound.createBuffer(2, n, 48000);
    const offset = core._pcm() / 2,
      src = core.HEAP16;
    for (let i = 0; i < 2; ++i) {
      const samples = buf.getChannelData(i);
      for (let j = 0; j < n; ++j) samples[j] = src[offset + j * 2 + i] / 32768;
    }
    const out = sound.createBufferSource();
    out.buffer = buf;
    out.connect(gain);
    out.start(nextAudio);
    nextAudio += n / 48000;
  }

  function lights(mask) {
    if (shown === mask) return;
    shown = mask;
    for (const k of keys) k.classList.toggle('pressed', Boolean(mask & Number(k.dataset.bit)));
  }

  function clearKeys() {
    contacts.clear();
    held = pending = 0;
    lights(0);
  }

  function update() {
    const title = phase === 'title',
      live = phase === 'live';
    const waiting = phase === 'choice',
      done = phase === 'done';
    const seek = phase === 'seek';
    const sliding = phase === 'replay';
    const actionable = live || sliding;
    const setMessage = (name, hint) => {
      text('title', name);
      text('description', hint);
    };
    el('choices').hidden = !waiting;
    const selecting = mode === 'stairs' && done;
    el('point').hidden = !selecting;
    el('actions').hidden = seek || waiting || selecting;
    el('restart').hidden = title || (!done && !live && !paused);
    el('pause').disabled = !actionable;
    el('save').disabled = !history.length || seek;
    text('pause', paused ? 'Resume' : 'Pause');
    text(
      'action',
      title ? 'Start game' : paused ? 'Resume' : live ? 'Start / map' : 'Take control',
    );
    text('restart', done ? 'Run again' : 'Restart');
    const badge = paused
      ? 'Paused'
      : {
          title: 'Title screen',
          live: 'Live controller',
          seek: 'Advancing inputs',
          choice: 'Your choice',
          replay: 'Input replay',
          done: mode === 'stairs' ? 'Walk paused' : 'Replay ended',
        }[phase];
    text('state', badge);
    el('state').classList.toggle('stopped', paused || waiting || done || seek);
    if (title)
      setMessage(
        'Play Hangar',
        'Enter the level and take your own route. Use the keyboard or the pad below.',
      );
    if (live)
      setMessage('You have control', 'Tap B at a door to open it. Hold B with a direction to run.');
    if (mode === 'stairs') {
      if (seek || sliding)
        setMessage(
          'Walking to step ' + destination.step,
          seek
            ? 'Advancing from power-on. Every movement uses controller 1.'
            : 'Normal speed from power-on. Watch the climb, turn and final camera position.',
        );
      if (done) describeView(setMessage);
    }
    if (seek && mode === 'door')
      setMessage(
        'Walking to the door',
        'Advancing the first 1,154 controller inputs from power-on. No save state is loaded.',
      );
    if (waiting)
      setMessage(
        'Choose input 1,155',
        'Only B changes. The next 506 inputs match. Move the D-pad to take control.',
      );
    if (sliding && mode === 'door')
      setMessage(
        chosen ? 'B for one input' : 'No button pressed',
        'Watch the door, then the shot. Take control at any point.',
      );
    if (sliding && mode === 'corridor')
      setMessage(
        'Foyer to waste pool',
        'The same ROM is playing controller inputs. Press a direction to change the route.',
      );
    if (sliding && mode === 'tour')
      setMessage(
        'Climb the stairs',
        'Watch the eye height, guards, doors and lift. Take control whenever you like.',
      );
    if (done && mode !== 'door' && mode !== 'stairs')
      setMessage(
        'End of the route',
        'Save the inputs or take control to keep playing from this exact position.',
      );
    if (done && mode === 'door') {
      const blocked = core._reading(5);
      setMessage(
        chosen ? 'Through the door' : 'Stopped at the door',
        blocked +
          ' blocked moves. One shot, ' +
          (core._reading(4) ? 'one hit.' : 'no hit.') +
          ' Run again to try the other choice.',
      );
    }
    if (paused)
      setMessage(
        'Emulator paused',
        'Resume from the same point. You can save the controller inputs now.',
      );
  }

  function display() {
    const start = core._picture();
    rgba.data.set(core.HEAPU8.subarray(start, start + rgba.data.length));
    ctx.putImageData(rgba, 0, 0);
    const active = core._reading(0) > 0;
    for (const [j, name] of ['sector', 'eye', 'gap', 'kills'].entries())
      text(name, active ? core._reading(j + 1) : '—');
    text('count', 'Input ' + history.length.toLocaleString('en-US'));
    lights(history[history.length - 1] || 0);
  }

  function send(value, audible = true) {
    const count = core._frame(value);
    if (count < 0) throw new Error('Nestopia did not return a complete picture.');
    history.push(value);
    if (audible) enqueueAudio(count);
  }

  function resumeClock() {
    previousTime = performance.now();
    elapsed = 0;
    nextAudio = 0;
  }

  async function powerOn(next, normalSpeed = false) {
    if (!rom) return;
    if (next === 'stairs') {
      if (!el('point').checkValidity()) {
        if (el('point').hidden) el('point').reset();
        else {
          el('point').reportValidity();
          return;
        }
        for (const id of pointFields) el(id).oninput();
      }
      destination = stairWalk();
    }
    const id = ++generation;
    phase = 'loading';
    clearKeys();
    paused = chosen = false;
    history = [];
    el('save').disabled = el('pause').disabled = true;
    el('point').hidden = el('actions').hidden = el('choices').hidden = true;
    el('setup').hidden = false;
    el('picker').hidden = true;
    text('loadText', 'Starting Nestopia…');
    text('state', 'Power-on');
    text('count', 'Input 0');
    mode = next;
    stream = next === 'stairs' ? destination.buttons : runs[next];
    for (const tab of tabs) tab.setAttribute('aria-pressed', String(tab.dataset.mode === next));
    if (core) core._shutdown_core();
    core = null;
    try {
      const fresh = await CreateNestopia();
      if (id !== generation) return;
      core = fresh;
      core.HEAPU8.set(rom, core._rom_buffer());
      clock = core._boot();
      if (!(clock > 60 && clock < 61)) throw new Error('This player needs the NTSC MMC3 build.');
      el('setup').hidden = true;
      // The first 92 samples are idle. Finish booting before enabling takeover.
      for (let i = 0; i < 92; i++) send(0, false);
      const fast = next === 'door' || (next === 'stairs' && !normalSpeed);
      phase = next === 'free' ? 'title' : fast ? 'seek' : 'replay';
      display();
      resumeClock();
      update();
    } catch (e) {
      if (id === generation) fail(e);
    }
  }

  function takeOver() {
    if (!core || phase === 'loading' || phase === 'error') return;
    clearKeys();
    paused = false;
    phase = 'live';
    resumeClock();
    update();
  }

  function selectDoor(press) {
    if (phase !== 'choice') return;
    chosen = press;
    phase = 'replay';
    clearKeys();
    resumeClock();
    update();
  }

  function flipPause() {
    if (phase !== 'live' && phase !== 'replay') return;
    paused = !paused;
    clearKeys();
    resumeClock();
    update();
  }

  function input(id, mask) {
    if (!core || paused) return;
    if (!mask) {
      contacts.delete(id);
    } else {
      if ((phase === 'title' || history.length === 92) && mask !== 16) return;
      if (phase === 'choice' && mask === 64) {
        selectDoor(true);
        return;
      }
      if (phase !== 'live') takeOver();
      contacts.set(id, mask);
      pending |= mask;
    }
    held = 0;
    for (const x of contacts.values()) held |= x;
    if (phase === 'live') lights(held | pending);
  }

  function animate(now) {
    requestAnimationFrame(animate);
    if (!core || paused || document.hidden) return;
    try {
      if (phase === 'seek') {
        // Emulate every controller poll. During fast-forward show
        // the last callback of each batch and omit those batches' audio.
        const end = mode === 'door' ? decision : stream.length;
        const stop = performance.now() + 13;
        do {
          send(stream[history.length], false);
        } while (history.length < end && performance.now() < stop);
        display();
        if (history.length === end) {
          phase = mode === 'door' ? 'choice' : 'done';
          update();
        }
        return;
      }
      if (phase !== 'live' && phase !== 'replay') return;
      const interval = 1000 / clock;
      elapsed += Math.max(0, Math.min(5 * interval, now - previousTime));
      previousTime = now;
      let changed = false;
      while (elapsed >= interval) {
        elapsed -= interval;
        if (phase === 'live') {
          let pad = held | pending;
          pending = 0;
          if ((pad & 3) === 3) pad &= ~3;
          if ((pad & 12) === 12) pad &= ~12;
          send(pad);
        } else {
          const j = history.length;
          send(mode === 'door' && j === decision && chosen ? 64 : stream[j]);
          if (history.length === stream.length) {
            phase = 'done';
            update();
          }
        }
        changed = true;
        if (phase === 'done') break;
      }
      if (changed) display();
    } catch (e) {
      fail(e);
    }
  }

  function saveMovie() {
    const guid = globalThis.crypto?.randomUUID?.() || '7358a6ad-89fe-45d2-ba5f-188985909444';
    const head = [
      'version 3',
      'emuVersion 20605',
      'rerecordCount 0',
      'palFlag 0',
      'romFilename Nesdoom-Sectors',
      'romChecksum base64:' + config.checksum,
      'guid ' + guid,
      'fourscore 0',
      'microphone 0',
      'port0 1',
      'port1 1',
      'port2 0',
      'FDS 0',
      'NewPPU 1',
      'binary 0',
    ];
    const codes = Array.from(
      { length: 256 },
      (_, b) =>
        '|0|' +
        Array.from('RLDUTSBA', (k, j) => (b & (1 << j) ? k : '.')).join('') +
        '|........||\n',
    );
    const bytes = new Blob([head.join('\n') + '\n', history.map((b) => codes[b]).join('')], {
      type: 'application/octet-stream',
    });
    const link = document.createElement('a');
    link.href = URL.createObjectURL(bytes);
    link.download =
      'Hangar-' +
      (mode === 'door' ? (chosen ? 'open' : 'closed') : mode) +
      '-' +
      history.length +
      '.fm2';
    document.body.append(link);
    link.click();
    link.remove();
    setTimeout(() => URL.revokeObjectURL(link.href), 30000);
  }

  el('point').onsubmit = (e) => {
    e.preventDefault();
    powerOn('stairs');
  };
  el('watch').onclick = () => powerOn('stairs', true);
  el('fromHere').onclick = takeOver;
  el('save').onclick = saveMovie;
  el('mute').onclick = enableSound;
  el('pause').onclick = flipPause;
  el('tap').onclick = () => selectDoor(true);
  el('leave').onclick = () => selectDoor(false);
  el('restart').onclick = () => powerOn(mode);
  el('action').onclick = () => {
    if (paused) flipPause();
    else if (phase === 'title' || phase === 'live') {
      input('start', 16);
      input('start', 0);
    } else takeOver();
  };
  tabs.forEach((t) => (t.onclick = () => powerOn(t.dataset.mode)));
  document.addEventListener('keydown', (e) => {
    if (e.metaKey || e.altKey || e.ctrlKey || !core || e.target.matches('input')) return;
    if (e.code === 'Enter' && e.target.matches('button:focus-visible,summary,input')) return;
    if (e.code === 'KeyP') {
      if (!e.repeat) flipPause();
    } else if (keyboard[e.code]) {
      e.preventDefault();
      if (!e.repeat) input(e.code, keyboard[e.code]);
    }
  });
  document.addEventListener('keyup', (e) => {
    if (keyboard[e.code]) input(e.code, 0);
  });
  window.addEventListener('blur', clearKeys);
  document.addEventListener('visibilitychange', () => {
    clearKeys();
    if (document.hidden && !paused) flipPause();
  });
  function slide(e) {
    const b = el('cross').getBoundingClientRect();
    const x = (e.clientX - b.left) / b.width - 0.5,
      y = (e.clientY - b.top) / b.height - 0.5;
    const mask =
      (Math.abs(x) > 0.16 ? (x < 0 ? 2 : 1) : 0) | (Math.abs(y) > 0.16 ? (y < 0 ? 8 : 4) : 0);
    input('p' + e.pointerId, mask);
  }
  const cross = el('cross');
  cross.onpointerdown = (e) => {
    e.preventDefault();
    cross.setPointerCapture(e.pointerId);
    slide(e);
  };
  cross.onpointermove = (e) => {
    if (cross.hasPointerCapture(e.pointerId)) slide(e);
  };
  for (const button of keys) {
    if (!cross.contains(button)) {
      button.onpointerdown = (e) => {
        e.preventDefault();
        button.setPointerCapture(e.pointerId);
        input('p' + e.pointerId, Number(button.dataset.bit));
      };
    }
    button.onclick = (e) => {
      if (e.detail !== 0) return;
      input('key', Number(button.dataset.bit));
      input('key', 0);
    };
  }
  for (const name of ['pointercancel', 'pointerup', 'lostpointercapture'])
    el('pad').addEventListener(name, (e) => input('p' + e.pointerId, 0));
  el('pad').oncontextmenu = (e) => e.preventDefault();
  text('digest', config.sha256);
  async function load(bytes) {
    if (crypto.subtle) {
      const actual = new Uint8Array(await crypto.subtle.digest('SHA-256', bytes));
      if (Array.from(actual, (b) => b.toString(16).padStart(2, '0')).join('') !== config.sha256)
        throw new Error('This ROM differs from the tested NTSC build. Choose the matching file.');
    }
    if (bytes.length !== 540688 || bytes[12] !== 0)
      throw new Error('Choose a matching 540,688-byte NTSC ROM.');
    rom = bytes;
    const preset = location.hash.slice(1);
    await powerOn(preset === 'stairs' || Object.hasOwn(runs, preset) ? preset : 'free');
  }
  if (config.rom) load(decode(config.rom)).catch(fail);
  else {
    text(
      'loadText',
      'Select the matching Nesdoom-Sectors.nes to play locally. The file stays on this device.',
    );
    text('state', 'Choose ROM');
    el('picker').hidden = false;
    el('file').onchange = async (e) => {
      const file = e.target.files[0];
      if (!file) return;
      try {
        await load(new Uint8Array(await file.arrayBuffer()));
      } catch (e) {
        text('loadText', e.message);
      }
    };
  }
  requestAnimationFrame(animate);
})();
