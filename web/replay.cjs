// SPDX-License-Identifier: GPL-2.0-or-later
// Audit the same WebAssembly build against a native power-on trace.
'use strict';
const fs=require('node:fs');
const path=require('node:path');
const assert=require('node:assert/strict');
const [wasm,...args]=process.argv.slice(2);
assert(args.length && args.length%3===0, 'node web/replay.cjs nestopia.js game.nes movie.pad reference.csv [...]');
const create=require(path.resolve(wasm));
async function audit(image,input,expected) {
 const core=await create();
 const rom=fs.readFileSync(image), pad=fs.readFileSync(input);
 const [header,...lines]=fs.readFileSync(expected,'utf8').trimEnd().split(/\r?\n/);
 const keys=header.split(',');
 const col=name=>{let i=keys.indexOf(name);assert(i>=0);return i};
 const map=['pub','show_sector','show_eye','door_1','show_frags','blocks','show_x','show_y','show_yaw',
 null,'show_pitch','show_feet','lift','show_mode','show_map','show_hp','show_ammo','show_doors','front',null,null,'lift_stage'].map(k=>k?col(k):null);
 const p=col('pad');
 assert.equal(pad.length,lines.length);
 core.HEAPU8.set(rom,core._rom_buffer());
 assert(Math.abs(core._boot(rom.length)-60.0988139)<0.001);
 let pages=0, frags=0,frames=0, sound=0;
 for(const [i,row] of lines.entries()){
  const values=row.split(',');
  assert.equal(Number(values[p]),pad[i]);
  const samples=core._frame(pad[i]);assert(samples>0);sound+=samples;
  if(i<92)continue;
  const read=core._reading;
  for(let j=0;j<map.length;j++){
   if(map[j]===null)continue;
   let v=read(j);
   if(j===11)v*=8;
   if(j===12)v=(v-32)*8;
   // During the title transition PPUCTRL still has title-bank bits.
   // _reading(18) exports only the low nametable select bit.
   const exp=Number(values[map[j]]) & (j===18?1:-1);
   if(v!==exp)throw Error(input+' at '+i+' '+keys[map[j]]+' got '+v+' expected '+exp);
  }
  if(read(0))assert.equal(read(9),0,'Timing flag at '+i);
  frames++;
  pages=read(0);frags=read(4);
 }
 core._shutdown_core();
 console.log(JSON.stringify({image,input,frames,pages,frags,sound}));
}
(async()=>{for(let i=0;i<args.length;i+=3)await audit(...args.slice(i,i+3))})()
 .catch(e=>{console.error(e);process.exitCode=1});
