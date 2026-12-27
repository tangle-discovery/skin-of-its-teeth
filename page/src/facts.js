// Numbers shown for a tapped part: dimensions straight from design.json, results from the data files, each with its source.
import {fmt} from './util.js';import {samp} from './charts.js';import {matchPart} from './sections.js';
const set={tag:'chosen',from:'design.json'},cmp=f=>({tag:'computed',from:f});
export function facts(p,mach,D,c){const M=mach.M,g=M.g,m=D.design.motor,o=[],id=p.id,a=(k,v,s=set)=>v!=null&&v!==''&&o.push([k,v,s]),mm=(x,d=2)=>fmt(x*1e3,d)+' mm';
  if(id=='stator'){a('Teeth',g.Q);a('Stack length',mm(m.L));a('Steel',m.stat);a('Tooth width',mm(g.bt));a('Air gap',mm(g.g))}
  if(/^coil/.test(id)){a('Coils',g.Q+', in three phases');if(m.turns)a('Turns per coil',m.turns)}
  if(/^mag/.test(id)){a('Poles',2*g.p);a('Grade',m.mg);a('Thickness',mm(g.hm));a('Arrangement',g.mag=='halbach'?'Halbach, with side magnets':g.mag);a('Air gap',mm(g.g))}
  if(id=='rotor'){a('Steel',m.rot);a('Thickness',mm(g.hry))}
  if(p.opt.role||/carrier/.test(id)){const t=M.T[p.opt.gear],S=p.opt.role=='ring'&&t.B&&(id.endsWith('2')||!t.A.zr)?t.B:t.A;
    if(p.opt.role=='sun')a('Teeth',t.zs);if(p.opt.role=='planet'){a('Teeth',t.B?`${t.A.zp} and ${t.B.zp}`:t.A.zp);a('How many',t.n)}if(p.opt.role=='ring')a('Teeth',S.zr);
    if(p.opt.role){a('Module',S.m+' mm');a('Face width',S.b+' mm')}a('Stage ratio',fmt(t.ratio,2)+' to 1',cmp('tooth counts'));
    const y=c?.stress_MPa?.['stage'+(p.opt.gear+1)];if(y&&p.opt.role)a('Highest root stress, '+c.name.toLowerCase(),fmt(Math.max(...y.map(Math.abs)),0)+' MPa',c.src)}
  const T=/^coil/.test(id)?'winding_C':/^mag/.test(id)?'magnet_C':/^(housing|cover)/.test(id)?'housing_C':null;if(T&&c){const y=c.long?.[T]||c[T];if(y)a('Hottest, '+c.name.toLowerCase(),fmt(Math.max(...y),0)+' °C',c.src)}
  if(id=='housing')a('Outside diameter',fmt(2*M.R,1)+' mm');
  const r=matchPart(D.parts,id),pt={tag:'listed',from:'parts.csv'};if(r){a('Material',r.material,pt);a('Made by',r.process,pt);a('Supplier part',r['supplier part'],pt);const w=r.mass_g||r.mass;if(w)a('Mass',w+(r.mass_g?' g':''),{tag:r.mass_tag||'listed',from:'parts.csv'});if(r.count)a('Count',r.count,pt)}
  if(!r&&D.parts)a('Material, process, mass','not listed yet',{tag:'open',from:'parts.csv has no row for this part'});return o}
