// SPDX-License-Identifier: GPL-2.0-or-later
// Optional Playwright smoke test. Run at the repository root.
'use strict';
const { chromium } = require('playwright');
const fs = require('node:fs'),
  assert = require('node:assert/strict');
const romDir = process.env.BUILD || 'build';
// Exercise the two single-file builds without any outside network access.
const testServer = require('node:http').createServer((req, res) => {
  if (!['/Play', '/Player'].includes(req.url)) {
    res.writeHead(404);
    res.end();
    return;
  }
  res.writeHead(200, { 'Content-Type': 'text/html;charset=utf-8' });
  fs.createReadStream('build/play' + req.url + '.html').pipe(res);
});
const file = (f) => 'http://127.0.0.1:' + testServer.address().port + '/' + f;
let app;
async function run() {
  await new Promise((ok) => testServer.listen(0, '127.0.0.1', ok));
  app = await chromium.launch({ headless: true, executablePath: process.env.CHROMIUM });
  let issues = [];
  let fresh = async (w, h, hasTouch = false) => {
    let p = await app.newPage({
      viewport: { width: w, height: h },
      hasTouch,
      isMobile: hasTouch,
      acceptDownloads: true,
    });
    p.on('request', (r) => {
      if (
        !r.url().startsWith(file('')) &&
        !r.url().startsWith('blob:') &&
        !r.url().startsWith('data:')
      )
        issues.push(r.url().slice(0, 80));
    });
    p.on('pageerror', (e) => issues.push(e.message.slice(0, 155)));
    p.on('console', (e) => {
      if (e.type() === 'error') issues.push(e.text().slice(0, 150));
    });
    p.setDefaultTimeout(90000);
    return p;
  };
  const wait = (p, state) =>
    p.waitForFunction((s) => document.querySelector('#state').innerText === s, state);
  const snap = (p, n) => p.screenshot({ path: 'build/play/' + n + '.png', fullPage: true });
  const save = async (p, n) => {
    const req = p.waitForEvent('download');
    await p.click('#save');
    await (await req).saveAs('build/play/' + n + '.fm2');
  };
  const read = (p) =>
    p.evaluate(() =>
      ['state', 'count', 'sector', 'gap', 'eye', 'kills'].map(
        (k) => document.getElementById(k).textContent,
      ),
    );
  const walk = async (p, step, yaw, tilt, quick = true) => {
    await p.fill('#step', String(step));
    await p.fill('#yaw', String(yaw));
    await p.fill('#tilt', String(tilt));
    await p.click(quick ? '#quick' : '#watch');
    if (!quick) await wait(p, 'Input replay');
    await wait(p, 'Walk paused');
    const state = await read(p);
    assert.equal(state[4], String(32 + 16 * step));
    assert.equal(state[2], String([24, 42, 43, 25, 26, 27, 36, 35][step]));
    assert.match(await p.innerText('#title'), new RegExp('Step ' + step + ' '));
    assert((await p.innerText('#description')).includes('Facing ' + yaw + ' '));
    assert((await p.innerText('#description')).includes('look ' + tilt + '.'));
    assert.equal(await p.inputValue('#yawRange'), String(yaw));
    console.log('step', step, yaw, tilt, state[1], state[4]);
  };
  let p = await fresh(1240, 915);
  await p.goto(file('Play'));
  await wait(p, 'Title screen');
  await snap(p, 'title');
  console.log(await read(p));
  await p.keyboard.press('Enter');
  await wait(p, 'Live controller');
  await p.waitForFunction(() => document.querySelector('#sector').textContent === '38');
  console.log(await read(p));
  await snap(p, 'play');
  await p.keyboard.down('ArrowUp');
  await p.waitForFunction(() => document.querySelector('#sector').textContent === '37');
  await p.keyboard.up('ArrowUp');
  await p.click('#pause');
  await wait(p, 'Paused');
  await p.click('#mute');
  console.log('held movement', await read(p));
  for (let a of ['closed', 'open']) {
    await p.click('[data-mode="door"]');
    await wait(p, 'Your choice');
    console.log('door reached', await read(p));
    await snap(p, 'door');
    await p.click(a === 'closed' ? '#leave' : '#tap');
    await wait(p, 'Replay ended');
    const state = await read(p);
    console.log(a, state);
    assert.equal(state[1], 'Input 1,661');
    assert.equal(state[2], a === 'closed' ? '3' : '7');
    assert.equal(state[3], a === 'closed' ? '0' : '72');
    assert.equal(state[5], a === 'closed' ? '0' : '1');
    await save(p, a);
    await snap(p, a);
    let pads = (f) =>
      fs
        .readFileSync(f, 'ascii')
        .split('\n')
        .filter((s) => s.startsWith('|'));
    assert.deepEqual(pads('build/play/' + a + '.fm2'), pads('replays/Door-' + a + '-NTSC.fm2'));
  }
  await p.click('#action');
  await wait(p, 'Live controller');
  await p.keyboard.down('ArrowLeft');
  await p.waitForFunction(
    () => Number(document.querySelector('#count').textContent.replace(/\D/g, '')) > 1710,
  );
  await p.keyboard.up('ArrowLeft');
  await p.waitForFunction(
    () => Number(document.querySelector('#count').textContent.replace(/[^0-9]/g, '')) > 1750,
  );
  await p.click('#pause');
  await save(p, 'takeover');
  console.log('takeover', await read(p));
  await p.click('[data-mode="corridor"]');
  await p.waitForFunction(() => document.getElementById('sector').textContent === '38');
  await p.keyboard.press('ArrowRight');
  await wait(p, 'Live controller');
  await p.click('[data-mode="stairs"]');
  await wait(p, 'Walk paused');
  assert.equal((await read(p))[4], '112');
  await snap(p, 'pick');
  await p.focus('#yawRange');
  await p.keyboard.press('ArrowRight');
  assert.equal(await p.inputValue('#yaw'), '129');
  await p.fill('#step', '9');
  await p.click('#quick');
  assert.equal((await read(p))[0], 'Walk paused');
  for (const pick of [
    [0, 0, 0],
    [1, 63, 10],
    [2, 255, -10],
    [3, 192, -4],
    [4, 37, -3],
    [5, 131, 1],
    [6, 218, -7],
    [7, 0, -3],
  ]) {
    await walk(p, ...pick);
    await save(p, 'step' + pick[0]);
  }
  await snap(p, 'back');
  await walk(p, 7, 0, -3, false);
  await save(p, 'step7slow');
  function records(file) {
    return fs
      .readFileSync('build/play/' + file + '.fm2', 'utf8')
      .split('|0|')
      .slice(1);
  }
  assert.deepEqual(records('step7'), records('step7slow'));
  await p.click('#fromHere');
  await wait(p, 'Live controller');
  await p.keyboard.down('ArrowUp');
  await p.waitForFunction(() => Number(document.getElementById('eye').textContent) < 144);
  await p.keyboard.up('ArrowUp');
  await p.close();
  p = await fresh(390, 844, true);
  await p.goto(file('Player'));
  await wait(p, 'Choose ROM');
  await p.setInputFiles('#file', romDir + '/sectors-pal/Nesdoom.nes');
  await p.waitForFunction(() =>
    document.getElementById('loadText').textContent.includes('differs'),
  );
  await p.setInputFiles('#file', romDir + '/sectors/Nesdoom.nes');
  await wait(p, 'Title screen');
  await p.tap('#action');
  await wait(p, 'Live controller');
  await p.waitForFunction(() => document.querySelector('#sector').textContent === '38');
  await snap(p, 'phone');
  const before = await read(p);
  await p.tap('[data-bit="128"]');
  await p.waitForFunction(
    (n) => Number(document.querySelector('#count').textContent.replace(/[^0-9]/g, '')) > n,
    Number(before[1].replace(/[^0-9]/g, '')) + 12,
  );
  await p.tap('#pause');
  await save(p, 'phone');
  assert(fs.readFileSync('build/play/phone.fm2', 'utf8').includes('.......A'));
  await p.tap('[data-mode="door"]');
  await wait(p, 'Your choice');
  await snap(p, 'phone-choice');
  for (const [width, height] of [
    [320, 568],
    [360, 740],
    [412, 915],
    [664, 370],
    [844, 390],
    [768, 1024],
    [1050, 720],
  ]) {
    await p.setViewportSize({ width, height });
    const layout = await p.evaluate(() => ({
      width: document.documentElement.scrollWidth,
      screen: innerWidth,
      padBottom: Math.round(document.querySelector('.pad').getBoundingClientRect().bottom),
      viewport: innerHeight,
    }));
    console.log(layout);
    assert(layout.width <= layout.screen);
    assert(layout.padBottom <= layout.viewport);
    if ([320, 844, 768].includes(width)) await snap(p, 'size' + width);
  }
  await p.tap('[data-bit="8"]');
  await wait(p, 'Live controller');
  await p.close();
  p = await fresh(390, 844, true);
  await p.goto(file('Play') + '#door');
  await wait(p, 'Your choice');
  assert.equal((await read(p))[1], 'Input 1,154');
  await p.tap('[data-bit="64"]');
  await wait(p, 'Input replay');
  await p.tap('[data-bit="4"]');
  await wait(p, 'Live controller');
  await p.close();
  p = await fresh(390, 844, true);
  await p.goto(file('Play') + '#stairs');
  await wait(p, 'Walk paused');
  await snap(p, 'pick-phone');
  await walk(p, 3, 192, -4);
  await snap(p, 'below-phone');
  for (const [width, height] of [
    [320, 568],
    [360, 740],
    [412, 915],
    [664, 370],
    [844, 390],
    [768, 1024],
    [1050, 720],
  ]) {
    await p.setViewportSize({ width, height });
    const layout = await p.evaluate(() => ({
      width: document.documentElement.scrollWidth,
      screen: innerWidth,
      bottom: Math.round(document.querySelector('#fromHere').getBoundingClientRect().bottom),
      height: innerHeight,
    }));
    console.log('pick', layout);
    assert(layout.width <= layout.screen);
    assert(layout.bottom <= layout.height);
    if ([320, 664].includes(width)) await snap(p, 'point' + width);
  }
  await p.tap('#fromHere');
  await wait(p, 'Live controller');
  await p.close();
  assert.deepEqual(issues, []);
  console.log('UI ok');
}
run()
  .catch((e) => {
    console.error(e.message.slice(0, 440), e.stack.slice(0, 325));
    process.exitCode = 1;
  })
  .finally(async () => {
    await app?.close();
    testServer.close();
  });
