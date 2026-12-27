// Turns any design (design.json, or a motor of the atlas with its gear set) into a machine: where each part sits, its solid shape, how it moves.  Millimetres; axis = z; output side = +z.
import * as THREE from 'three';
import {extrude,lathe,tube,sphere,ringLoft,circle,at,rot,gear,dedupe,geo,Buf} from './geom.js';
import {part} from './draw.js';
const {PI,cos,sin,asin,min,max,round,abs,tan,hypot}=Math,TAU=2*PI,mm=x=>x*1e3;
export const C={steel:'gear',dark:'steel',alu:'alu',alu2:'alu',cu:['copper','cuB','cuC'],N:'magN',S:'magS',side:['magX'],bronze:'planet',pcb:'pcb',ball:'brg',ring:'gear',race:'brg'};

/** Normalise the gear train. Each stage becomes {kind, zs, n, sets:[{zp,zr?,m,b,x..}], ratio}.
 *  kinds: simple (sun, planet, fixed ring, carrier out), stepped (sun on planet A, fixed ring on planet B, carrier out),
 *  wolfrom (sun and fixed ring on planet A, output ring on planet B). */
export function train(d){return d.gear.stages.map((s,i)=>{const row=d.gear.pareto_row||{},pr=k=>{const v=row[k];if(v==null)return null;const q=String(v).split('/');const n=parseFloat(q[Math.min(i,q.length-1)]);return isFinite(n)?n:null};const g=(a,...k)=>{for(const q of k)if(s[q]!=null)return s[q];return a};
  const two=s.zp2!=null,kind=!two?'simple':s.zr1!=null?'wolfrom':'stepped';
  const m1=g(1,'m1_mm','m1','m_mm','m'),m2=g(m1,'m2_mm','m2'),b1=g(6,'b1_mm','b1','b_mm','b'),b2=g(b1,'b2_mm','b2'),zp1=g(0,'zp1','zp'),zp2=g(null,'zp2');
  const A={zp:zp1,m:m1,b:b1,zr:kind=='simple'?g(s.zs+2*zp1,'zr'):kind=='wolfrom'?s.zr1:null},B=two?{zp:zp2,m:m2,b:b2,zr:g(0,'zr2','zr')}:null;
  const a=g(pr('centre_mm')??m1*(s.zs+zp1)/2,'a_mm','a');
  const ratio=kind=='simple'?1+A.zr/s.zs:kind=='stepped'?1+B.zr*zp1/(s.zs*zp2):(1+A.zr/s.zs)/(1-A.zr*zp2/(zp1*B.zr));
  return{i,kind,zs:s.zs,n:s.n,A,B,a,ratio,raw:s,pin:g(pr('pin_mm'),'pin_mm'),needle:g(pr('needle_mm'),'needle_mm'),od:g(i==0?pr('stage1_OD_mm'):pr('ring_OD_mm'),'ring_OD_mm'),x:{s:g(pr('x_sun')??0,'xs','x_sun'),p:g(pr('x_planet')??0,'xp1','xp','x_planet'),r:g(pr('x_ring')??0,'xr1','xr','x_ring'),p2:g(0,'xp2'),r2:g(0,'xr2')}}})}

export function layout(d){const g=d.motor.g,o=!!g.outrunner,s=o?-1:1,L=mm(d.motor.L),T=train(d),R=d.envelope_mm.d/2;
  const Rs=mm(g.Rsi),Rm=Rs-s*mm(g.g),Rmb=Rm-s*mm(g.hm),Rrb=Rmb-s*mm(g.hry),Rso=mm(g.Rso),ry=Rso-s*mm(g.hsy),rt=Rs+s*mm(g.ht+g.ht2);
  const As=abs(ry*ry-rt*rt)/2*TAU/g.Q-abs(ry-rt)*mm(g.bt),w=As/2/abs(ry-rt),end=w+1;   // same coil model as analysis/em/motor.py
  const ringR=t=>{if(t.od)return t.od/2;const S=t.B&&t.B.zr?t.B:t.A;return S.m*S.zr/2+S.m*1.25+max(1.2,1.4*S.m)};
  const motorR=o?Rrb:Rso,bore=o?Rso:Rrb;                         // free radius inside the motor
  const nested=T.length>1&&ringR(T[0])<=bore-.8;
  // axial stack-up. Gaps, covers and bearing are drawn at nominal size, then scaled together so the length equals the envelope in design.json
  const lay=k=>{const cover=2.2*min(1,k),enc=4.6*k;let z=cover+enc;const mz0=z+end+1.8*k,mz1=mz0+L,mid=(mz0+mz1)/2;z=mz1+end+.6*k;const plate=[z,z+2.4*min(1,k)];z=plate[1];const st=[];
    T.forEach((t,i)=>{const len=t.A.b+(t.B?t.B.b+.8:0);if(i==0&&nested){const c=mid-len/2+.5;st.push([c,c+len]);return}z+=2.6*max(k,.75);st.push([z,z+len]);z+=len+2.4*max(k,.9)});
    const brg=[z-.2,z-.2+7*k];const flange=[brg[1]+.3,brg[1]+.3+3*min(1,k)];return{cover,enc,mz0,mz1,mid,plate,st,brg,flange,total:flange[1]}};
  let lo=.35,hi=1.6;const want=d.envelope_mm.l;for(let q=0;q<30;q++){const k=(lo+hi)/2;lay(k).total>want?hi=k:lo=k}
  return{d,g,o,s,L,T,R,Rs,Rm,Rmb,Rrb,Rso,ry,rt,w,end,bt:mm(g.bt),motorR,bore,nested,ringR,...lay((lo+hi)/2),ratio:T.reduce((a,t)=>a*t.ratio,1)}}

/** Motion: rotor angle -> angle of every body. Planet phase is solved from the tooth mesh, so teeth engage at any instant. */
export function kinematics(M){const T=M.T.map(t=>{const N=t.zs+(t.A.zr||round(t.B.zr*t.A.zp/t.B.zp));
    const ph=Array.from({length:t.n},(_,j)=>t.kind=='simple'||t.kind=='wolfrom'?round(j*N/t.n)*TAU/N:j*TAU/t.n);
    const pl=(ths,phi,zp)=>phi+PI-(PI-t.zs*(phi-ths))/zp;
    const p0=pl(0,ph[0],t.A.zp), ringPhase=(zp,zr,thp,phi)=>phi-(zp*(phi-thp)+PI)/zr;     // tooth of the ring opposite a planet space
    return{t,ph,pl,rA:t.A.zr?ringPhase(t.A.zp,t.A.zr,p0,ph[0]):0,rB:t.B?ringPhase(t.B.zp,t.B.zr,p0,ph[0]):0,
      // stepped planets only assemble everywhere if each lower gear is clocked to the upper; this is that clocking per planet
      clock:t.B?ph.map(phi=>{const thp=pl(0,phi,t.A.zp),rB=ringPhase(t.B.zp,t.B.zr,p0,ph[0]),u=t.B.zr*(phi-rB)-PI;return phi-u/t.B.zp-thp}):null}});
  return th=>{let w=th;const S=T.map(k=>{const t=k.t,sun=w,ic=t.kind=='wolfrom'?1+t.A.zr/t.zs:t.ratio,car=sun/ic;const pl=k.ph.map(p=>{const phi=p+car;return{phi,a:k.pl(sun,phi,t.A.zp)}});
      const out=t.kind=='wolfrom'?sun/t.ratio:car;w=out;return{sun,car,pl,out,k}});return{rotor:th,S,out:w}}}

export function build(d){const M=layout(d),kin=kinematics(M),{g,s,o}=M,parts=[],root=new THREE.Group();
  const P=(id,name,body,buf,mat,opt={})=>{const G=buf instanceof THREE.BufferGeometry?buf:geo(buf),m=part(mat,{id:parts.length%62+1,cut:opt.cut??1,slice:1,shade:opt.shade??(opt.role||opt.cut===0?2:1),flip:opt.flip}),mesh=new THREE.Mesh(G,m);mesh.frustumCulled=false;
    const grp=new THREE.Group();grp.add(mesh);root.add(grp);G.computeBoundingBox();const p={id,name,body,mesh,grp,mat:m,own:m.own,material:mat,order:opt.order??0,opt,rAnchor:opt.ra};mesh.userData.part=p;parts.push(p);return p};
  const {mz0,mz1,Rs,Rm,Rmb,Rrb,Rso,ry,rt,bt,L,end,R}=M,Q=g.Q,tp=TAU/Q,pp=PI/g.p,mt={slice:1};
  // --- housing
  const Ri=max(M.motorR+.5,...M.T.map((t,i)=>i==0&&M.nested?0:M.ringR(t)));const wall=min(Ri,R-1);
  {const F=M.flange,f=M.brg,b0=f[0];const rb=max(18,min(30,wall-5));M.rb=rb;
   P('housing','Housing','fixed',lathe([[wall,M.cover],[R,M.cover],[R,f[1]-2],[R-2,f[1]],[rb+.02,f[1]],[rb+.02,b0],[wall-.0,b0-.01]],120),C.alu,{order:3,edge:40,ra:R});
   P('cover','Rear cover','fixed',(()=>{const B=lathe([[5,0],[R-1.5,0],[R,1.2],[R,M.cover],[wall-.2,M.cover],[wall-.2,M.cover+1.6],[wall-2,M.cover+1.6],[wall-2,M.cover-.2],[8,M.cover-.2],[8,M.cover+1.2],[5,M.cover+1.2]],96);return B})(),C.alu2,{order:-4,rear:1})}
  // --- encoder
  {const z=M.cover+1.4,rr=max(12,min(wall-6,Rso-1));P('encoder','Encoder board','fixed',extrude(circle(rr,72),[circle(6.5,48)],z,z+1.2),C.pcb,{order:-3,rear:1});}
  // --- stator: one polar profile
  {const sg=M.s,half=r=>asin(min(.98,bt/2/r)),op=r=>PI/Q-asin(min(.95,mm(g.bo)/2/r)),rt1=Rs+sg*mm(g.ht),rt2=rt,A=[];
   for(let k=0;k<Q;k++){const c=(k+.5)*tp,q=(r,a)=>[r*cos(c+a),r*sin(c+a)],n=6,arc=(r,a,b,n)=>Array.from({length:n+1},(_,i)=>q(r,a+(b-a)*i/n));
     A.push(...arc(ry,-tp/2,-half(ry),3).slice(0,-1),q(ry,-half(ry)),q(rt2,-half(rt2)),q(rt1,-op(rt1)),...arc(Rs,-op(Rs),op(Rs),n),q(rt1,op(rt1)),q(rt2,half(rt2)),...arc(ry,half(ry),tp/2,3).slice(0,-1))}
   const inner=circle(Rso,120);P('stator','Stator core','fixed',o?extrude(dedupe(A),[inner],mz0,mz1):extrude(inner,[dedupe(A)],mz0,mz1),d.motor.stat=='CoFe'?'cofe':'lam',{...mt,order:0,ra:(Rs+Rso)/2});
   // --- coils, one per tooth, three phases
   const wd=M.d.motor,ph=phases(Q,g.p),r0=o?ry+.25:rt+.2,r1=o?rt-.2:ry-.25;
   for(let f=0;f<3;f++){const B=new Buf();for(let k=0;k<Q;k++)if(ph[k]==f){const c=(k+.5)*tp,ring=(r,hw,hz)=>{const cr=min(hw,1.6)*.6,X=[[hw-cr,-hz],[hw,-hz+cr],[hw,hz-cr],[hw-cr,hz],[-hw+cr,hz],[-hw,hz-cr],[-hw,-hz+cr],[-hw+cr,-hz]];return X.map(([t,z])=>{const x=r,y=t;return[x*cos(c)-y*sin(c),x*sin(c)+y*cos(c),M.mid+z]})};
       const hw=r=>max(bt/2+.6,r*tan(PI/Q)-.12),hi=bt/2+.1;ringLoft(ring(r0,hw(r0),L/2+hw(r0)-hi+.3),ring(r0,hi,L/2+.3),ring(r1,hw(r1),L/2+hw(r1)-hi+.3),ring(r1,hi,L/2+.3),B)}
     P('coil'+'ABC'[f],'Winding, phase '+'ABC'[f],'fixed',B,C.cu[f],{...mt,order:0,edge:25,gloss:.2,ra:(r0+r1)/2,zc:M.mid})}}
  // --- magnets and rotor
  {const [ra,rb]=[min(Rm,Rmb),max(Rm,Rmb)],seg=(a,b,B)=>{const n=5,X=[];for(let i=0;i<=n;i++){const t=a+(b-a)*i/n;X.push([rb*cos(t),rb*sin(t)])}for(let i=n;i>=0;i--){const t=a+(b-a)*i/n;X.push([ra*cos(t),ra*sin(t)])}return extrude(X,[],mz0,mz1,B)};
   const N=new Buf,S=new Buf,X=new Buf,e=(1-g.alpha)*pp/2,gp=.03/rb;let side=0;
   for(let k=0;k<2*g.p;k++){seg(k*pp+e+gp,(k+1)*pp-e-gp,(k%2==0)==!o?N:S);if(g.mag=='halbach'){side=1;seg(k*pp-e+gp,k*pp+e-gp,X)}}
   const mo={...mt,order:-1,gloss:.25,ra:(ra+rb)/2,zc:M.mid};P('magN','Magnets, north facing the gap','rotor',N,C.N,mo);P('magS','Magnets, south facing the gap','rotor',S,C.S,mo);if(side)P('magX','Side magnets','rotor',X,C.side[0],mo);
   const [ya,yb]=[min(Rmb,Rrb),max(Rmb,Rrb)];
   // back iron + bell/web + shaft to the first sun
   const s1=M.T[0],sunZ=M.st[0],sr=max(2,s1.A.m*s1.zs/2-1.25*s1.A.m-.4),wz=mz0-end-1.6,rh=max(sr,3.2);
   P('rotor','Rotor back iron','rotor',tube(ya,yb,mz0-.2,mz1+.2,120),C.steel,{...mt,order:-1,ra:(ya+yb)/2,zc:M.mid});
   const web=[[sr*.45,wz],[yb,wz],[yb,mz0-.2],[ya,mz0-.2],[ya,wz+1.5],[rh+1.6,wz+1.5],[rh+1.2,wz+3],[rh,wz+3.4],[sr,sunZ[0]-.6],[sr*.45,sunZ[0]-.6]];
   const webIn=[[sr*.45,wz],[yb,wz],[yb,mz0-.2],[ya,mz0-.2],[rh+1.2,wz+1.8],[rh,wz+3],[sr,sunZ[0]-.6],[sr*.45,sunZ[0]-.6]];
   P('shaft','Rotor bell and shaft','rotor',lathe(o?web:webIn,120),C.dark,{order:-2,rear:1,ra:yb,zc:wz});
   // rotor bearing, seated in the middle plate / stator hub
   const bz=M.plate[0]+.1,bo=rh+4.2;ballBearing(P,'rbrg','Rotor bearing',rh+.05,bo,bz-1.2,bz+2.4,11,{order:1,zc:bz});
   P('plate','Middle plate','fixed',o?lathe([[bo+.02,bz-1.6],[Rso-.02,bz-1.6],[Rso-.02,bz-1.6],[Rso-.02,M.plate[0]],[wall-.02,M.plate[0]],[wall-.02,M.plate[1]],[bo+.02,M.plate[1]]].filter((p,i,a)=>!i||p[0]!=a[i-1][0]||p[1]!=a[i-1][1]),120):tube(bo+.02,wall-.02,M.plate[0],M.plate[1],120),C.alu2,{order:1,ra:wall*.7});
   if(o)P('hub','Stator hub','fixed',tube(max(Rso-1.6,bo+.5),Rso-.01,mz0,M.plate[0]-.02,96),C.alu,{...mt,order:0,ra:Rso-.8})}
  // --- gear stages
  M.T.forEach((t,i)=>{const [z0,z1]=M.st[i],K=kin(0).S[i],k=K.k,n='stage'+(i+1),tag=M.T.length>1?`, stage ${i+1}`:'',A=t.A,b0=2+i*3,za=[z0,z0+A.b],zb=t.B?[za[1]+.8,za[1]+.8+t.B.b]:null;
    const last=i==M.T.length-1,rs=A.m*t.zs/2,bore=max(0,rs-1.25*A.m-2.2);
    P(n+'.sun','Sun gear'+tag,'sun'+i,extrude(dedupe(gear(t.zs,A.m,{x:t.x.s})),bore>1?[circle(bore,40)]:[],za[0]-.4,za[1]+.4),C.steel,{cut:0,order:b0,gear:i,role:'sun',gloss:.3});
    const rp=A.m*A.zp/2,pin=t.pin?t.pin/2:max(1.2,min(rp-1.25*A.m-1.4,rp*.42)),nd=t.needle||1.1,brg=min(pin+nd+.02,rp-1.25*A.m-.6);
    for(let j=0;j<t.n;j++){const B=extrude(dedupe(gear(A.zp,A.m,{x:t.x.p})),[circle(brg,36)],...za);if(t.B)extrude(rot(dedupe(gear(t.B.zp,t.B.m,{x:t.x.p2})),k.clock[j]),[circle(brg,36)],za[1],zb[1],B);
      P(`${n}.planet.${j}`,'Planet gear'+tag,`planet${i}.${j}`,B,C.bronze,{cut:0,order:b0+.6,gear:i,role:'planet',gloss:.3,hatch:5});
      if(t.needle){const N=new Buf,rm=pin+nd/2,c=Math.floor(TAU*rm/nd*.93),zz1=t.B?zb[1]:za[1];for(let q=0;q<c;q++)lathe([[0,za[0]+.4],[nd/2-.02,za[0]+.4],[nd/2-.02,zz1-.4],[0,zz1-.4]],10,N,rm*cos(q*TAU/c),rm*sin(q*TAU/c));const w=P(`${n}.needles.${j}`,'Planet needle rollers'+tag,`planet${i}.${j}`,N,C.ball,{cut:0,order:b0+.6,gear:i,edge:80,gloss:.3});w.roll=(pin+nd)/(2*pin+nd)}}
    const rings=[];if(A.zr)rings.push(['ring',A,za,k.rA,t.x.r,t.kind=='wolfrom'?'Fixed ring gear':'Ring gear','fixed']);if(t.B)rings.push(['ring2',t.B,zb,k.rB,t.x.r2,t.kind=='wolfrom'?'Output ring gear':'Ring gear',t.kind=='wolfrom'?'out'+i:'fixed']);
    for(const[id,S,z,ph,x,nm,body]of rings){const nst=i==0&&M.nested,or=nst?(M.o?M.bore-.05:M.ringR(t)):body=='fixed'?wall-.02:S.m*S.zr/2+S.m*2.6;P(n+'.'+id,nm+tag,body,extrude(circle(or,144),[rot(dedupe(gear(S.zr,S.m,{internal:true,x})),ph)],z[0],nst&&z[1]<M.plate[0]?M.plate[0]-.02:z[1]),C.ring,{order:b0+1.3,gear:i,role:'ring',ra:or})}
    // carrier: two plates and the planet pins
    const zz=t.B?[za[0],zb[1]]:za,co=t.a+pin+1.8,ci=rs+1.25*A.m+.4,pc=k.ph.map(p=>[t.a*cos(p),t.a*sin(p)]);
    const nxt=M.T[i+1],rn=nxt?nxt.A.m*nxt.zs/2-1.3*nxt.A.m:M.rb-4.6;
    const cb=extrude(circle(co,96),[circle(min(ci,co-2),64)],zz[0]-1.9,zz[0]-.35);extrude(circle(last&&t.kind!='wolfrom'?max(co,rn):co,96),last?[circle(max(3,bore),48)]:[],zz[1]+.35,zz[1]+2,cb);
    for(const[x,y]of pc)extrude(at(circle(pin,28),x,y),[],zz[0]-1.9,zz[1]+2.05,cb);
    if(nxt)tube(max(.5,rn*.35),rn-.1,zz[1]+2,M.st[i+1][0]-.4,48,cb);
    P(n+'.carrier','Planet carrier'+tag,'carrier'+i,cb,C.dark,{order:b0+1,gear:i,zc:zz[1]+1,ra:co});
  });
  // --- output
  {const [b0,b1]=M.brg,ri=M.rb-5.4;ballBearing(P,'obrg','Output bearing',ri,M.rb,b0,b1,25,{order:20},.42);
   const h=circle(1.7,20),bc=ri-4,W=lathe([[7,b0+.2],[ri-.03,b0+.2],[ri-.03,b1],[M.rb+3,b1+.3],[M.rb+3,M.flange[1]],[7,M.flange[1]]],96);
   P('output','Output flange','output',extrude(circle(M.rb+3,96),[circle(7,48),...Array.from({length:8},(_,q)=>at(h,bc*cos(q*PI/4),bc*sin(q*PI/4)))],b1+.35,M.flange[1],extrude(circle(ri-.03,96),[circle(7,48),...Array.from({length:8},(_,q)=>at(h,bc*cos(q*PI/4),bc*sin(q*PI/4)))],b0+.2,b1+.35)),C.alu,{order:22,ra:M.rb})}
  function ballBearing(P,id,name,ri,ro,z0,z1,n,opt,f=.36){const rm=(ri+ro)/2,rb=min((ro-ri)*f*.8,(z1-z0)*.4),zc=(z0+z1)/2,t=(ro-ri)*.27,ho=id=='obrg'?'output':'rotor';
    P(id+'.in',name+', inner ring',ho,tube(ri,ri+t,z0,z1,80),C.race,{...opt,ra:ri+t});P(id+'.out',name+', outer ring','fixed',tube(ro-t,ro,z0,z1,80),C.race,{...opt,ra:ro});
    const B=new Buf,cross=id=='obrg'&&/crossed/i.test((M.d.output_bearing?.type||'')+(M.d.note||''));if(cross){const a=min((ro-ri)-2*1.1,(z1-z0)-1.2)*.68,c=Math.floor(TAU*rm/(a*1.12));for(let k=0;k<c;k++){const Q=new Buf;lathe([[0,-a*.47],[a/2,-a*.47],[a/2,a*.47],[0,a*.47]],14,Q);const f=k*TAU/c,g=k%2?PI/4:-PI/4,T=([x,y,z],o)=>{const X=x*cos(g)+z*sin(g),Z=-x*sin(g)+z*cos(g);const r=X+(o?rm:0);return[r*cos(f)-y*sin(f),r*sin(f)+y*cos(f),Z+(o?zc:0)]};for(let i=0;i<Q.p.length;i+=3){B.p.push(...T(Q.p.slice(i,i+3),1));B.n.push(...T(Q.n.slice(i,i+3),0))}}}else for(let k=0;k<n;k++)sphere(rm*cos(k*TAU/n),rm*sin(k*TAU/n),zc,rb,B);const p=P(id+'.balls',name+(/crossed/i.test((M.d.output_bearing?.type||'')+(M.d.note||''))&&id=='obrg'?', rollers':', balls'),'cage:'+id,B,C.ball,{...opt,cut:1,shade:2,ra:rm});p.cage=[ri+t,ro-t,ho];}
  // explode offsets: walk the order list and leave a gap proportional to each group's own length
  const spread=()=>{if(M.cadOrder)parts.forEach(p=>{const i=M.cadOrder.findIndex(r=>r.test(p.id));if(i>=0)p.order=i-6});const ord=[...new Set(parts.map(p=>p.order))].sort((a,b)=>a-b),span=ord.map(v=>{const q=parts.filter(p=>p.order==v).map(p=>p.mesh.geometry.boundingBox);return[min(...q.map(b=>b.min.z)),max(...q.map(b=>b.max.z))]});
  const off=[0];for(let i=1;i<ord.length;i++)off[i]=off[i-1]+max(4,span[i-1][1]-span[i][0]+11);
  const k0=ord.indexOf(0),o0=off[k0];parts.forEach(p=>p.dz=off[ord.indexOf(p.order)]-o0);
  M.ex=[span[0][0]+off[0]-o0,span[span.length-1][1]+off[off.length-1]-o0]};spread();

  function pose(th,ex=0,perPart){const K=kin(th),b={fixed:0,rotor:K.rotor,output:K.out};K.S.forEach((q,i)=>{b['sun'+i]=q.sun;b['carrier'+i]=q.car;b['out'+i]=q.out});
    for(const p of parts){const e=perPart?perPart(p):ex,dz=p.dz*e;p.grp.position.set(0,0,dz);p.own.uDz.value=dz;let m=/^planet(\d+)\.(\d+)/.exec(p.body);
      if(m){const t=M.T[m[1]],q=K.S[m[1]].pl[m[2]];p.mesh.position.set(t.a*cos(q.phi),t.a*sin(q.phi),0);p.mesh.rotation.z=p.roll?K.S[m[1]].car+(q.a-K.S[m[1]].car)*p.roll:q.a}
      else if(p.cage){const[ri,ro,h]=p.cage;p.mesh.rotation.z=b[h]*ri/(ri+ro)}
      else p.mesh.rotation.z=b[p.body]??0}
    return K}
  function contacts(K){for(const p of parts){if(!p.opt.role)continue;const t=M.T[p.opt.gear],q=K.S[p.opt.gear],u=p.own,rs=t.zs*t.A.m/2,rp=t.A.zp*t.A.m/2,R=t.B||t.A,rq=R.zp*R.m/2;let c=[];
      if(p.opt.role=='sun')c=q.pl.map(l=>[rs,l.phi]);else if(p.opt.role=='planet'){const l=q.pl[+p.body.split('.')[1]];c=[[rs,l.phi],[t.a+rq,l.phi]];if(t.B&&t.A.zr)c.push([t.a+rp,l.phi])}else c=q.pl.map(l=>[t.a+(p.id.endsWith('ring')?rp:rq),l.phi]);
      c=c.slice(0,12);u.uNC.value=c.length;u.uCR.value=1.7*t.A.m;c.forEach(([r,a],i)=>u.uC.value[i].set(r*cos(a),r*sin(a),1))}}
  return{M,kin,parts,root,pose,contacts,P,spread,byId:Object.fromEntries(parts.map(p=>[p.id,p]))}}
/** double-layer tooth coils: same rule as analysis/em/em2d.py winding() */
export function phases(Q,p){return Array.from({length:Q},(_,k)=>[0,2,1,0,2,1][Math.floor((((k*p*TAU/Q)%TAU)+1e-9)/(PI/3))%6])}
