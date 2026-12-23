// node cap.js <shot> <out> ; SCOUT=n every nth frame at DPR 1
const {chromium}=require('playwright');const fs=require('fs');
const [,,name,out]=process.argv;const SC=+(process.env.SCOUT||0),FPS=30;
const shot=require('./shots.js')[name];const log=(...a)=>console.log(new Date().toISOString().slice(14,19),name,...a);
const lerp=(k,t)=>{let a=k[0];for(const b of k){if(b[0]>t){let s=(t-a[0])/(b[0]-a[0]);s=b.e==='lin'?s:s*s*(3-2*s);return a.slice(1).map((v,i)=>v+(b[i+1]-v)*s)}a=b}return a.slice(1)};
// smooth through keys (Catmull-Rom)
const path=(k,t)=>{if(t<=k[0][0])return k[0].slice(1);if(t>=k.at(-1)[0])return k.at(-1).slice(1);let i=0;while(k[i+1][0]<t)i++;const p1=k[i],p2=k[i+1],p0=k[i-1]||p1,p3=k[i+2]||p2,h=p2[0]-p1[0],s=(t-p1[0])/h;
 return p1.slice(1).map((_,q)=>{q++;const m1=k[i-1]?(p2[q]-p0[q])/(p2[0]-p0[0]):(p2[q]-p1[q])/h,m2=k[i+2]?(p3[q]-p1[q])/(p3[0]-p1[0]):(p2[q]-p1[q])/h*.3;const s2=s*s,s3=s2*s;return (2*s3-3*s2+1)*p1[q]+(s3-2*s2+s)*h*m1+(-2*s3+3*s2)*p2[q]+(s3-s2)*h*m2})};
(async()=>{const b=await chromium.launch({args:['--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist']});
const p=await b.newPage({viewport:{width:540,height:960},deviceScaleFactor:SC?1:2});
p.on('pageerror',e=>log('ERR',e.message));
await p.addInitScript(()=>{const R=requestAnimationFrame.bind(window),N=performance.now.bind(performance);let m=false,T=0,q=[];performance.now=()=>m?T:N();
 window.requestAnimationFrame=c=>{if(!m)return R(t=>m?q.push(c):c(t));q.push(c);return q.length};
 window.__cap={start(){if(!m){T=N();m=true}},step(dt){T+=dt*1000;const c=q;q=[];for(const f of c)f(T);return c.length}}});
await p.goto(`http://127.0.0.1:5201/build/app/index.html?at=49.184473,-122.843254&place=Whalley+Boulevard%2C+Surrey&map=own`);
await p.waitForFunction(()=>window.twin?.utilities!==undefined&&window.twin?.tiles?.root&&window.twin.layout,null,{timeout:120000,polling:500});
await p.addStyleTag({content:`body>*:not(#app):not(#attribution):not(#utilities){visibility:hidden!important}#attribution{position:fixed!important;left:0!important;right:0!important;bottom:0!important;width:auto!important;max-width:none!important;border-radius:0!important;padding:3px 8px!important;font-size:8.5px!important;text-align:center;background:rgba(10,14,18,.55)!important}#attribution *{display:inline!important}#attribution #attribution-hybrid{display:none!important}
#utilities{visibility:hidden}${shot.css||''}`});
await p.evaluate(()=>{const T=twin;window.__pose=([e,n,u,h,pi])=>{T.controls.setMode('fly');T.controls.setPose(new T.camera.position.constructor(-e,u,n),h,pi)}});
if(shot.setup)await p.evaluate(shot.setup);
const warm=async()=>{const pts=[0,.33,.66,1].map(f=>path(shot.cam,f*shot.seconds));for(const q of pts){await p.evaluate(q=>__pose(q),q);await p.waitForTimeout(1800);await p.waitForFunction(()=>twin.tiles.loadProgress>=1,null,{timeout:60000,polling:300}).catch(()=>log('slow'))}
 await p.evaluate(q=>__pose(q),pts[0]);await p.waitForTimeout(3000);await p.waitForFunction(()=>twin.tiles.loadProgress>=1,null,{timeout:60000,polling:300}).catch(()=>log('slow'))};
await warm();if(shot.ready)await p.evaluate(shot.ready);await p.waitForTimeout(800);
await p.evaluate(()=>__cap.start());await p.waitForTimeout(300);
const dir=`${out}/${name}/clip-0`;fs.rmSync(dir,{recursive:true,force:true});fs.mkdirSync(dir,{recursive:true});
const n=Math.round(shot.seconds*FPS),done=new Set();log('go',n);const t0=Date.now();
for(let f=0;f<n;f++){const t=f/FPS;for(const [i,c] of (shot.clicks||[]).entries())if(t>=c.t&&!done.has(i)){done.add(i);const r=await p.evaluate(c.at);await p.evaluate(({x,y})=>{const h=twin.utilities.under(x,y);twin.utilities.pick(h);window.__click={x,y};return !!h},r);log('click',JSON.stringify(r),await p.evaluate(()=>document.querySelector('.utility-info').innerText.replace(/\n/g,' ')))}
 if(shot.each){const r=await p.evaluate(`(${shot.each})(${t})`);if(r&&shot.settle){for(let k=0;k<(f<2?14:4);k++){await p.evaluate(()=>__cap.step(.3));await p.waitForTimeout(shot.settle/4)}}}
 if(t<(shot.from||0)-1e-6)continue;
 if(SC&&f%SC){if(f%SC!==SC-1)continue;}
 await p.evaluate(([q,dt])=>{__pose(q);__cap.step(dt)},[path(shot.cam,t),SC?.3:1/FPS]);
 if(!SC||f%SC===0)await p.screenshot({path:`${dir}/${String(f).padStart(4,'0')}.jpg`,type:'jpeg',quality:93});
 if(!SC&&f%30===29)log(f+1,((Date.now()-t0)/(f+1)/1000).toFixed(2)+'s/f')}
fs.writeFileSync(`${out}/${name}/montage.json`,JSON.stringify({clips:[{place:''}]}));log('done');await b.close()})().catch(e=>{log(e);process.exit(1)});
