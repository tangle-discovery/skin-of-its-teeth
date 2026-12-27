// Closed-solid geometry helpers. Every part is a closed solid, so where the cut-away removes its near side the back faces
// that show through are exactly the cut face (see shader.js).
import * as THREE from 'three';
const {PI,cos,sin,hypot,min,max,tan,sqrt,round,acos,atan2}=Math, TAU=2*PI;
export const rot=(P,a)=>{const c=cos(a),s=sin(a);return P.map(([x,y])=>[x*c-y*s,x*s+y*c])};
export const circle=(r,n=96,a0=0)=>Array.from({length:n},(_,i)=>[r*cos(a0+i*TAU/n),r*sin(a0+i*TAU/n)]);
export const at=(P,x,y)=>P.map(([a,b])=>[a+x,b+y]);
const area=P=>{let s=0;for(let i=0;i<P.length;i++){const a=P[i],b=P[(i+1)%P.length];s+=a[0]*b[1]-b[0]*a[1]}return s/2};
const ccw=P=>area(P)<0?P.slice().reverse():P, cw=P=>area(P)>0?P.slice().reverse():P;
class Buf{constructor(){this.p=[];this.n=[]}
  tri(a,b,c,na,nb,nc){this.p.push(...a,...b,...c);if(!na){const u=[b[0]-a[0],b[1]-a[1],b[2]-a[2]],v=[c[0]-a[0],c[1]-a[1],c[2]-a[2]];let m=[u[1]*v[2]-u[2]*v[1],u[2]*v[0]-u[0]*v[2],u[0]*v[1]-u[1]*v[0]];const l=hypot(...m)||1;na=nb=nc=m.map(x=>x/l)}this.n.push(...na,...nb,...nc)}
  geo(){const g=new THREE.BufferGeometry();g.setAttribute('position',new THREE.Float32BufferAttribute(this.p,3));g.setAttribute('normal',new THREE.Float32BufferAttribute(this.n,3));return g}}
// per-corner normals of a closed 2D loop, smoothed where the turn is gentle
function norms(P,crease){const n=P.length,E=P.map((a,i)=>{const b=P[(i+1)%n],l=hypot(b[0]-a[0],b[1]-a[1])||1;return[(b[1]-a[1])/l,-(b[0]-a[0])/l]});
  const mix=(e,f)=>{if(e[0]*f[0]+e[1]*f[1]<crease)return null;const x=e[0]+f[0],y=e[1]+f[1],l=hypot(x,y);return[x/l,y/l]};
  return E.map((e,i)=>[mix(e,E[(i+n-1)%n])||e,mix(e,E[(i+1)%n])||e])}
export function extrude(outer,holes,z0,z1,B=new Buf()){outer=ccw(outer);holes=(holes||[]).map(cw);
  for(const L of[outer,...holes]){const N=norms(L,.8),n=L.length;for(let i=0;i<n;i++){const a=L[i],b=L[(i+1)%n],[u,v]=N[i],U=[...u,0],V=[...v,0];
    B.tri([...a,z0],[...b,z0],[...b,z1],U,V,V);B.tri([...a,z0],[...b,z1],[...a,z1],U,V,U)}}
  const v=p=>new THREE.Vector2(p[0],p[1]),all=[...outer,...holes.flat()];
  for(const[a,b,c]of THREE.ShapeUtils.triangulateShape(outer.map(v),holes.map(h=>h.map(v)))){const A=all[a],Bb=all[b],C=all[c];
    const s=(Bb[0]-A[0])*(C[1]-A[1])-(Bb[1]-A[1])*(C[0]-A[0])>0,[p,q,r]=s?[A,Bb,C]:[A,C,Bb];
    B.tri([...p,z1],[...q,z1],[...r,z1]);B.tri([...p,z0],[...r,z0],[...q,z0])}
  return B}
// solid of revolution about z from a closed (r,z) loop
export function lathe(P,n=96,B=new Buf(),cx=0,cy=0){P=ccw(P);const N=norms(P,.8),m=P.length;
  const f=(p,a)=>[cx+p[0]*cos(a),cy+p[0]*sin(a),p[1]],g=(p,a)=>[p[0]*cos(a),p[0]*sin(a),p[1]];
  for(let k=0;k<n;k++){const a=k*TAU/n,b=(k+1)*TAU/n;for(let i=0;i<m;i++){const p=P[i],q=P[(i+1)%m],[u,v]=N[i];
    if(q[0]>1e-6)B.tri(f(p,a),f(q,b),f(q,a),g(u,a),g(v,b),g(v,a));if(p[0]>1e-6)B.tri(f(p,a),f(p,b),f(q,b),g(u,a),g(u,b),g(v,b))}}
  return B}
export const tube=(r0,r1,z0,z1,n=96,B)=>lathe([[r0,z0],[r1,z0],[r1,z1],[r0,z1]],n,B);
export function sphere(cx,cy,cz,r,B=new Buf(),n=14){const P=[];for(let i=0;i<=n/2;i++){const a=-PI/2+i*TAU/n;P.push([max(0,r*cos(a)),cz+r*sin(a)])}return lathe(P,n,B,cx,cy)}
// loft between two closed loops of equal length given as 3D points, capped (loops must be convex rings or pairs handled by caller)
export function ringLoft(o0,i0,o1,i1,B=new Buf()){const n=o0.length,q=(a,b,c,d)=>{B.tri(a,b,c);B.tri(a,c,d)};
  for(let k=0;k<n;k++){const j=(k+1)%n;q(o0[k],o0[j],o1[j],o1[k]);q(i0[j],i0[k],i1[k],i1[j]);q(o1[k],o1[j],i1[j],i1[k]);q(o0[j],o0[k],i0[k],i0[j])}return B}
export const geo=B=>B.geo();
export {Buf};

// ---- involute teeth. Loop of one full gear, tooth 0 centred on +x. x = profile shift, thin = tooth thinning at pitch (mm, for backlash).
const inv=a=>tan(a)-a, AL=20*PI/180;
export function gear(z,m,{x=0,thin=.05,internal=false,ka=1,kf=1.25,ra=null,rf=null}={}){
  const r=m*z/2,rb=r*cos(AL),n=7;
  if(!internal){ra??=r+m*(ka+x);rf??=r-m*(kf-x);const s0=(PI/2+2*x*tan(AL))*m-thin,half=q=>{const a=acos(min(1,rb/q));return s0/2/r+inv(AL)-inv(a)};
    while(half(ra)<.02*m/r)ra-=.02*m; const r0=max(rb,rf+.1*m),P=[];
    for(let k=0;k<z;k++){const c=k*TAU/z,g=PI/z,L=[];L.push([rf,-g*1.0+0]);const hb=min(half(r0),g*.92);L.push([rf,-min(g*.96,hb+.12*m/r)]);
      for(let i=0;i<n;i++){const q=r0+(ra-r0)*i/(n-1);L.push([q,-half(q)])}
      const M=L.slice(1).reverse().map(([q,a])=>[q,-a]);for(const[q,a]of[...L,...M])P.push([q*cos(c+a),q*sin(c+a)])}
    return P}
  // internal: tooth points inward; its flank is the involute of the mating space
  ra??=r-m*(ka-x);rf??=r+m*(kf+x);const e0=(PI/2+2*x*tan(AL))*m+thin,sp=q=>{const a=acos(min(1,rb/q));return e0/2/r+inv(AL)-inv(a)};const P=[],r0=max(ra,rb*1.0005);
  for(let k=0;k<z;k++){const c=(k+.5)*TAU/z,L=[];const w=max(sp(rf),.05*m/r);L.push([rf,0]);L.push([rf,w]);
    for(let i=0;i<n;i++){const q=rf-.12*m+(r0-rf+.12*m)*i/(n-1);L.push([q,min(sp(q),PI/z*.94)])}
    const M=L.slice(1).reverse().map(([q,a])=>[q,-a]);for(const[q,a]of[...M,...L])P.push([q*cos(c+a),q*sin(c+a)])}
  return P}
export function dedupe(P,e=1e-5){return P.filter((p,i)=>{const q=P[(i+P.length-1)%P.length];return hypot(p[0]-q[0],p[1]-q[1])>e})}
