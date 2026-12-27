// Build step for the sheet: quantise the columns and work out the first arrangement at 140 N·m ahead of time, with the page's own code, so a phone has nothing to settle before it can draw.
//   import {pack} from './src/atlas-pack.js';  D.atlas=pack(D.atlas)
// Every motor is kept. Dimensions keep 1 micrometre, torque and mass 0.1 (as make_data.py wrote them), so the page's sizing still passes page/test/sizing.test.mjs.
import {Sizing} from './sizing.js';import {Lay,Scale,RANK} from './atlas-lay.js';
/** torque: what the joint asks for, design.json spec.torque_Nm */
export function pack(d,log=()=>{},torque=d.torque??140){d={...d,torque};
  // minutes of work that depend on nothing but the motors and this code: keep the answer
  const fs=globalThis.process?.getBuiltinModule?.('fs'),here=f=>new URL(f,import.meta.url),h=globalThis.process?.getBuiltinModule?.('crypto')?.createHash('sha1');let memo=null;if(fs&&h){h.update(JSON.stringify(d));for(const f of['sizing.js','atlas-lay.js','atlas-pack.js'])h.update(fs.readFileSync(here(f)));memo=here(`../../scratch/page/pack-${h.digest('hex').slice(0,12)}.json`);if(fs.existsSync(memo)){log('sheet already packed');return{...d,start:JSON.parse(fs.readFileSync(memo))}}}
  const t=Date.now(),S=new Sizing(d),n=S.n,C=d.cols;S.run(torque,S.len,0,n,S.live);const gear=Array.from(S.gear),J=Array.from(S.J),why=Array.from(S.why),keep=[S.mass.slice(),S.heat.slice()];
  const short=new Set(gear),near=[.64,1,1.43].map(k=>k*torque).map(q=>{if(q==torque)return gear;S.run(q,S.len,0,n,S.live);S.gear.forEach(g=>short.add(g));return Array.from(S.gear)});
  const start={n,id0:C.id[0],id1:C.id[n-1],unit:2,gear,J,why,near,short:[...short]},at=q=>Array.from(q);
  for(const[k,aspect]of[['wide',1.67],['tall',.52]]){const L=new Lay(C);L.paper(aspect,k=='tall');const x=new Scale(at(keep[1]),L.w,RANK.heat),y=new Scale(at(S.margin),L.h,RANK.margin);
    for(let i=0;i<n;i++){L.tx[i]=x.at(keep[1][i]);L.ty[i]=y.at(S.margin[i]);L.wet[i]=S.demag[i]}L.settle(y.at(0));for(let r=0;r<12&&L.overlap(-2).pairs;r++){L.pressure(2,.3);L.relax(0,120)}start[k]={aspect,shore:Array.from(L.shore.y,Math.round),x:Array.from(L.X,v=>Math.round(v/2)),y:Array.from(L.Y,v=>Math.round(v/2))};log(k,n<15000?L.overlap():'')}
  log('sheet packed in',Date.now()-t,'ms');try{fs?.writeFileSync(memo,JSON.stringify(start))}catch{}return{...d,start}}
