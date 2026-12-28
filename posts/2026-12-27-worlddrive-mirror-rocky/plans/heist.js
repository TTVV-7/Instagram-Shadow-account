const { chromium } = require('playwright'); const fs=require('fs');
(async()=>{const b=await chromium.launch({args:['--use-angle=swiftshader','--enable-unsafe-swiftshader']});
const p=await (await b.newContext({viewport:{width:405,height:720},deviceScaleFactor:8/3,hasTouch:true,isMobile:true})).newPage();
p.on('pageerror',e=>console.log('ERR',e.message));
await p.goto('http://localhost:5199/heist/highway/index.html');
await p.waitForFunction(()=>window.highway,null,{timeout:60000});
const info=await p.evaluate(async()=>{const {JOBS}=await import('/@fs/home/user/Neptune-digital-twin/src/drive-app/heist/highway/jobs.js');window.robotOf=(await import('/@fs/home/user/Neptune-digital-twin/scripts/highway-robot.mjs')).drive;const h=window.highway;h.byHand();const job=JOBS[7].id;h.give({done:Object.fromEntries(JOBS.map(j=>[j.id,99])),at:job,cash:5000,ups:{engine:3,armour:3,tyres:2,nitro:2,rocket:1,oil:1}});h.frame(1/30);h.begin();h.drive(window.robotOf(h.run));
 const to=h.run.job.long*0.45; while(h.run.you.y<to && !h.run.state.over) h.skip(1/80); return {job,over:h.run.state.over,cops:h.run.cops.length}});
console.log(JSON.stringify(info));
const dir='f/heist/clip-0';fs.mkdirSync(dir,{recursive:true});
for(let i=0;i<150;i++){await p.evaluate(()=>window.highway.frame(1/30));await p.screenshot({path:`${dir}/${String(i).padStart(5,'0')}.jpg`,quality:92})}
console.log(await p.evaluate(()=>JSON.stringify({hp:window.highway.run.state.hp,over:window.highway.run.state.over,cops:window.highway.run.cops.length})));
fs.writeFileSync('f/heist/montage.json',JSON.stringify({fps:30,size:[540,960],clips:[{spot:'city',place:'Highway Heist',frames:150,credit:''}]}));await b.close()})();
