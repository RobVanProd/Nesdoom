/* SPDX-License-Identifier: GPL-2.0-or-later
 * Cross-check the browser's actual WebAssembly emulator against the
 * unmodified native Nestopia core. Use native captures from the same ROM.
 */
'use strict';
const fs = require('node:fs');
const path = require('node:path');
const { createHash } = require('node:crypto');
const assert = require('node:assert/strict');
const [folder, rom, choice, corridor] = process.argv.slice(2);
const create = require(path.resolve(folder, 'nestopia.js'));
const data = fs.readFileSync(rom);
const hash = (b) => createHash('sha256').update(b).digest('hex');

async function verify(name, controls, video, audio, trace) {
  const core = await create();
  core.HEAPU8.set(data, core._rom_buffer());
  const rate = core._boot();
  assert(Math.abs(rate - 60.0988139) < 0.00001, 'wrong refresh rate');
  const buttons = fs.readFileSync(controls);
  const lines = fs.readFileSync(trace, 'utf8').trim().split('\n');
  const keys = lines.shift().split(',');
  const fields = [
    'pub',
    'show_sector',
    'show_eye',
    'door_1',
    'show_frags',
    'blocks',
    'show_x',
    'show_y',
    'show_yaw',
    'show_pitch',
  ];
  const columns = fields.map((k) => keys.indexOf(k));
  assert.equal(lines.length, buttons.length);
  assert.equal(fs.statSync(video).size, buttons.length * 256 * 240 * 3);
  const fd = fs.openSync(video, 'r');
  const frame = Buffer.alloc(256 * 240 * 3);
  const actual = Buffer.alloc(frame.length);
  const output = createHash('sha256');
  const samples = fs.readFileSync(audio);
  let sample = 0,
    xx = 0,
    xy = 0,
    yy = 0,
    worst = 0,
    different = 0;
  for (let i = 0; i < buttons.length; ++i) {
    const count = core._frame(buttons[i]);
    assert(count >= 0 && count <= 2048);
    const row = lines[i].split(',');
    assert.equal(+row[1], buttons[i]);
    for (let k = 0; k < fields.length; ++k) {
      assert.equal(
        core._reading(k === 9 ? 10 : k),
        +row[columns[k]],
        name + ' ' + i + ' ' + fields[k],
      );
    }
    if (i > 92) assert.equal(core._reading(9), 0, 'cartridge fault');
    const memory = core.HEAPU8;
    const ptr = core._picture();
    for (let x = 0, p = ptr; x < actual.length; p += 4) {
      actual[x++] = memory[p];
      actual[x++] = memory[p + 1];
      actual[x++] = memory[p + 2];
    }
    assert.equal(fs.readSync(fd, frame, 0, frame.length, null), frame.length);
    assert(actual.equals(frame), name + ' RGB discrepancy at ' + i);
    output.update(actual);
    const pcm = core.HEAP16,
      index = core._pcm() / 2;
    for (let j = 0; j < 2 * count; ++j) {
      const a = pcm[index + j],
        b = samples.readInt16LE(sample);
      sample += 2;
      xx += a * a;
      xy += a * b;
      yy += b * b;
      worst = Math.max(worst, Math.abs(a - b));
      if (a !== b) different++;
    }
  }
  fs.closeSync(fd);
  core._shutdown_core();
  assert.equal(sample, samples.length);
  const correlation = xy / Math.sqrt(xx * yy);
  assert(correlation > 0.999);
  return {
    name,
    frames: buttons.length,
    controller_sha256: hash(buttons),
    rgb_sha256: output.digest('hex'),
    every_pixel_matched: true,
    fields_checked_at_each_refresh: fields,
    stereo_samples: sample / 4,
    max_audio_sample_error: worst,
    changed_audio_values: different,
    audio_correlation: +correlation.toFixed(8),
  };
}

(async () => {
  const runs = {};
  for (const action of ['closed', 'open']) {
    const stem = path.join(choice, action);
    runs[action] = await verify(
      action,
      stem + '.pad',
      stem + '-0.rgb',
      stem + '-0.s16',
      stem + '-0.csv',
    );
    console.log(action, runs[action].frames);
  }
  if (corridor) {
    runs.corridor = await verify(
      'corridor',
      ...['replay.pad', 'raw.rgb', 'sound.s16', 'trace.csv'].map((f) => path.join(corridor, f)),
    );
    console.log('corridor', runs.corridor.frames);
  }
  const report = { rom_sha256: hash(data), core: 'Nestopia 2.0.0 f7f5868', runs };
  fs.writeFileSync(path.join(folder, 'browser.json'), JSON.stringify(report, null, 2) + '\n');
})().catch((error) => {
  console.error(error);
  process.exitCode = 1;
});
