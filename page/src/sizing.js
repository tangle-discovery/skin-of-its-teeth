// analysis/search/system.py `combine`, repeated in the browser: give every solved cross-section the stack length the torque needs, with each gear set, then mass, heat, length, cost.
// Same algebra, same inputs (atlas.json `model`, `cols`, `gears`); page/test/sizing.test.mjs compares it with the file's `check` rows and with a fresh python run.
const S2=Math.SQRT2,PI=Math.PI,BR=(1-.0011*80)/(1-.0011*60); // magnet remanence at 100 C over 80 C, analysis/em/motor.py Temp.Br
const SCORE={W:3,usd:.7}; // the team's one score: grams + 3 g per watt of duty heat + 0.7 g per dollar (analysis/search/freeze.py). model.score overrides it
export const WHY=['works','magnets lose strength','does not fit the space'];
export const MASS_NOTE='estimated from a model calibrated on one full CAD';
const interp=(x,a0,a1,a2,a3,t1,t2,t3)=>x<=a1?t1*x/a1:x<=a2?t1+(t2-t1)*(x-a1)/(a2-a1):x<=a3?t2+(t3-t2)*(x-a2)/(a3-a2):t3;

export class Sizing{
  constructor(data){const c=this.c=data.cols,m=this.m=data.model;this.d=data;this.n=c.id.length;this.G=data.gears;
    this.k3d=m.k3d??.55;this.Lmax=m.Lmax??30;this.len=m.len_mm??70;this.Tout=m.Tout;this.base=data.torque??140;this.derate=this.base/m.Tout;   // the solver is asked for Tout so that 140 survives the worst blind torque miss
    const n=this.n,F=()=>new Float64Array(n);this.nJ=m.Jpk.length;this.t=m.Jpk.map(F);this.bore=F();this.s=F();this.m0=F();this.kc=F();this.demag=new Uint8Array(n);this.margin=new Float32Array(n);   // tesla between the weakest spot of the magnets and the point of no return, 0.03 T kept in hand
   
    for(let i=0;i<n;i++){m.Jpk.forEach((J,j)=>{this.t[j][i]=this.perMm(i,J)});this.bore[i]=(c.out[i]?c.Rso[i]:c.Rsi[i]-c.g[i]-c.hm[i]-c.hry[i])-1;
      const a=c.fe8[i]+c.cu8[i]+c.mag8[i]+c.yoke8[i],b=c.fe16[i]+c.cu16[i]+c.mag16[i]+c.yoke16[i];this.s[i]=(b-a)/8;this.m0[i]=a-8*this.s[i];
      this.kc[i]=c.T1[i]/c.NI1[i]*1e-3;this.margin[i]=c.Bmin[i]*BR-c.knee100[i];this.demag[i]=c.Bmin[i]*BR>c.knee100[i]?0:1}
    {const C=m.COST,M=data.mats;this.wW=m.score?.W??SCORE.W;this.wC=m.score?.usd??SCORE.usd;this.c0=F();this.c1=F();this.cost=new Float32Array(n);
      for(let i=0;i<n;i++){const hb=M.mag[c.mag[i]]=='halbach';this.c1[i]=(c.fe8[i]*C[M.stat[c.stat[i]]]*1.8+c.mag8[i]*C.mag[M.mg[c.mg[i]]]*(hb?1.35:1)+c.yoke8[i]*(M.rot[c.rot[i]]=='CoFe'?C.CoFe:C.steel))/8e3;this.c0[i]=c.cu16[i]/1e3*C.cu+.12*c.Q[i]+.1*c.p[i]*(hb?2:1)+18}}
    this.two=data.gears.map(g=>g.arch.startsWith('two-stage'));this.live=[];data.gears.forEach((g,k)=>{if(g.ratio>0)this.live.push(k)});this.short=this.live;
    this.rho=m.rho20*(1+m.ACU*(m.Tw-20));this.hs0=m.plates_g+m.brg_g+m.elec_g+m.screws_g+m.rotor_etc_g;
    this.gear=new Int16Array(n);this.J=new Uint8Array(n);this.L=new Float32Array(n);this.mass=new Float32Array(n);this.heat=new Float32Array(n);this.tot=new Float32Array(n);this.why=new Uint8Array(n)}
  /** motor torque per millimetre of stack at current density J [A/mm2], N·m, straight between the solved points */
  perMm(i,J){const c=this.c,ni=J*c.As[i]*this.m.FF*S2;return interp(ni,0,c.NI1[i],c.NI2[i],c.NI3[i],c.T1[i],c.T2[i],c.T3[i])*1e-3}
  /** one motor, gear and current density. T = torque the solver must reach at the knee */
  one(i,k,j,T,o){const g=this.G[k],c=this.c,m=this.m,t=this.t[j][i],Tm=T/(g.ratio*g.eff),e=L=>1-this.k3d/Math.max(L,3);let L=Tm/t;for(let q=0;q<3;q++)L=Tm/(t*e(L));
    const ax=g.s1_R>0&&g.s1_R<this.bore[i]?g.axial_beside:g.axial,tot=L+2*c.aend[i]+1+ax+5,mot=(this.m0[i]+this.s[i]*L)*m.motor_extra;
    const M=mot+g.mass_g*m.gear_extra+m.shell_g_mm*tot+this.hs0+(c.out[i]?10:0);
    const ni=m.Trms/(g.ratio*g.eff)/(this.kc[i]*e(L)*L),pc=c.Q[i]*ni*ni/2*this.rho*2*(L+c.lend[i])*1e-3/(c.As[i]*1e-6*m.FF),fe=m.wrms*g.ratio*c.p[i]/(2*PI)/1000;
    o.L=L;o.mass=M;o.motor=mot;o.heat=pc+c.pfe[i]*L*1e-3*fe*Math.sqrt(fe);o.tot=tot;o.Tm=Tm;o.cost=this.c0[i]+this.c1[i]*L+g.mass_g*.06;return o}
  /** millimetres by which a try misses the limits */
  miss(o,len=this.len){return Math.max(0,o.L-this.Lmax)+Math.max(0,o.tot-len)+3*Math.max(0,5-o.L)}
  fits(o,len=this.len){return o.L>=5&&o.L<=this.Lmax&&o.tot<=len}
  /** best actuator for motors a..b-1 at `knee` N·m; a motor that cannot do it keeps the try that misses by least and says why */
  run(knee,len=this.len,a=0,b=this.n,gears=this.short){const T=knee/this.derate,o={};
    for(let i=a;i<b;i++){let s0=1/0,s1=1/0,k0=-1,k1=-1;
      for(const k of gears)for(let j=0;j<this.nJ;j++){this.one(i,k,j,T,o);const s=o.mass+this.wW*o.heat+this.wC*o.cost;if(!(s===s))continue;const v=s+1e5*this.miss(o,len);if(v<s1){s1=v;k1=k*8+j}if(s<s0&&this.fits(o,len)){s0=s;k0=k*8+j}}
      const k=k0>=0?k0:k1;this.gear[i]=k>>3;this.J[i]=k&7;this.one(i,k>>3,k&7,T,o);this.L[i]=o.L;this.mass[i]=o.mass;this.heat[i]=o.heat;this.cost[i]=o.cost;this.tot[i]=o.tot;this.why[i]=this.demag[i]?1:k0>=0?0:2}}
  /** numbers again for choices already made (the packed start) */
  recall(knee,why){const T=knee/this.derate,o={};for(let i=0;i<this.n;i++){this.one(i,this.gear[i],this.J[i],T,o);this.L[i]=o.L;this.mass[i]=o.mass;this.heat[i]=o.heat;this.cost[i]=o.cost;this.tot[i]=o.tot;this.why[i]=why[i]}}
  /** three gear sets per motor, its best at a low, a middle and a high torque: enough to follow a dragging hand */
  own(a,b,knees){this.near??=new Int16Array(this.n*knees.length).fill(-1);const q=this.near,m=knees.length;for(let i=a;i<b;i++)for(let k=0;k<m;k++){this.run(knees[k],this.len,i,i+1);q[i*m+k]=this.gear[i]}this.nn=m}
  /** the family the build is chosen from, as analysis/search/system.py chosen_family(): can be made, inner rotor, two-stage gear, J <= 60 A/mm2 */
  chosen(i){return!this.why[i]&&!!this.c.makeable[i]&&!this.c.out[i]&&this.two[this.gear[i]]&&this.m.Jpk[this.J[i]]<=60}
  /** a motor whose best gear is of another type, tried again with two-stage gears only; score, or Infinity */
  retry(i,knee){const T=knee/this.derate,o={};let b=1/0,q=null;for(const k of this.short)if(this.two[k])for(let j=0;j<this.nJ;j++){if(this.m.Jpk[j]>60)continue;this.one(i,k,j,T,o);const s=o.mass+this.wW*o.heat+this.wC*o.cost;if(s<b&&this.fits(o)){b=s;q=[k,j]}}return{s:b,q}}
  quick(knee,len,a,b){const m=this.nn;for(let i=a;i<b;i++)this.run(knee,len,i,i+1,this.near.subarray(i*m,i*m+m))}
  /** gear sets that win for at least one motor over the whole torque range: enough for dragging; run() with every set follows when the hand rests */
  shortlist(knees,step=7){const u=new Set(),k=this.live;for(const q of knees)for(let i=0;i<this.n;i+=step){this.run(q,this.len,i,i+1,k);u.add(this.gear[i])}this.short=[...u];return this.short}
  /** current density [A/mm2] this section would need if its stack were squeezed to the longest that fits. null above 70, where nothing was solved */
  squeeze(i,knee,len=this.len){const g=this.G[this.gear[i]],c=this.c,ax=g.s1_R>0&&g.s1_R<this.bore[i]?g.axial_beside:g.axial,L=Math.min(this.Lmax,len-2*c.aend[i]-6-ax);if(L<3)return{L,J:null};
    const t=knee/this.derate/(g.ratio*g.eff)/(L*(1-this.k3d/L)),J3=c.NI3[i]/(c.As[i]*this.m.FF*S2);if(t>this.perMm(i,J3))return{L,J:null};let a=0,b=J3;for(let q=0;q<30;q++){const x=(a+b)/2;this.perMm(i,x)<t?a=x:b=x}return{L,J:b}}
}
/** everything about one actuator, for notes and for the check */
export function evaluate(S,i,{gear=S.gear[i],j=S.J[i],knee=S.base}={}){const o=S.one(i,gear,j,knee/S.derate,{}),c=S.c,m=S.m,g=S.G[gear],L=o.L,cost=o.cost,js=(c.J16[i]-c.J8[i])/8;
  return{id:c.id[i],gear,Jpk:m.Jpk[j],L_mm:L,mass_g:o.mass,motor_g:o.motor,heat_W:o.heat,length_mm:o.tot,cost,Jrefl:((js*L+c.J8[i]-8*js)+g.J_gmm2)*1e-9*g.ratio**2,Tmotor_Nm:o.Tm,torque_Nm:knee,ratio:g.ratio,made:!!c.makeable[i],works:!S.demag[i]&&S.fits(o),note:MASS_NOTE}}

const num=s=>String(s??'').split('/').map(x=>parseFloat(x)).filter(isFinite);
/** gear row -> stages as design.json has them */
export function stagesOf(g){const m=num(g.module),b=num(g.face),n=num(g.planets),A=num(g.centre_mm),xs=num(g.x_sun),xp=num(g.x_planet),xr=num(g.x_ring),pin=num(g.pin_mm),nd=num(g.needle_mm),z=(s,k)=>num((s.match(new RegExp(k+'([\\d/]+)'))||[])[1]),at=(a,i)=>a[Math.min(i,a.length-1)];
  const more=i=>{const o={};for(const[k,a]of[['centre_mm',A],['a_mm',A],['x_sun',xs],['xs',xs],['x_planet',xp],['xp',xp],['x_ring',xr],['xr',xr],['pin_mm',pin],['needle_mm',nd]])if(a.length)o[k]=at(a,i);return o};
  if(g.arch.startsWith('two-stage'))return g.teeth.split(' / ').map((t,i)=>({zs:z(t,'s')[0],zp:z(t,'p')[0],zr:z(t,'r')[0],n:at(n,i),m_mm:at(m,i),b_mm:at(b,i),...more(i)}));
  const t=g.teeth,s=z(t,'s')[0],p=z(t,'p'),r=z(t,'r'),two={n:n[0],m1_mm:m[0],m2_mm:at(m,1),b1_mm:b[0],b2_mm:at(b,1),...more(0),...(xp.length>1?{x_planet1:xp[0],x_planet2:xp[1]}:{})};
  if(g.arch.startsWith('stepped'))return[{zs:s,zp1:p[0],zp2:p[1],zr2:r[0],...two}];if(g.arch.startsWith('Wolfrom'))return[{zs:s,zp1:p[0],zr1:r[0],zp2:p[1],zr2:r[1],...two}];
  return[{zs:s,zp:p[0],zr:r[0],n:n[0],m_mm:m[0],b_mm:b[0],...more(0)}]}
const TYPE=a=>a.startsWith('two-stage')?'two_stage_planetary':a.startsWith('stepped')?'stepped_planetary':a.startsWith('Wolfrom')?'wolfrom':'planetary';
/** a motor and its gear as an object shaped like design.json, so the page can build it */
export function designOf(S,i,{knee=S.base,gear,j}={}){const c=S.c,mats=S.d.mats,e=evaluate(S,i,{knee,...(gear==null?{}:{gear}),...(j==null?{}:{j})}),g=S.G[e.gear],mm=k=>c[k][i]/1e3,OD=2*(c.out[i]?c.Rsi[i]+c.g[i]+c.hm[i]+c.hry[i]:c.Rso[i]);
  return{version:c.id[i],motor:{design_id:c.id[i],g:{Q:c.Q[i],p:c.p[i],outrunner:c.out[i],mag:mats.mag[c.mag[i]],alpha:c.alpha[i],...Object.fromEntries(['g','hm','Rsi','hry','bt','hsy','Rso','bo','ht','ht2'].map(k=>[k,mm(k)]))},stat:mats.stat[c.stat[i]],rot:mats.rot[c.rot[i]],mg:mats.mg[c.mg[i]],L:e.L_mm/1e3,fill:S.m.FF},
    gear:{type:TYPE(g.arch),ratio:g.ratio,stages:stagesOf(g),pareto_row:{architecture:g.arch,teeth:g.teeth,module_mm:g.module,face_mm:g.face,planets:g.planets,ratio:g.ratio,mass_g:g.mass_g,axial_mm:g.axial,axial_beside_motor_mm:g.axial_beside,eff_fwd:g.eff,inertia_input_gmm2:g.J_gmm2,backlash_mean_arcmin:g.backlash,centre_mm:g.centre_mm,x_sun:g.x_sun,x_planet:g.x_planet,x_ring:g.x_ring,pin_mm:g.pin_mm,needle_mm:g.needle_mm,stage1_OD_mm:2*g.s1_R||''}},
    envelope_mm:{d:Math.round(Math.max(80,OD+3)),l:Math.round(e.length_mm*10)/10},layout:c.out[i]?'outrunner':'inrunner'+(g.s1_R>0&&g.s1_R<S.bore[i]?'_nested':''),est:e,src:{tag:'computed',from:'analysis/search: 2D field solve of this section, sized by the algebra of system.py; mass '+MASS_NOTE}}}
