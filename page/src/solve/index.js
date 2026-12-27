// The magnetic field of any motor, solved in the visitor's browser. Contract: ../INTERFACE.txt, section solve/.
// The solver runs in a worker made from its own source text, so the page stays one file with no request; where a worker is refused
// it runs on the page's own thread, one rotor position at a time.
import {makeCore} from './core.js';
function glue(core,post,later){let gen=null,id=0,ask=[];
  const tick=my=>{if(!gen||my!=id)return;let r;try{r=gen.next()}catch(e){gen=null;return post({type:'error',id,message:String(e&&e.message||e)})}if(r.done){gen=null;return}post(Object.assign(r.value,{id}));later(()=>tick(my))};
  return m=>{if(m.want){if(m.id==id){ask.unshift(m.want);ask.length=Math.min(ask.length,8)}return}gen=null;id=m.id;if(m.motor){ask=[];gen=core.job(m.motor,m.opts,ask);later(()=>tick(m.id))}}}
/** One row (column index i) of data/atlas.json as a motor. L in metres. */
export function motorFromAtlas(atlas,i,L=.012){const c=atlas.cols,M=atlas.mats,g={Q:c.Q[i],p:c.p[i],outrunner:c.out[i],mag:M.mag[c.mag[i]],alpha:c.alpha[i]};
  for(const k of['Rso','Rsi','g','hm','hry','hsy','bt','bo','ht','ht2'])g[k]=c[k][i]*1e-3;return{g,stat:M.stat[c.stat[i]],rot:M.rot[c.rot[i]],mg:M.mg[c.mg[i]],L}}
/**
 * open(motor,opts) -> Promise<F>, resolved after the first no-load solve; null if cancelled or replaced; rejected if the motor cannot be solved.
 *   opts, all optional: levels (fractions of the peak current NIpk; 0 is always added; F.frames is sorted by level), nf 24, L [m], NIpk [A-turns; default 60 A/mm2 rms
 *   at half copper fill], h 1.4 (mesh), tol 3e-4, TM 80 [°C], direct (true: solve all nf positions; default: one sixth of them, the rest by symmetry), worker (false: this thread).
 * F: keys of data/field.json, xy as [[x,y]] mm, tri as [[a,b,c]], but A[k] = Float32Array in Wb/m. Unsolved entries of A, torque_Nm are null.
 * onframe(F,l,k) for each position that arrives, ondone(F), onerror(message).
 */
export class LiveField{
  constructor(){this.id=0;this.F=null;this.res=null}
  start(own){if(this.send)return;const local=()=>{this.w=null;this.send=glue(makeCore(),u=>this.got(u),f=>setTimeout(f,0))};if(own||typeof Worker=='undefined')return local();
    try{const src=`const c=new MessageChannel();let n=[];c.port1.onmessage=()=>n.shift()();onmessage=((h)=>e=>h(e.data))((${glue})((${makeCore})(),u=>postMessage(u),f=>{n.push(f);c.port2.postMessage(0)}));`,url=URL.createObjectURL(new Blob([src],{type:'text/javascript'})),w=this.w=new Worker(url);
      w.onmessage=e=>this.got(e.data);w.onerror=e=>{e.preventDefault?.();if(this.w!=w)return;w.terminate();local();if(this.job&&!this.F)this.send(this.job)};this.send=m=>w.postMessage(m)}catch(e){local()}}
  open(motor,opts={}){this.cancel();this.start(opts.worker===false);this.job={id:++this.id,motor,opts};this.send(this.job);return new Promise((res,rej)=>{this.res=res;this.rej=rej})}
  got(u){if(u.id!=this.id||!this.job)return;const F=this.F;
    if(u.type=='open'){this.F=u.F;u.F.ms=u.ms;const r=this.res;this.res=null;r(u.F)}
    else if(u.type=='frames'){const f=F.frames[u.l];for(const q of u.frames){f.A[q.k]=q.A;f.torque_Nm[q.k]=q.torque_Nm;f.lam_Wb_per_m[q.k]=q.lam;f.direct[q.k]=q.direct}F.ms=u.ms;for(const q of u.frames)this.onframe?.(F,u.l,q.k)}
    else if(u.type=='done'){this.job=null;this.ondone?.(F)}
    else{this.job=null;if(this.res){this.res=null;this.rej(Error(u.message))}else this.onerror?.(u.message)}}
  want(l,k){if(this.job)this.send({want:[l,k],id:this.id})}
  cancel(){if(this.job)this.send({id:++this.id});this.job=this.F=null;const r=this.res;this.res=null;r&&r(null)}
  dispose(){this.cancel();this.w?.terminate();this.w=this.send=null}}
/** The same thing as one callback: solve(motor,opts,onUpdate) with onUpdate({type:'open'|'frame'|'done'|'error',F,l,k,message}). */
export function createFieldSolver(){const s=new LiveField();return{solve(motor,opts,cb){s.onframe=(F,l,k)=>cb({type:'frame',F,l,k});s.ondone=F=>cb({type:'done',F});s.onerror=message=>cb({type:'error',message});
  return s.open(motor,opts).then(F=>F&&cb({type:'open',F}),e=>cb({type:'error',message:e.message}))},want:(l,k)=>s.want(l,k),cancel:()=>s.cancel()}}
