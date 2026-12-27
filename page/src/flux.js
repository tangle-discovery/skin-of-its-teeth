// The magnetic field, from the finite-element solution in data/field.json. Nothing here is drawn by hand:
// lines are contours of the computed vector potential A (equal flux between neighbours), colour is |B| = |grad A|.
import * as THREE from 'three';
import {flat} from './draw.js';import {raw as col,FLUX as RAMP,INK} from './ink.js';
const {PI,cos,sin,hypot,floor,min,max,abs}=Math;
const ramp=RAMP.map(([t,c])=>{const k=col(c);return[t,k.r,k.g,k.b]});
function bcol(b,o,i){let k=0;while(k<ramp.length-2&&b>ramp[k+1][0])k++;const a=ramp[k],c=ramp[k+1],u=min(1,(b-a[0])/(c[0]-a[0]));o[i]=a[1]+(c[1]-a[1])*u;o[i+1]=a[2]+(c[2]-a[2])*u;o[i+2]=a[3]+(c[3]-a[3])*u}
export class Field{
  constructor(F,z,M){if(M){this.bt=M.bt;const a=Math.min(M.rt,M.ry),b=Math.max(M.rt,M.ry);this.r0=a+(b-a)*.25;this.r1=a+(b-a)*.75}this.F=F;const fx=typeof F.xy[0]=='number',ft=typeof F.tri[0]=='number',XY=fx?i=>[F.xy[2*i],F.xy[2*i+1]]:i=>F.xy[i],TR=ft?i=>[F.tri[3*i],F.tri[3*i+1],F.tri[3*i+2]]:i=>F.tri[i],n=F.xy.length/(fx?2:1),nt=F.tri.length/(ft?3:1),cs=cos(F.span),sn=sin(F.span);this.n=n;this.nf=F.nf||F.frames[0].A.length;this.period=2*PI/F.p;
    this.frames=F.frames.map(f=>({level:f.level,NI:f.NI_pk,T:f.torque_Nm,A:f.A,level_:f})).sort((a,b)=>a.level-b.level);
    
    this.A=new Float32Array(n);const live=F.A_unit=='Wb/m';this.scale=live?1:F.Amax_Wb_per_m/9999;this.src=F.src;this.group=new THREE.Group();this.dA=(live?F.Amax_Wb_per_m:9999)/6.5;
    const nr=F.nrot,key=(r,t)=>Math.round(r*200)+'_'+Math.round(t*4000),pos=new Map(),sp=F.span,pol=[];this.pair=new Int32Array(nr);this.pairSign=new Int8Array(nr);
    for(let i=0;i<nr;i++){const[x,y]=XY(i),r=hypot(x,y),t=((Math.atan2(y,x)%sp)+sp)%sp;pol.push([r,t]);const v=Math.round(t*4000)%Math.round(sp*4000);for(const d of[-1,0,1])for(const e of[-1,0,1])pos.set((Math.round(r*200)+e)+'_'+(v+d),i)}
    this.pairMiss=0;for(let i=0;i<nr;i++){let[r,t]=pol[i],s=1;t+=2*PI/F.p;while(t>=sp-1e-4){t-=sp;s*=F.anti}const j=pos.get(key(r,max(0,t)));if(j===undefined)this.pairMiss++;this.pair[i]=j??i;this.pairSign[i]=j===undefined?1:s}
    const iron=[1e9,0];for(let k=0;k<nt;k++)if(F.mat[k]==1||F.mat[k]==2)for(const v of TR(k)){const r=hypot(...XY(v));iron[0]=min(iron[0],r);iron[1]=max(iron[1],r)}
    const own={uOwnCut:{value:1},uOwnSlice:{value:0},uDz:{value:0},uFade:{value:1}};this.own=own;
    this.half=[[0,F.ntri_rotor],[F.ntri_rotor,nt]].map(([a,b],h)=>{const m=b-a,X=new Float32Array(m*9),I=new Int32Array(m*3),S=new Int8Array(m*3),G=new Float32Array(m*7);
      for(let k=0;k<m;k++){const t=TR(a+k),w=F.wrap[a+k];for(let j=0;j<3;j++){let[x,y]=XY(t[j]);if(w>>j&1){[x,y]=[x*cs-y*sn,x*sn+y*cs];S[k*3+j]=F.anti}else S[k*3+j]=1;I[k*3+j]=t[j];X[k*9+j*3]=x;X[k*9+j*3+1]=y;X[k*9+j*3+2]=0}
        const[x0,y0,,x1,y1,,x2,y2]=X.subarray(k*9,k*9+9),D=(x1-x0)*(y2-y0)-(x2-x0)*(y1-y0)||1e-9;G.set([(y1-y2)/D,(y2-y0)/D,(y0-y1)/D,(x2-x1)/D,(x0-x2)/D,(x1-x0)/D],k*7)}
      const geo=new THREE.BufferGeometry();geo.setAttribute('position',new THREE.BufferAttribute(X,3));const c=new THREE.BufferAttribute(new Float32Array(m*9),3);c.setUsage(THREE.DynamicDrawUsage);geo.setAttribute('color',c);
      const mat_=F.mat,R_=k=>hypot((X[k*9]+X[k*9+3]+X[k*9+6])/3,(X[k*9+1]+X[k*9+4]+X[k*9+7])/3),ix=[],skip=new Uint8Array(m);for(let k=0;k<m;k++){const q=mat_[a+k],r=R_(k);if(q==0&&(r<iron[0]||r>iron[1]))skip[k]=1;else if(q!=4)ix.push(k*3,k*3+1,k*3+2)}geo.setIndex(ix); // copper keeps its own wash; air outside the machine is left as paper
      const cap=26000,lg=new THREE.BufferGeometry(),lp=new THREE.BufferAttribute(new Float32Array(cap*18),3),lc=new THREE.BufferAttribute(new Float32Array(cap*18),3);lp.setUsage(THREE.DynamicDrawUsage);lc.setUsage(THREE.DynamicDrawUsage);lg.setAttribute('position',lp);lg.setAttribute('color',lc);
      // outlines between materials
      const ed=new Map(),mat=F.mat;for(let k=0;k<m;k++)for(let j=0;j<3;j++){const p=I[k*3+j],q=I[k*3+(j+1)%3],key=p<q?p*n+q:q*n+p;ed.has(key)?ed.get(key).push([k,j]):ed.set(key,[[k,j]])}
      const E=[];for(const L of ed.values())if(L.length==2&&mat[a+L[0][0]]!=mat[a+L[1][0]]){const[k,j]=L[0],q=(j+1)%3;E.push(X[k*9+j*3],X[k*9+j*3+1],-.03,X[k*9+q*3],X[k*9+q*3+1],-.03)}
      const eg=new THREE.BufferGeometry();eg.setAttribute('position',new THREE.Float32BufferAttribute(E,3));const ec=col(INK),ev=new Float32Array(E.length);for(let i=0;i<ev.length;i+=3){ev[i]=ec.r;ev[i+1]=ec.g;ev[i+2]=ec.b}eg.setAttribute('color',new THREE.BufferAttribute(ev,3));
      const fm=flat(own),grp=new THREE.Group();for(let s=0;s<F.t;s++){const q=new THREE.Group();q.rotation.z=s*F.span;q.add(new THREE.Mesh(geo,fm),new THREE.Mesh(lg,fm),new THREE.LineSegments(eg,fm));q.children.forEach(o=>o.frustumCulled=false);grp.add(q)}
      this.group.add(grp);return{skip,a,m,I,S,G,X,geo,c,lg,lp,lc,grp,cap}});
    this.group.position.z=z;this.z=z;this.width=.13}
  /** share of rotor positions solved at level i */
  done(i){const A=this.frames[i].A;let n=0;for(const a of A)if(a)n++;return n/A.length}
  mean(i){const f=this.frames[i];let s=0,n=0;f.A.forEach((a,k)=>{if(a){s+=f.T[k];n++}});return n?s/n:null}
  /** level (fraction of the solved peak ampere-turns) -> neighbouring solved levels; clamps and says so */
  at(level){const f=this.frames,ok=f.map((_,i)=>this.done(i)>0);let i=-1,j=-1;f.forEach((q,k)=>{if(!ok[k])return;if(q.level<=level+1e-9)i=k;else if(j<0)j=k});if(i<0&&j<0)return null;const c=i<0||(j<0&&f[i].level<level-.02);if(i<0)i=j;if(j<0)j=i;return{i,j,u:i==j?0:(level-f[i].level)/(f[j].level-f[i].level),clamped:c}}
  near(A,k,d){for(let q=0;q<this.nf;q++){const m=(k+d*q+this.nf*8)%this.nf;if(A[m])return[m,q]}return null}
  /** set rotor angle and level. Between solved positions the potential is interpolated; the gap between them is reported. */
  set(theta,lv){const per=this.period,x=((theta%per)+per)%per,q=x/per*this.nf,k0=floor(q)%this.nf,n=this.n,nr=this.F.nrot,A=this.A;A.fill(0);let worst=0;
    const add=(f,w)=>{if(w<=0)return;const lo=this.near(f.A,k0,-1),hi=this.near(f.A,(k0+1)%this.nf,1);if(!lo)return;const span=lo[1]+hi[1]+1;worst=max(worst,span);const u=(q-floor(q)+lo[1])/span;for(const[m,wt,wrap]of[[lo[0],w*(1-u),lo[0]>k0?-1:0],[hi[0],w*u,hi[0]<=k0&&(k0+1+hi[1])>=this.nf?1:0]]){const a=f.A[m];if(wt<=0)continue;for(let i=wrap?nr:0;i<n;i++)A[i]+=a[i]*wt;
      // one electrical period on, the rotor stands one pole pair further: read the frame one pair ahead (or behind)
      if(wrap>0)for(let i=0;i<nr;i++)A[i]+=a[this.pair[i]]*this.pairSign[i]*wt;else if(wrap<0)for(let i=0;i<nr;i++)A[this.pair[i]]+=a[i]*this.pairSign[i]*wt}};
    add(this.frames[lv.i],1-lv.u);add(this.frames[lv.j],lv.u);this.gap=worst;this.half[0].grp.rotation.z=x;this.half.forEach(h=>this.paint(h))}
  torque(theta,lv){const per=this.period,x=((theta%per)+per)%per/per*this.nf,k=floor(x)%this.nf,u=x-floor(x),g=f=>{const a=f.T[k],b=f.T[(k+1)%this.nf];return a==null||b==null?null:a*(1-u)+b*u},a=g(this.frames[lv.i]),b=g(this.frames[lv.j]);return a==null||b==null?null:a*(1-lv.u)+b*lv.u}
  /** mean |B| in the body of tooth k (0..slots per sector-1), tesla */
  tooth(k){const F=this.F,h=this.half[1],a=(k+.5)*2*PI/F.Q;this.tt??={};const L=this.tt[k]??=(()=>{const o=[];for(let i=0;i<h.m;i++){if(F.mat[h.a+i]!=1)continue;const j=i*9,x=(h.X[j]+h.X[j+3]+h.X[j+6])/3,y=(h.X[j+1]+h.X[j+4]+h.X[j+7])/3,r=hypot(x,y),d=abs(((Math.atan2(y,x)-a+PI)%(2*PI)+2*PI)%(2*PI)-PI)*r;if(d<this.bt*.4&&r>this.r0&&r<this.r1)o.push(i)}return o})();let s=0;for(const i of L){const g=i*7,q=i*3,A=this.A,p=h.I,S=h.S,G=h.G,x=A[p[q]]*S[q],y=A[p[q+1]]*S[q+1],z=A[p[q+2]]*S[q+2];s+=hypot(x*G[g]+y*G[g+1]+z*G[g+2],x*G[g+3]+y*G[g+4]+z*G[g+5])}return L.length?s/L.length*this.scale*1e3:null}
  paint(h){const{I,S,G,X,m}=h,C=h.c.array,A=this.A,dA=this.dA,P=h.lp.array,Q=h.lc.array,s=this.scale*1e3,w=this.width/2;let n=0;const lim=h.cap;
    for(let k=0;k<m;k++){const i=k*3,g=k*7,a=A[I[i]]*S[i],b=A[I[i+1]]*S[i+1],c=A[I[i+2]]*S[i+2];
      const gx=a*G[g]+b*G[g+1]+c*G[g+2],gy=a*G[g+3]+b*G[g+4]+c*G[g+5],B=hypot(gx,gy)*s,j=k*9;bcol(B,C,j);C[j+3]=C[j+6]=C[j];C[j+4]=C[j+7]=C[j+1];C[j+5]=C[j+8]=C[j+2];
      const lo=min(a,b,c),hi=max(a,b,c);if(h.skip[k])continue;let L=Math.ceil(lo/dA-.5);
      for(;(L+.5)*dA<hi&&n<lim;L++){const v=(L+.5)*dA,p=[];const cut=(u0,u1,o0,o1)=>{if((u0<v)!=(u1<v)){const t=(v-u0)/(u1-u0);p.push(X[j+o0]+(X[j+o1]-X[j+o0])*t,X[j+o0+1]+(X[j+o1+1]-X[j+o0+1])*t)}};cut(a,b,0,3);cut(b,c,3,6);cut(c,a,6,0);
        if(p.length<4)continue;const dx=p[2]-p[0],dy=p[3]-p[1],l=hypot(dx,dy)||1,nx=-dy/l*w,ny=dx/l*w,ex=dx/l*w*.6,ey=dy/l*w*.6,o=n*18,z=-.02;
        const x0=p[0]-ex,y0=p[1]-ey,x1=p[2]+ex,y1=p[3]+ey;P.set([x0-nx,y0-ny,z,x1-nx,y1-ny,z,x1+nx,y1+ny,z,x0-nx,y0-ny,z,x1+nx,y1+ny,z,x0+nx,y0+ny,z],o);
        const r=B>1.25?.95:.07,q=B>1.25?.96:.09,e=B>1.25?.93:.12;for(let y=0;y<18;y+=3){Q[o+y]=r;Q[o+y+1]=q;Q[o+y+2]=e}n++}}
    h.c.needsUpdate=h.lp.needsUpdate=h.lc.needsUpdate=true;h.lg.setDrawRange(0,n*6)}
}
