const OPEN="document.querySelector('.utilities-toggle').click();";
const HOOK=[[0,-1.2,-64,2.6,1,0],[1.0,-1,-55,3.4,0,-3],[2.0,-.6,-46,9,0,-16],[3.0,0,-41,15,0,-29],[4.3,.3,-31,13,0,-33],[5.6,.6,-18,9,1,-34],[7,.8,-4,7,1,-31]];
const PIT="T.models.load({kind:'excavation',params:{width:14,length:9,depth:DD,slope:0,support:'none'},east:0,north:0,up:null,heading:0}).then(e=>window.__pit=e);";
const P=(id,file,e,n,h)=>({id,e,n,h});
const ITEMS=[['excavator-20t',2.2,-11.5,0,0.25],...[-3,-2,-1,0,1].map((k,i)=>['fence-panel',-8.6,k*3.05+1.5,90,.95+i*.05]),...[-2,-1,0,1,2].map((k,i)=>['fence-panel',k*3.05,7,0,1.15+i*.05]),...[1,0,-1,-2,-3].map((k,i)=>['fence-panel',8.6,k*3.05+1.5,90,1.4+i*.05]),
 ['worker-standing',-3.6,-6.4,20,2.2],['worker-walking',-5.8,-8.5,60,2.35],['worker-standing',6.2,-6.2,-30,2.5],['flagger',-2,-19,180,2.65],['traffic-cone',-6,-16,0,2.3],['traffic-cone',-5,-18.5,0,2.4],['traffic-cone',-3.8,-21,0,2.5],['traffic-cone',6.4,-17,0,2.45],['traffic-cone',5.6,-20,0,2.55]];
const LOAD=`(async()=>{const T=twin;${OPEN}${PIT.replace('DD','4.2')}const lib=await (await fetch('library/library.json')).json();window.__items=[];
await T.layout.replace({version:2,items:[{kind:'excavation',params:{width:14,length:9,depth:4.2,slope:0,support:'none'},east:0,north:0,up:null,heading:0},...${JSON.stringify(ITEMS)}.map(([library,east,north,heading])=>({library,east,north,heading,up:null}))]});
await new Promise(r=>setTimeout(r,2500));window.__ents=T.models.entries.filter(e=>e.library&&e.kind!=='excavation');window.__when=${JSON.stringify(ITEMS)};})()`;
const DROP=`t=>{if(!window.__base)window.__base=__ents.map(e=>({y:e.pivot.position.y,w:(__when.find(i=>i[0]===e.library&&Math.hypot(-e.pivot.position.x-i[1],e.pivot.position.z-i[2])<.6)||[,,,,0])[4]}));__ents.forEach((e,k)=>{const b=__base[k],s=(t-b.w)/.38;e.pivot.visible=s>0;const u=Math.min(1,Math.max(0,s));e.pivot.position.y=b.y+(1-u*u)*7+(s>1&&s<1.5?Math.sin((s-1)*2*Math.PI)*.12:0);e.pivot.updateMatrixWorld(true)})}`;
const proj=(sys,z)=>`(()=>{const T=twin;let best=null;const V=T.camera.position.constructor;T.camera.updateMatrixWorld(true);for(let x=5;x<500;x+=3){const h=T.utilities.under(x,${z});if(h&&h.item.system==='${sys}')best=best||[],best.push(x)}return {x:best?best[best.length>>1]:270,y:${z}}})()`;
module.exports={
 solid:{seconds:3.2,cam:HOOK},
 xrayA:{from:1.2,seconds:2.2,cam:HOOK,setup:`(()=>{const T=twin;${OPEN}T.seeBelow.toggle()})()`},
 xray:{from:2.2,seconds:6.9,cam:HOOK,setup:`(()=>{const T=twin;${OPEN}T.seeBelow.toggle()})()`},
 net:{seconds:2.7,cam:[[0,6,-34,58,-8,-76],[2.7,0,-14,44,16,-68]],setup:`(()=>{const T=twin;${OPEN}T.seeBelow.toggle()})()`},
 click:{seconds:4.5,cam:[[0,1.5,-13,6.5,2,-38],[4.5,1.9,-9,5.6,4,-40]],setup:`(()=>{const T=twin;${OPEN}T.seeBelow.toggle()})()`,
  css:`#utilities{position:fixed!important;left:50%!important;top:490px!important;bottom:auto!important;width:236px!important;max-height:none!important;transform:translateX(-50%) scale(1.75);transform-origin:top center;overflow:hidden!important;padding:10px 14px!important;visibility:hidden}#utilities.up{visibility:visible!important}#utilities dl>:nth-child(n+9),#utilities header,#utilities .utility-rows,#utilities .utility-below,#utilities .utility-warning{display:none!important}#dot{visibility:visible!important;position:fixed;width:34px;height:34px;margin:-17px;border-radius:50%;border:3px solid #fff;background:rgba(255,255,255,.35);z-index:99;box-shadow:0 0 12px #0008}`,
  clicks:[{t:.5,at:proj('water',420)},{t:2.5,at:proj('sanitary',300)}],
  each:`t=>{let d=document.getElementById('dot');if(!d){d=document.createElement('div');d.id='dot';document.body.append(d)}const c=window.__click;if(c){document.querySelector('#utilities').classList.add('up');d.style.left=c.x+'px';d.style.top=c.y+'px';}const a=t<2.5?t-.5:t-2.5;d.style.display=a>=0&&a<.6?'block':'none';d.style.transform='scale('+(1+a*1.6)+')';d.style.opacity=1-a/.6}`},
 dig:{seconds:2.7,settle:900,cam:[[0,-1,-19,12,1,-36],[1.4,-2.5,-15.5,9.5,8,-36],[2.7,-5,-11.5,6,24,-35]],setup:`(()=>{const T=twin;${OPEN}${PIT.replace('DD','0.3')}})()`,
  each:`t=>{const d=Math.min(4.2,.3+3.9*Math.min(1,Math.max(0,(t-.1)/1.25)));if(Math.abs(d-(window.__d||0))>.02){window.__d=d;twin.models.setParams(__pit,{depth:Math.round(d*100)/100});return 1}}`},
 crew:{seconds:3.4,cam:[[0,-11.5,-28,11,28,-25],[3.4,-16,-25,12.5,41,-28]],setup:LOAD,each:DROP},
 rise:{seconds:1.8,cam:[[0,-13,-27,14,30,-32],[1.8,-15,-33,40,22,-52]],setup:LOAD},
};
