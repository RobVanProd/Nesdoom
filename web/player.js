// SPDX-License-Identifier: GPL-2.0-or-later
// Nestopia supplies every game pixel and all audio samples. Recording, seeking,
// branching and live play use the exact same one-byte controller callback.
(() => {
'use strict';
const $ = id => document.getElementById(id);
const set = (id,s) => {
 const e=$(id);
 if (e.textContent!==String(s)) e.textContent=s;
};
const label = (id,s) => $(id).querySelector('span').textContent=s;
const icon = (id,s) => $(id).querySelector('use').setAttribute('href','#i-'+s);
const decode = str => Uint8Array.from(atob(str), c=>c.charCodeAt(0));
const timecode = ticks => {
 const t=Math.floor(ticks/60.0988139);
 return Math.floor(t/60)+':'+String(t%60).padStart(2,'0');
};
const hz=60.0988139;
const liveStart=109;
const tv=$('game').getContext('2d',{alpha:false});
const picture=tv.createImageData(256,240);
const chart=$('graph').getContext('2d');
const touchKeys=Array.from(document.querySelectorAll('button[data-bit]'));
const keys={ArrowUp:8,KeyW:8,ArrowDown:4,KeyS:4,ArrowLeft:2,KeyA:2,ArrowRight:1,KeyD:1,
 KeyZ:128,KeyX:64,ShiftLeft:32,ShiftRight:32,KeyC:32,Enter:16};
const held=new Map();
const choices={arc:['paced','fast','free'],hangar:['demo','sweep','overlook']};
if(config.runs.corridor)choices.hangar.push('corridor');
const selections={arc:2,hangar:0};
const hasLights=!!config.targets.illuminated;
let hangarEdition=hasLights?'illuminated':'hangar';
const lit=()=>game==='hangar'&&hangarEdition==='illuminated';
const scenes={control:'Lamps on',off:'Lamps off',tap:'One shot',pacifist:'No shot'};
let game=hasLights?'hangar':'arc', variant='free', edition='vault', cart, demo, srcPad, history=[];
let core=null, generation=0, pos=0, booting=true, state='ready', replay=false;
let lastTime=0, carry=0, speedTime=0, speedCount=0, lastPage=0, lastChange=0, gapList=[];
let challenge=false, example='';
let button=0, queuedKeys=0, gamepadHeld=0, lastPad=0, dragging=false, dragPlay=false;
let output=false, audio, mixer, nextSample=0, audioRate=48000;
let lastLabel='', messageTimer=0, resumeHelp=false;
const port=Array.from('→←↓↑TSBA',c=>{
 let i=document.createElement('i'); i.textContent=c; $('padtrace').append(i);return i;
});
function logo(){
 const ctx=$('logo').getContext('2d');
 const glyphs={N:[17,25,29,31,23,19,17],E:[31,16,16,30,16,16,31],
 S:[15,16,16,14,1,1,30],D:[30,17,17,17,17,17,30],O:[14,17,17,17,17,17,14],M:[17,27,31,21,17,17,17]};
 let x=0;
 for(const c of 'NESDOOM'){
  ctx.fillStyle=x<20?'#ffb34a':'#f7f4ed';
  glyphs[c].forEach((row,y)=>{
   for(let i=0;i<5;i++) if(row & (16>>i)) ctx.fillRect(x+i,y,2,1);
  });
  x+=7;
 }
}
function banner(s,ms=0){
 clearTimeout(messageTimer);
 $('message').hidden=!s;set('message',s);
 if(ms) messageTimer=setTimeout(()=>banner(''),ms);
}
function report(e){
 booting=false;setState('paused');
 banner('Stopped. '+e.message);console.error(e);
}
function board(){
 const isArc=game==='arc';
 variant=choices[game][selections[game]];
 const skin=variant==='free'?edition:variant;
 cart=config.targets[isArc?skin:hangarEdition];
 $('hangarChoices').hidden=isArc||!hasLights;
 $('hangarEdition').value=hangarEdition;
 $('pairs').hidden=!lit();
 $('readings').hidden=isArc;
 const matched=lit()&&!!scenes[example];
 const lamps=example==='control'||example==='off';
 $('lamps').setAttribute('aria-pressed',String(matched&&lamps));
 $('shot').setAttribute('aria-pressed',String(matched&&!lamps));
 set('lamps',lamps?(example==='control'?'Show lamps off':'Show lamps on'):'Compare lamps');
 set('shot',matched&&!lamps?(example==='tap'?'Show no shot':'Show one shot'):'Compare shots');
 $('editions').hidden=!isArc;
 $('edition').value=variant==='free'?edition:'free';
 demo=config.runs[example||variant];srcPad=decode(demo.keys);
 set('name',isArc?'Arc Fault':lit()?'Hangar Lights':'Hangar');
 set('kind',isArc?(example==='light'?'Lamp test • switching':example==='dark'?'Lamp test • off':'NES original'):'E1M1 • sector renderer');
 set('intro',example?'Pause and switch runs in the menu to compare the same frame. Press L to take over and change lamps.':isArc?'Clear the sentries and tap B at the green relay. Press L or Select + B to switch lamps.':'Escape the Hangar. Turn toward a door and tap B to open it. Select a route below to watch a run.');
 set('goals',isArc?'Vault smooths wall edges. Meter adds a floor grid. Lit uses a taller view. Pause a 30 FPS replay and switch graphics to compare the same moment. The 20 and 25 FPS options always use Lit. Use B + left or right to strafe, Select + up or down to look, and Select + B to switch lamps. Ordinary play has 48 enemies. The full replay uses B + Start at power-on for 72.':'Hangar is a custom NES adaptation of E1M1 with 85 sectors. Hold B while moving to run, or release the D-pad and tap B to use a door. The third replay turns in place above the stairs.');
 if(lit()){
   set('intro','Tap B at a door. Use Select + B or L to switch the lamps. Choose a comparison below to try two controller inputs.');
   set('goals',$('goals').textContent+' Both landing tests run from power-on. Compare lamps changes just Select + B at frame 1422. Compare shots changes just A at frame 1635. The frame counter starts at zero. Switch back and forth, jump to the lead-in or take control at any time.');
   if(matched){
     set('kind','Upper landing  •  '+scenes[example]);
     set('intro',lamps?'Only Select + B at frame 1422 differs. Compare the ceiling, the light on the deck and the shadow under the guard.':'Only A at frame 1635 differs. Compare health, ammo and kills. Jump to “Before shot” to take over and try it yourself.');
   }
 }
 set('units',isArc?'Feet, eye and lift are heights in this game’s map units. Each stair rises four units. The eye is 14 units above the floor. Door is the opening height. The lift readout follows this bay.':'Heights use original map units. Door follows sector 4. Lift follows sector 70 even when it is out of sight. Look shifts the horizon independently of your feet.');
 set('roomlabel',isArc?'Bay':'Sector');
 set('shift',isArc?'X + ← →':'X + D-pad');
 set('move',isArc?'Strafe':'Run');
 set('board','Nestopia  •  512 KiB PRG  /  '+cart.chr+' KiB CHR  /  8 KiB cart RAM');
 set('sha',cart.sha);
 $('arc').setAttribute('aria-pressed',String(isArc));
 $('hangar').setAttribute('aria-pressed',String(!isArc));
 $('opt3').hidden=isArc||!config.runs.corridor;
 choices[game].forEach((kind,i)=>{
   const el=$('opt'+i);
   el.setAttribute('aria-pressed',String(!matched&&i===selections[game]));
   set('opt'+i,(isArc?['20 FPS','25 FPS','Up to 30']:['Exit','All 29','Overlook','Corridor'])[i]);
   el.title=(isArc?['Even three-refresh pacing','Five views every twelve refreshes','Publish each view as soon as it is ready']:['Exit route','Clear all enemies','Repeat the busiest turn','Play the route used in the video comparison'])[i];
 });
 const list=$('chapters');
 list.replaceChildren(new Option('Jump to a replay scene…',''));
 for(let [title,frame] of demo.chapters) list.add(new Option(timecode(frame)+'  ·  '+title,String(frame)));
 if(isArc){
   if(example!=='light')list.add(new Option('Lamp test  ·  Switch lights','light'));
   if(example!=='dark')list.add(new Option('Lamp test  ·  Lights off','dark'));
   if(example)list.add(new Option('Full run  ·  12 bays','full'));
   list.add(new Option('New game  ·  72 sentries','challenge'));
 }
}
function setState(next){
 state=next;
 document.body.dataset.state=state;
 const playing=state==='running', ready=state==='ready';
 let status=ready?'Ready':(replay?'Replay':'Live');
 if(booting)status='Loading';
 else if(state==='paused')status=replay?'Replay paused':'Paused';
 else if(state==='done')status='Replay over';
 set('state',status);
 icon('toggle',playing?'pause':'play');
 label('play',replay?'Take control':(ready?'Play now':(playing?'Pause':'Resume')));
 icon('play',playing&&!replay?'pause':'pad');
 label('watch',replay?(playing?'Pause run':(state==='done'?'Replay':'Resume run')):'Watch run');
 icon('watch',replay&&playing?'pause':'play');
 label('save',replay||ready?'Replay .fm2':'My run .fm2');
 $('seek').disabled=(!replay&&!ready)||booting;
 for(const id of ['toggle','step','play','watch','save','lamps','shot'])$(id).disabled=booting;
 if(!playing)mutePending();
 set('speed',playing?'NTSC · 60.10 Hz':(ready?'NTSC · 60.10 Hz':'NES '+pos));
 lastTime=0;carry=0;speedTime=0;speedCount=0;
}
function draw(){
 if(!core)return;
 const p=core._picture();
 picture.data.set(core.HEAPU8.subarray(p,p+picture.data.length));
 tv.putImageData(picture,0,0);
}
function gauge(){
 let sum=0;
 chart.fillStyle='#0d0f12';chart.fillRect(0,0,800,80);
 for(let y of [22,44,66]){
   chart.fillStyle='#252a30';chart.fillRect(0,y,800,1);
 }
 gapList.forEach((gap,i)=>{
   let x=(50-gapList.length+i)*16, height=Math.min(78,gap*11);
   sum+=gap;
   chart.fillStyle=gap<=3?'#84d7cd':gap<=5?'#ffb34a':'#ff8668';
   chart.fillRect(x+2,80-height,12,height);
 });
 set('rate',gapList.length>=2?(hz*gapList.length/sum).toFixed(2):'—');
 set('history',gapList.length?'Refreshes per view · '+gapList.length+' gaps':'Refreshes per view');
 set('gap',gapList.length?gapList.at(-1)+' last  /  '+Math.max(...gapList)+' peak':'Waiting for play');
}
function render(){
 draw();
 const frame=state==='ready'?0:pos;
 if(!dragging){
  let length=replay||state==='ready'?srcPad.length:Math.max(frame,1);
  $('seek').max=length;$('seek').value=frame;
  $('seek').style.setProperty('--at',100*frame/length+'%');
  set('time',timecode(frame));set('duration',(replay||state==='ready')?' / '+timecode(length):'');
 }
 const read=core._reading;
 const valid=pos>94&&lastPage>0;
 const isArc=game==='arc';
 set('pages',valid?'Page '+lastPage:'Power on');
 set('gate',valid?(isArc?(read(3)+256)/8:read(3)):'—');
 set('room',valid?String(read(1)).padStart(2,'0'):'—');
 set('eye',valid?read(2)/(isArc?8:1):'—');
 set('feet',valid?read(11)*(isArc?1:8):'—');
 set('lift',valid?(isArc?read(12):(read(12)-32)*8):'—');
 if(!isArc){
  set('refresh',pos?pos-1:'—');
  for(const [id,key] of [['health',15],['ammo',16],['kills',4]])set(id,valid?read(key):'—');
 }
 // Fault bits are diagnostic game bytes, separate from core failures.
 const fault=valid?read(9):0;
 $('warning').hidden=!fault;
 if(fault)set('warning','Game timing flag '+fault+' at refresh '+pos);
 if(lastLabel!==lastPage){gauge();lastLabel=lastPage}
 port.forEach((el,i)=>el.classList.toggle('on',!!(button&(1<<i))));
 touchKeys.forEach(el=>el.classList.toggle('on',!!(button & Number(el.dataset.bit))));
}
function advance(pad,listen){
 const count=core._frame(pad);
 if(count<0)throw Error('Missing a video or audio callback.');
 if(listen && output && count)queueSound(count);
 history.push(pad);
 pos++;button=pad;
 const page=pos>94?core._reading(0):0;
 if(page!==lastPage){
  if(lastChange){
    gapList.push(pos-lastChange);
    if(gapList.length>50)gapList.shift();
  }
  lastChange=pos;lastPage=page;
 }
}
// Seeking always reboots. It never edits the cartridge, RAM or the core clock.
async function load(mode='ready', target=0, play=true){
 const job=++generation;
 booting=true;
 held.clear();queuedKeys=0;dragging=false;
 replay=mode==='replay';
 if(!replay)example='';
 challenge=game==='arc' && ((replay&&!example)||mode==='challenge');board();
 setState('ready');
 banner(target>400?'Running from power-on…':'');
 if(core)core._shutdown_core();
 core=null;
 const instance=await CreateNestopia();
 if(job!==generation)return;
 core=instance;
 const rom=decode(cart.rom);
 core.HEAPU8.set(rom,core._rom_buffer());
 const clock=core._boot(rom.length);
 if(!(clock>59&&clock<61))throw Error('Check the NTSC cartridge header.');
 pos=0;gapList=[];button=0;history=[];lastChange=0;lastPage=0;lastLabel='';
 const goal=replay?Math.min(srcPad.length,target):liveStart;
 let checkpoint=performance.now();
 while(pos<goal){
   advance(replay?srcPad[pos]:(pos===92?(mode==='challenge'?80:16):0),false);
   if(performance.now()-checkpoint>45){
     draw();
     banner('Power-on replay  '+Math.floor(100*pos/goal)+'%');
     await new Promise(resolve=>requestAnimationFrame(resolve));
     if(job!==generation)return;
     checkpoint=performance.now();
   }
 }
 booting=false;
 banner('');
 setState(mode==='ready'?'ready':pos===srcPad.length?'done':play?'running':'paused');
 render();
}
function boot(...args){load(...args).catch(report)}
function takeover(){
 if(booting)return;
 const branching=replay;
 replay=false;
 setState('running');
 if(branching){
   if(lit()&&example){example='';board()}
   banner('You have control',900);
 }
}
function pause(){
 setState('paused');
 render();
}
function toggle(){
 if(booting)return;
 if(state==='running')pause();
 else if(state==='done')boot('replay');
 else if(state==='ready')takeover();
 else setState('running');
}
function newInput(bit){
 if(booting||$('about').open)return;
 const startOnly=state==='ready'&&bit===16;
 if(replay||state==='ready')takeover();
 if(!startOnly)queuedKeys|=bit;
}
function readGamepad(){
 let ports;
 try{ports=navigator.getGamepads?.()}catch{return 0}
 const p=ports?.find(x=>x?.connected&&x.mapping==='standard');
 if(!p)return 0;
 let b=0;
 for(const [i,v] of [[0,128],[1,64],[2,64],[8,32],[9,16],[12,8],[13,4],[14,2],[15,1]])
   if(p.buttons[i]?.pressed)b|=v;
 if(p.axes[0]>.45)b|=1;
 if(p.axes[0]<-.45)b|=2;
 if(p.axes[1]>.45)b|=4;
 if(p.axes[1]<-.45)b|=8;
 return b;
}
function pad(){
 let b=queuedKeys|gamepadHeld;queuedKeys=0;
 for(const v of held.values())b|=v;
 if((b&12)===12)b&=~12;
 if((b&3)===3)b&=~3;
 return b;
}
function tick(sound=true){
 if(replay && pos>=srcPad.length){setState('done');return}
 advance(replay?srcPad[pos]:pad(),sound);
 if(replay && pos===srcPad.length)setState('done');
}
function step(){
 if(booting||state==='done')return;
 if(state!=='paused')pause();
 tick(false);
 render();
 set('speed','NES '+pos);
}
function loop(t){
 requestAnimationFrame(loop);
 if(booting||document.hidden||$('about').open)return;
 try {
  const gp=readGamepad();
  if(gp&~lastPad)newInput(gp&~lastPad);
  gamepadHeld=lastPad=gp;
  if(state!=='running'||dragging)return;
  if(!lastTime){lastTime=t;speedTime=t;return}
  carry+=Math.max(0,Math.min(120,t-lastTime))*hz/1000;
  lastTime=t;
  let count=0;
  while(carry>=1 && state==='running'){
    carry--;
    tick();
    count++;
  }
  if(count){
    render();
    speedCount+=count;
    if(t-speedTime>=1500&&state==='running'){
      const pct=Math.round(100000*speedCount/(hz*(t-speedTime)));
      set('speed','NTSC · '+Math.min(pct,101)+'%');
      speedTime=t;speedCount=0;
    }
  }
 }catch(e){report(e)}
}
function mutePending(){
 if(mixer){mixer.disconnect();mixer=null}
 nextSample=0;
}
async function toggleSound(){
 if(!output){
  try{
   audio??=new (window.AudioContext||window.webkitAudioContext)({sampleRate:48000});
   await audio.resume();
  }catch(e){banner('Audio is unavailable in this browser',2400);return}
 }
 output=!output;
 if(!output)mutePending();
 icon('sound',output?'vol':'muted');
 $('sound').setAttribute('aria-pressed',String(output));
 $('sound').title=output?'Disable sound':'Enable sound';
 $('sound').setAttribute('aria-label',$('sound').title);
}
function queueSound(n){
 if(!mixer){
   mixer=audio.createGain();mixer.gain.value=.6;mixer.connect(audio.destination);
 }
 const data=core.HEAP16, index=core._pcm()>>1;
 const buf=audio.createBuffer(2,n,audioRate);
 for(let i=0;i<2;i++){
    const channel=buf.getChannelData(i);
    for(let j=0;j<n;j++)channel[j]=data[index+2*j+i]/32768;
 }
 if(nextSample<audio.currentTime || nextSample>audio.currentTime+.25)nextSample=audio.currentTime+.065;
 const node=audio.createBufferSource();
 node.buffer=buf;
 node.connect(mixer);
 node.start(nextSample);
 nextSample+=buf.duration;
}
function press(key,value){
 if(!value||booting)return;
 if(state==='ready' && (value&16)){
   if(game==='arc' && (value&64))boot('challenge');
   else takeover();
   return;
 }
 const fresh=value&~(held.get(key)||0);
 if(fresh)newInput(fresh);
 held.set(key,value);
}
function releaseAll(){
 held.clear();queuedKeys=0;gamepadHeld=0;lastPad=0;
}
function directional(e){
 const area=document.querySelector('.dpad').getBoundingClientRect();
 const x=(e.clientX-area.x)/area.width-.5, y=(e.clientY-area.y)/area.height-.5;
 const r=Math.hypot(x,y);
 let dir=0;
 if(r>.11){
   if(x>.36*r)dir|=1;
   if(x<-.36*r)dir|=2;
   if(y>.36*r)dir|=4;
   if(y<-.36*r)dir|=8;
 }
 return dir;
}
function bindPointer(el,getBits){
 const update=e=>{
   const b=getBits(e);
   if(b)press(e.pointerId,b);
   else held.delete(e.pointerId);
 };
 el.addEventListener('pointerdown',e=>{
   if(e.button!==0)return;
   e.preventDefault();
   el.setPointerCapture(e.pointerId);update(e);
 });
 el.addEventListener('pointermove',e=>{if(el.hasPointerCapture(e.pointerId))update(e)});
 for(let k of ['pointerup','pointercancel','lostpointercapture'])el.addEventListener(k,e=>held.delete(e.pointerId));
}
bindPointer(document.querySelector('.dpad'),directional);
touchKeys.filter(b=>!b.closest('.dpad')).forEach(b=>bindPointer(b,()=>Number(b.dataset.bit)));
window.addEventListener('keydown',e=>{
 if(e.altKey||e.metaKey||e.ctrlKey||$('about').open)return;
 if(e.target instanceof HTMLSelectElement||e.target===$('seek')){
   if(e.code.startsWith('Arrow')||e.code==='Enter'||e.code==='Space')return;
 }
 if(e.target instanceof HTMLButtonElement&&e.target.matches(':focus-visible')&&(e.code==='Enter'||e.code==='Space'))return;
 if(e.code==='KeyL'&&(game==='arc'||lit())){
   e.preventDefault();
   if(!e.repeat)press(e.code,96);
   return;
 }
 if(e.code in keys || ['Space','Period','Escape','KeyP','KeyM'].includes(e.code))e.preventDefault();
 if(e.repeat)return;
 if(e.code in keys)press(e.code,keys[e.code]);
 else if(e.code==='Space'||e.code==='KeyP')toggle();
 else if(e.code==='Period')step();
 else if(e.code==='KeyM')toggleSound();
 else if(e.code==='Escape'&&state==='running'&&!document.fullscreenElement)pause();
});
window.addEventListener('keyup',e=>held.delete(e.code));
window.addEventListener('blur',releaseAll);
document.addEventListener('visibilitychange',()=>{
 if(document.hidden){
   releaseAll();
   if(!booting&&state==='running')pause();
 }
});
function activate(id,fn){
 $(id).addEventListener('click',e=>{if(e.detail)$(id).blur();fn(e)});
}
for(let id of ['arc','hangar'])activate(id,()=>{if(game!==id){game=id;boot()}});
choices.hangar.forEach((_,i)=>activate('opt'+i,()=>{
 if(i>=choices[game].length)return;
 if(example||i!==selections[game]){selections[game]=i;boot()}
}));
// Process the same power-on prefix in both tests. Stop *after* the
// selected callback, so the zero-based readout matches the raw CSV.
for(const [id,a,b,frame] of [['lamps','control','off',1500],['shot','tap','pacifist',1710]]){
 activate(id,()=>{
   if(!lit()||booting)return;
   const same=example===a||example===b;
   example=example===a?b:a;
   boot('replay',same?pos:frame+1,false);
 });
}
$('hangarEdition').addEventListener('change',e=>{
 e.target.blur();
 if(!hasLights||game!=='hangar'||e.target.value===hangarEdition)return;
 hangarEdition=e.target.value;
 // The standard cartridge has no lamp chord. Never send it a test
 // recording that would instead open a door or change the sound.
 if(replay&&!example)boot('replay',pos,state==='running');
 else boot();
});
$('edition').addEventListener('change',e=>{
 const selected=e.target.value;
 e.target.blur();
 if(game!=='arc'||(edition===selected && variant==='free'))return;
 const compare=replay && variant==='free';
 edition=selected;
 selections.arc=2;
 // With the same recording, start a fresh emulator and feed it the
 // same input prefix. No state crosses between cartridges.
 if(compare)boot('replay',pos,state==='running');
 else boot();
});
activate('toggle',toggle);
activate('play',()=>replay?takeover():toggle());
activate('watch',()=>replay?toggle():boot('replay'));
activate('step',step);
activate('reset',()=>boot(replay?'replay':state==='ready'?'ready':challenge?'challenge':'live'));
activate('sound',toggleSound);
activate('help',()=>{
 resumeHelp=state==='running';
 if(resumeHelp)pause();
 $('about').showModal();
});
activate('close',()=>$('about').close());
$('about').addEventListener('close',()=>{
 $('help').blur();
 if(resumeHelp&&state==='paused')setState('running');
});
activate('expand',async()=>{
 try{
   if(document.fullscreenElement)await document.exitFullscreen();
   else{
     const tvOnly=matchMedia('(pointer:fine) and (min-width:821px)').matches;
     await (tvOnly?document.querySelector('.monitor'):document.documentElement).requestFullscreen();
   }
 }catch{banner('Fullscreen is unavailable in this browser',2200)}
});
$('expand').hidden=!document.fullscreenEnabled;
$('chapters').addEventListener('change',e=>{
 const value=e.target.value;e.target.blur();
 if(value==='light'||value==='dark'||value==='full'){
   const resume=example&&replay&&value!=='full';
   example=value==='full'?'':value;
   selections.arc=2;
   boot('replay',resume?pos:120,!resume||state==='running');
 }
 else if(value==='challenge')boot('challenge');
 else if(value!=='')boot('replay',Number(value),true);
});
const slider=$('seek');
slider.addEventListener('input',()=>{
 if(!dragging){dragPlay=state!=='paused';dragging=true;mutePending()}
 slider.style.setProperty('--at',100*Number(slider.value)/Number(slider.max)+'%');
 set('time',timecode(+slider.value));
});
slider.addEventListener('change',()=>{
 slider.blur();
 boot('replay',Number(slider.value),dragging?dragPlay:true);
});
slider.addEventListener('pointercancel',()=>{dragging=false;if(!booting)render()});
function download(file,body,type='application/octet-stream'){
 const link=document.createElement('a');
 const url=URL.createObjectURL(new Blob([body],{type}));
 link.href=url;link.download=file;
 document.body.append(link);
 link.click();link.remove();setTimeout(()=>URL.revokeObjectURL(url),30000);
}
activate('rom',()=>download(cart.name+'.nes',decode(cart.rom)));
activate('source',()=>download('Nestopia-player-source.zip',decode(config.source),'application/zip'));
activate('save',()=>{
 const mine=state!=='ready'&&!replay;
 const sequence=mine?history:srcPad;
 const guid=crypto.randomUUID?.()||'xxxxxxxx-xxxx-4xxx-yxxx-xxxxxxxxxxxx'.replace(/[xy]/g,c=>{
   const value=crypto.getRandomValues(new Uint8Array(1))[0]&15;
   return (c==='x'?value:(value&3)|8).toString(16);
 });
 const map=Array.from({length:256},(_,b)=>'|0|'+Array.from('RLDUTSBA',(k,i)=>b&(1<<i)?k:'.').join('')+'|........||\n');
 const header=['version 3','emuVersion 20605','rerecordCount 0','palFlag 0','romFilename '+cart.name,
 'romChecksum base64:'+cart.checksum,'guid '+guid,'fourscore 0','microphone 0','port0 1','port1 1','port2 0',
 'FDS 0','NewPPU 1','binary 0',''].join('\n');
 download(cart.name+'-'+(mine?'My-run':example||variant)+'.fm2',header+Array.from(sequence,b=>map[b]).join(''),'text/plain');
});
logo();boot();requestAnimationFrame(loop);
})();
