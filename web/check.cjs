// SPDX-License-Identifier: GPL-2.0-or-later
'use strict';
const {chromium}=require('playwright');
const fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict'),crypto=require('node:crypto');
const [html,out]=process.argv.slice(2);
assert(html&&out,'node web/check.cjs NES-Lab.html scratch-directory');
fs.mkdirSync(out,{recursive:true});
const src=fs.readFileSync(html,'utf8');
const hash=b=>crypto.createHash('sha256').update(b).digest('hex');
async function check(){
 const browser=await chromium.launch(process.env.BROWSER_EXE?{executablePath:process.env.BROWSER_EXE}:{}), errors=[];
 try{
  async function open(width,height,mobile=false){
   const ctx=await browser.newContext({viewport:{width,height},hasTouch:mobile,isMobile:mobile,acceptDownloads:true});
   const page=await ctx.newPage();
   page.setDefaultTimeout(55000);
   page.on('pageerror',e=>errors.push(e.message));
   page.on('request',r=>{if(/^https?:/.test(r.url()))errors.push(r.url())});
   await page.setContent(src);
   await page.waitForFunction(()=>!document.getElementById('play').disabled);
   assert.equal(await page.locator('#state').textContent(),'Ready');
   if(await page.locator('#pairs').isVisible()){
    assert.equal(await page.locator('#name').textContent(),'Hangar Lights');
   }else assert.equal(await page.locator('#rate').textContent(),'30.05');
   return page;
  }
  const p=await open(1366,800), click=id=>p.locator('#'+id).click();
  const state=async text=>p.waitForFunction(t=>document.getElementById('state').textContent===t,text);
  const snapshot=(page,name)=>page.screenshot({path:path.join(out,name+'.png'),fullPage:true});
  async function file(id){
    const pending=p.waitForEvent('download');
    await click(id);
    const f=await pending;
    const dest=path.join(out,f.suggestedFilename());
    await f.saveAs(dest);
    return fs.readFileSync(dest);
  }
  const withLights=await p.locator('#pairs').isVisible();
  if(withLights){
   await snapshot(p,'lights');
   assert.equal(hash(await file('rom')),await p.locator('#sha').textContent());
   await click('arc');await state('Ready');
  }
  await snapshot(p,'ready');
  assert.equal(await p.locator('#edition').inputValue(),'vault');
  const rom=await file('rom');
  const recorded=await file('save');
  const text=recorded.toString('ascii');
  const checksum=crypto.createHash('md5').update(rom.subarray(16)).digest('base64');
  assert(text.includes('romChecksum base64:'+checksum+'\n'));
  const unpack=b=>Buffer.from(b.toString('ascii').split('\n').filter(x=>x[0]==='|').map(line=>{
    const keys=line.split('|')[2];
    return Array.from(keys,(c,i)=>c==='.'?0:1<<i).reduce((a,b)=>a|b,0)
  }));
  const before=unpack(recorded);
  assert.equal(hash(rom),await p.locator('#sha').textContent());
  assert.equal(before.toString('base64'),await p.evaluate(()=>config.runs.free.keys));
  await click('sound');
  assert.equal(await p.locator('#sound').getAttribute('aria-pressed'),'true');
  await p.locator('#chapters').selectOption({index:3});
  await state('Replay');
  await p.waitForFunction(()=>+document.getElementById('feet').textContent===12);
  await click('toggle');await state('Replay paused');
  assert.equal(await p.locator('#eye').textContent(),'26');
  const count=async()=>Number(await p.locator('#seek').inputValue());
  const at=await count();
  await click('step');
  assert.equal(await count(),at+1);
  await click('play');await state('Live');
  await p.keyboard.down('ArrowRight');
  await p.keyboard.down('KeyZ');
  await p.waitForFunction(n=>+document.getElementById('seek').value>n+35,at);
  await p.keyboard.up('KeyZ');await p.keyboard.up('ArrowRight');
  await p.keyboard.press('Space');
  await state('Paused');
  const branchMovie=await file('save');
  fs.writeFileSync(path.join(out,'branch.fm2'),branchMovie);
  const after=unpack(branchMovie);
  assert.equal(Buffer.compare(after.subarray(0,at+1),before.subarray(0,at+1)),0);
  assert(after.subarray(at+1).includes(129));
  assert(!after.equals(before.subarray(0,after.length)));
  fs.writeFileSync(path.join(out,'branch.pad'),after);
  await snapshot(p,'branch');
  const pixels=await p.evaluate(()=>{
    const rgba=document.querySelector('#game').getContext('2d').getImageData(0,0,256,240).data;
    const rgb=[];
    for(let i=0;i<rgba.length;i+=4)rgb.push(rgba[i],rgba[i+1],rgba[i+2]);
    return btoa(rgb.map(n=>String.fromCharCode(n)).join(''))
  });
  fs.writeFileSync(path.join(out,'branch.rgb'),Buffer.from(pixels,'base64'));
  await click('reset');await state('Live');
  const choose=async value=>{
   await p.locator('#chapters').selectOption({value});
   await p.waitForFunction(()=>!document.getElementById('play').disabled);
  };
  const canvas=()=>p.locator('#game').evaluate(c=>c.toDataURL());
  await choose('light');await state('Replay');
  await click('toggle');await state('Replay paused');
  await p.locator('#seek').evaluate(sl=>{
    sl.value=180;
    for(const name of ['input','change'])sl.dispatchEvent(new Event(name));
  });
  await state('Replay paused');
  assert.equal(await count(),180);
  const lit=await canvas();
  const testMovie=unpack(await file('save'));
  assert.equal(testMovie.toString('base64'),await p.evaluate(()=>config.runs.light.keys));
  await choose('dark');await state('Replay paused');
  assert.equal(await count(),180);
  assert.notEqual(await canvas(),lit);
  await choose('light');await state('Replay paused');
  assert.equal(await canvas(),lit);
  const edition=async value=>{
    await p.locator('#edition').selectOption(value);
    await state('Replay paused');
    assert.equal(await count(),180);
    const rom=await file('rom');
    assert.equal(hash(rom),await p.evaluate(v=>config.targets[v].sha,value));
    assert.deepEqual(testMovie,unpack(await file('save')));
    return canvas();
  };
  const meter=await edition('meter');
  assert.notEqual(meter,lit);
  assert.notEqual(await edition('free'),meter);
  assert.equal(await edition('vault'),lit);
  await p.keyboard.press('KeyL');await state('Live');
  await p.waitForFunction(()=>+document.getElementById('seek').value>190);
  await click('toggle');await state('Paused');
  const lampMovie=await file('save');
  assert.equal(unpack(lampMovie)[180],96);
  fs.writeFileSync(path.join(out,'lamp.fm2'),lampMovie);
  fs.writeFileSync(path.join(out,'lamp.pad'),unpack(lampMovie));
  await choose('full');await state('Replay');
  assert.equal(+(await p.locator('#seek').getAttribute('max')),before.length);
  await click('opt0');await state('Ready');assert.equal(await p.locator('#rate').textContent(),'20.03');
  assert.equal(await p.locator('#edition').inputValue(),'free');
  await click('opt1');await state('Ready');assert.equal(await p.locator('#rate').textContent(),'25.04');
  await click('watch');await state('Replay');
  await p.waitForFunction(()=>+document.getElementById('seek').value>150);
  await p.keyboard.down('KeyA');await state('Live');await p.keyboard.up('KeyA');
  await click('hangar');await state('Ready');
  assert.equal(await p.locator('#roomlabel').textContent(),'Sector');
  assert.equal(await p.locator('#editions').isVisible(),false);
  await p.locator('#chapters').selectOption({index:2});
  await state('Replay');
  await p.waitForFunction(()=>+document.getElementById('feet').textContent>=24);
  await click('toggle');await state('Replay paused');
  await snapshot(p,'hangar');
  if(withLights){
   const compare=async(id,frame)=>{
    await click(id);await state('Replay paused');
    assert.equal(await count(),frame+1);
    assert.equal(await p.locator('#refresh').textContent(),String(frame));
    assert.equal(await p.locator('#warning').isVisible(),false);
    return canvas();
   };
   const atStairs=await count(),litCart=await p.locator('#sha').textContent();
   await p.locator('#hangarEdition').selectOption('hangar');
   await state('Replay paused');assert.equal(await count(),atStairs);
   assert.equal(await p.locator('#pairs').isVisible(),false);
   assert.notEqual(await p.locator('#sha').textContent(),litCart);
   await p.locator('#hangarEdition').selectOption('illuminated');
   await state('Replay paused');assert.equal(await count(),atStairs);
   assert.equal(await p.locator('#sha').textContent(),litCart);
   if(await p.locator('#opt3').isVisible()){
    await click('opt3');await state('Ready');
    assert.equal(hash(unpack(await file('save'))),'0d64dbd26656a715e0900f92d04d74effaea522921235325fa5a5e8e25655d70');
    await p.locator('#chapters').selectOption('1810');await state('Replay');
    await click('toggle');await state('Replay paused');
    assert((await count())>=1810);
    await snapshot(p,'corridor');
   }
   const on=await compare('lamps',1500);
   await snapshot(p,'landing');
   assert.notEqual(on,await compare('lamps',1500));
   assert.equal(on,await compare('lamps',1500));
   const read=async()=>Promise.all(['health','ammo','kills'].map(id=>p.locator('#'+id).textContent()));
   const shot=await compare('shot',1710);
   assert.deepEqual(await read(),['75','36','4']);
   const fired=unpack(await file('save'));
   assert.notEqual(shot,await compare('shot',1710));
   assert.deepEqual(await read(),['71','37','3']);
   const spared=unpack(await file('save'));
   assert.equal(fired.length,1721);assert.equal(spared.length,1721);
   assert.equal(fired[1635],128);
   fired[1635]=0;assert.deepEqual(fired,spared);
   await p.keyboard.down('KeyL');await state('Live');await p.keyboard.up('KeyL');
   await click('toggle');await state('Paused');
   const branch=unpack(await file('save'));
   assert.deepEqual(branch.subarray(0,1711),spared.subarray(0,1711));
   assert.equal(branch[1711],96);
   console.log('Passed lamp comparison, shot comparison, same-frame cartridge switch and takeover.');
  }
  await click('help');
  await p.locator('#about summary').click();
  const source=await file('source');
  assert(source.length>1e6);
  await click('close');
  console.log(JSON.stringify({rom:hash(rom),replay:before.length,branchAt:at+1,branchLength:after.length,source:source.length}));
  await p.close();
  const mobile=await open(390,844,true);
  const dev=await mobile.context().newCDPSession(mobile);
  const points=await mobile.evaluate(()=>['.up','.ab button:last-child'].map(s=>{
    const el=document.querySelector(s).getBoundingClientRect();return {x:el.x+el.width/2,y:el.y+el.height/2}
  }));
  await dev.send('Input.dispatchTouchEvent',{type:'touchStart',touchPoints:points});
  await mobile.waitForFunction(()=>document.querySelectorAll('[data-bit].on').length===2);
  await snapshot(mobile,'touch');
  await dev.send('Input.dispatchTouchEvent',{type:'touchEnd',touchPoints:[]});
  await mobile.waitForFunction(()=>document.querySelectorAll('[data-bit].on').length===0);
  for(const [width,height] of [[320,568],[375,820],[390,844],[768,1024],[844,390],[1280,720]]){
    await mobile.setViewportSize({width,height});
    const actual=await mobile.evaluate(()=>document.documentElement.scrollWidth);
    assert(actual<=width,'Overflow '+width+' to '+actual);
  }
  assert.deepEqual(errors,[]);
  console.log('Passed local-only boot, ROM source and FM2 downloads, controls, two-finger input, timing, game switch, route jump and takeover.');
 }finally{await browser.close()}
}
check().catch(e=>{console.error(e);process.exitCode=1});
