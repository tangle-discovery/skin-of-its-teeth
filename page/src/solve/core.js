// 2D saturated magnetostatic finite elements in plain JavaScript: a port of analysis/em/em2d.py + materials.py (same mesh, same
// B-H tables, same Newton iteration, same torque integral). makeCore() refers to nothing outside itself, because index.js turns
// it into text to start a worker from a Blob. SI units, per metre of stack, one turn per coil.
export function makeCore(){
  const {PI,sin,cos,asin,atan2,hypot,abs,sqrt,min,max,floor}=Math, MU0=4e-7*PI;
  const rint=x=>{const f=floor(x),d=x-f;return d<.5?f:d>.5?f+1:(f%2?f+1:f)};           // half to even, as Python rounds
  const lin=(a,b,n)=>{const s=(b-a)/(n-1),o=[];for(let i=0;i<n;i++)o.push(i==n-1?b:i*s+a);return o};
  const gcd=(a,b)=>b?gcd(b,a%b):a, mod=(a,b)=>((a%b)+b)%b;
  // --- materials (the tables of materials.py: assumed-typical maker curves)
  const BH={NO20:[[0,.2,.5,.8,1,1.1,1.2,1.3,1.4,1.47,1.58,1.7,1.85,1.97],[0,26,42,62,88,112,165,330,1050,2500,5000,10000,20000,33000]],
    M270:[[0,.2,.5,.8,1,1.2,1.3,1.4,1.54,1.65,1.76,1.9,2],[0,30,48,68,95,160,270,680,2500,5000,10000,20000,32000]],
    CoFe:[[0,.2,.5,1,1.5,1.8,2,2.1,2.2,2.26,2.31,2.36],[0,25,40,60,100,200,430,800,2000,4000,8000,20000]],
    '1018':[[0,.2,.5,.8,1,1.2,1.4,1.55,1.67,1.78,1.95,2.08],[0,150,250,370,530,850,1700,3300,6000,10000,20000,35000]]};
  const BR20={N48SH:1.40,N52SH:1.44,N45UH:1.35}, brAt=(b,T)=>b*(1-.0011*(T-20));     // swarm.py, motor.py Temp
  const NT=3000,tabs={};
  function nuTable(name,kf){const key=name+kf;if(tabs[key])return tabs[key];
    const [B,H]=BH[name],n=B.length,h=[],s=[],d=new Array(n);for(let i=0;i<n-1;i++){h.push(B[i+1]-B[i]);s.push((H[i+1]-H[i])/h[i])}
    for(let i=1;i<n-1;i++){if(s[i-1]*s[i]<=0)d[i]=0;else{const a=2*h[i]+h[i-1],b=h[i]+2*h[i-1];d[i]=(a+b)/(a/s[i-1]+b/s[i])}}   // PCHIP slopes
    const end=(h0,h1,m0,m1)=>{let q=((2*h0+h1)*m0-h0*m1)/(h0+h1);if(Math.sign(q)!=Math.sign(m0))q=0;else if(Math.sign(m0)!=Math.sign(m1)&&abs(q)>3*abs(m0))q=3*m0;return q};
    d[0]=end(h[0],h[1],s[0],s[1]);d[n-1]=end(h[n-2],h[n-3],s[n-2],s[n-3]);
    const Hof=b=>{if(b>B[n-1])return H[n-1]+(b-B[n-1])/MU0;let i=0;while(i<n-2&&b>=B[i+1])i++;const u=(b-B[i])/h[i],v=1-u;
      return H[i]*v*v*(1+2*u)+H[i+1]*u*u*(3-2*u)+h[i]*u*v*(d[i]*v-d[i+1]*u)};
    const nu=new Float64Array(NT),st=9/(NT-1);
    for(let i=0;i<NT;i++){const b=i?sqrt(i*st):1e-4;nu[i]=min(Hof(b/kf)/b,1/MU0)}nu[0]=nu[1];
    return tabs[key]=nu}
  function winding(Q,p){const ph=[],sg=[],v=[[0,0,0],[0,0,0],[0,0,0]];for(let k=0;k<Q;k++){const a=(k*p*2*PI/Q)%(2*PI),s=floor((a+1e-9)/(PI/3))%6;
      ph.push([0,2,1,0,2,1][s]);sg.push(s%2?-1:1);const w=v[ph[k]];w[0]+=sg[k]*cos(a);w[1]+=sg[k]*sin(a);w[2]++}
    const m=v.map(w=>hypot(w[0],w[1]));if(v[0][2]!=v[1][2]||v[1][2]!=v[2][2]||max(...m)-min(...m)>1e-6*Q)return null;
    return{ph,sg,kw:m[0]/v[0][2]*abs(sin(p*PI/Q))}}
  /** copper area of one coil side, m2 (motor.py coil) */
  function coilArea(g){const d=g.outrunner?-1:1,rt=g.Rsi+d*(g.ht+g.ht2),ry=g.Rso-d*g.hsy;return(abs(ry*ry-rt*rt)/2*2*PI/g.Q-abs(ry-rt)*g.bt)/2}

  /** alike=false is em2d.py's mesh exactly. alike=true restarts the alternating diagonals at every pole and tooth, so all poles are meshed alike and sixth() holds. */
  class Machine{
    constructor(g,{stat='NO20',rot='NO20',Br=1.4,mur=1.05,kf=.95,kfr=1,h=1,tol=1e-5,alike=false}={}){
      const s=this,Q=g.Q,p=g.p,W=winding(Q,p);if(!W)throw Error('unbalanced winding');s.g=g;s.tol=tol;s.ph=W.ph;s.sg=W.sg;s.kw=W.kw;
      const t=s.t=gcd(Q,2*p),npo=s.npo=2*p/t,nq=s.nq=Q/t,span=s.span=2*PI/t;s.anti=npo%2?-1:1;
      const n=x=>max(1,rint(x/h)),d=g.outrunner?-1:1,tp=2*PI/Q,pp=PI/p,gn=g.g,Rs=g.Rsi,Rm=Rs-d*gn,Rmb=Rm-d*g.hm,Rrb=Rmb-d*g.hry;
      const R=[],TH=[],T=[],WR=[],mat=[],aux=[];s.circ=[];     // circ: [first node, nodes, block size]; a block is one pole or one tooth
      const circle=(r,th,blk)=>{const a=R.length;s.circ.push([a,th.length,blk]);for(const x of th){R.push(r);TH.push(x)}return{a,blk:alike&&blk||1e9,n:th.length,th:th.concat(th[0]+span)}};
      const id=(c,k)=>k==c.n?c.a:c.a+k;
      const tri=(c0,k0,c1,k1,c2,k2,m,x)=>{T.push(id(c0,k0),id(c1,k1),id(c2,k2));WR.push((k0==c0.n)|(k1==c1.n)<<1|(k2==c2.n)<<2);mat.push(m);aux.push(x)};
      const strip=(p,c,M,X)=>{for(let k=0;k<p.n;k++){const m=M(k),x=X?X(k):0;if(k%p.blk%2){tri(p,k,p,k+1,c,k+1,m,x);tri(p,k,c,k+1,c,k,m,x)}else{tri(p,k,p,k+1,c,k,m,x);tri(p,k+1,c,k+1,c,k,m,x)}}};
      const merge=(a,b)=>{let i=0,j=0;while(i<a.n||j<b.n){if(j==b.n||(i<a.n&&a.th[i+1]<=b.th[j+1])){tri(a,i,a,i+1,b,j,0,0);i++}else{tri(b,j,b,j+1,a,i,0,0);j++}}};
      // rotor
      const hal=g.mag=='halbach',nm=n(hal?8:10),kk=max(1,rint(n(hal?4:3)/2)),rth=[],rs=[],np=nm+2*kk;
      const add=(a,b,m,k,q)=>{const l=lin(a,b,m+1);for(let i=0;i<m;i++)rs.push([k,q]);return l.slice(0,-1)};
      for(let k=0;k<npo;k++){const a0=k*pp,e=(1-g.alpha)*pp/2;for(const x of add(0,e,kk,k,-1))rth.push(a0+x);for(const x of add(e,pp-e,nm,k,0))rth.push(a0+x);for(const x of add(pp-e,pp,kk,k,1))rth.push(a0+x)}
      const air=Rrb>6e-3||d<0?4e-3:Rrb*.5,fix=[];let prev=circle(Rrb-d*air,rth,np);fix.push(prev);
      const lay=(a,b,m,M,X)=>{for(const r of lin(a,b,m+1).slice(1)){const c=circle(r,rth,np);strip(prev,c,M,X);prev=c}};
      lay(Rrb-d*air,Rrb,n(2),()=>0);lay(Rrb,Rmb,n(3),()=>2);
      if(hal)lay(Rmb,Rm,n(3),()=>3,k=>rs[k][0]*4+2+rs[k][1]);else lay(Rmb,Rm,n(3),k=>rs[k][1]?0:3,k=>rs[k][0]*4+2);
      // air gap: two uniform circles, the band between them is re-connected as the rotor turns
      const Nb=s.Nb=max(1,rint(rint(900/h/t)/(12*npo)))*12*npo,u=[];for(let i=0;i<Nb;i++)u.push(i*span/Nb);
      s.rA=Rm+d*gn*.36;s.rB=Rm+d*gn*.64;const cA=circle(s.rA,u,Nb/npo);merge(prev,cA);s.nrot=R.length;s.nA0=cA.a;s.ntrRot=mat.length;s.nRotCirc=s.circ.length;
      const cB=circle(s.rB,u,0);s.nB0=cB.a;
      // stator, teeth centred at (k+.5) tp
      const n1=n(5),n2=n(3),n3=n(2),nt=n1+2*n2+2*n3;
      const sth=(r,b)=>{let at=asin(min(.98,g.bt/2/r));at=min(at,.93*tp/2);b=max(b,at+.12*(tp/2-at));b=min(b,tp/2-.06*(tp/2-at));const o=[];
        for(let k=0;k<nq;k++){const c=(k+.5)*tp;for(const[a,e,m]of[[-tp/2,-b,n3],[-b,-at,n2],[-at,at,n1],[at,b,n2],[b,tp/2,n3]]){const l=lin(a,e,m+1);for(let i=0;i<m;i++)o.push(c+l[i])}}return o};
      const seg=k=>{k%=nt;return k<n3?0:k<n3+n2?1:k<n3+n2+n1?2:k<n3+2*n2+n1?3:4},too=k=>floor(k/nt);
      const ao=r=>tp/2-asin(min(.95,g.bo/2/r)),full=r=>.55*(tp/2)+.45*asin(min(.98,g.bt/2/r)),rt1=Rs+d*g.ht,rt2=rt1+d*g.ht2,ry=g.Rso-d*g.hsy,Rb=g.Rso;
      prev=circle(Rs,sth(Rs,ao(Rs)),nt);merge(cB,prev);
      const slay=(m,f,M,X)=>{for(const x of lin(0,1,m+1).slice(1)){const[r,b]=f(x),c=circle(r,sth(r,b),nt);strip(prev,c,M,X);prev=c}};
      const tip=k=>{const q=seg(k);return q>0&&q<4?1:0};
      slay(n(2),x=>{const r=Rs+(rt1-Rs)*x;return[r,ao(r)]},tip);
      slay(n(2),x=>{const r=rt1+(rt2-rt1)*x,at=asin(min(.98,g.bt/2/r));return[r,ao(r)*(1-x)+x*(at+.18*(tp/2-at))]},tip);
      slay(max(3,n(abs(ry-rt2)/1.3e-3)),x=>{const r=rt2+(ry-rt2)*x;return[r,full(r)]},k=>seg(k)==2?1:4,k=>2*too(k)+(seg(k)>2?1:0));
      slay(n(3),x=>{const r=ry+(Rb-ry)*x;return[r,full(r)]},()=>1);
      slay(n(2),x=>{const r=Rb+d*min(4e-3,abs(Rb)*.4)*x;return[r,full(r)]},()=>0);fix.push(prev);
      s.nband0=mat.length;
      for(let k=0;k<Nb;k++){if(k%2){tri(cA,k,cA,k+1,cB,k+1,0,0);tri(cA,k,cB,k+1,cB,k,0,0)}else{tri(cA,k,cA,k+1,cB,k,0,0);tri(cA,k+1,cB,k+1,cB,k,0,0)}}
      const nn=s.nn=R.length,ne=s.ne=mat.length;s.R=Float64Array.from(R);s.TH=Float64Array.from(TH);s.T=Int32Array.from(T);s.WR=Uint8Array.from(WR);s.mat=Uint8Array.from(mat);
      s.b=new Float64Array(3*ne);s.c=new Float64Array(3*ne);s.D=new Float64Array(ne);s.K=new Float64Array(6*ne);s.cen=new Float64Array(2*ne);
      for(let e=0;e<ne;e++){const x=[0,0,0],y=[0,0,0];for(let i=0;i<3;i++){const k=T[3*e+i],a=TH[k]+(WR[e]>>i&1?span:0);x[i]=R[k]*cos(a);y[i]=R[k]*sin(a)}
        const A2=(x[1]-x[0])*(y[2]-y[0])-(x[2]-x[0])*(y[1]-y[0]),q=A2<0?-1:1,D=abs(A2)/2;if(!(D>1e-14))throw Error('degenerate mesh');s.D[e]=D;
        for(let i=0;i<3;i++){const j=(i+1)%3,k=(i+2)%3;s.b[3*e+i]=q*(y[j]-y[k]);s.c[3*e+i]=q*(x[k]-x[j])}
        const b=s.b,c=s.c,z=3*e,K=(i,j)=>(b[z+i]*b[z+j]+c[z+i]*c[z+j])/(4*D);s.K.set([K(0,0),K(0,1),K(0,2),K(1,1),K(1,2),K(2,2)],6*e);
        s.cen[2*e]=(x[0]+x[1]+x[2])/3;s.cen[2*e+1]=(y[0]+y[1]+y[2])/3}
      // sources: magnets, and one ampere-turn in each phase
      const num=1/(MU0*mur);s.fm=new Float64Array(nn);s.pc=[0,1,2].map(()=>new Float64Array(nn));s.nulin=new Float64Array(ne);s.nl=new Int8Array(ne);let Ac=0;for(let e=0;e<ne;e++)if(mat[e]==4)Ac+=s.D[e];Ac/=2*nq;
      for(let e=0;e<ne;e++){const m=mat[e];s.nl[e]=m==1?0:m==2?1:-1;s.nulin[e]=m==3?num:1/MU0;
        if(m==3){const pole=aux[e]>>2,side=(aux[e]&3)-2,sg=pole%2?-1:1;let a=(pole+.5)*pp,mx,my;if(g.mag=='radial')a=atan2(s.cen[2*e+1],s.cen[2*e]);mx=sg*cos(a);my=sg*sin(a);
          if(hal&&side){const ed=(pole+(side+1)/2)*pp,q=(side>0?1:-1)*sg*(d>0?-1:1);mx=-sin(ed)*q;my=cos(ed)*q}
          for(let i=0;i<3;i++)s.fm[T[3*e+i]]+=num*Br*(mx*s.c[3*e+i]-my*s.b[3*e+i])/2*(WR[e]>>i&1?s.anti:1)}
        else if(m==4){const k=aux[e]>>1,v=W.sg[k]*(aux[e]&1?1:-1)*s.D[e]/3/Ac;for(let i=0;i<3;i++)s.pc[W.ph[k]][T[3*e+i]]+=v*(WR[e]>>i&1?s.anti:1)}}
      s.tab=[nuTable(stat,kf),nuTable(rot,kfr)];
      s.fmap=new Int32Array(nn).fill(1);for(const c of fix)for(let i=0;i<c.n;i++)s.fmap[c.a+i]=-1;let nf=0;for(let i=0;i<nn;i++)if(s.fmap[i]>0)s.fmap[i]=nf++;s.nf=nf;
      s.lay=new Int32Array(nn);s.circ.forEach(([a,m],l)=>s.lay.fill(l,a,a+m));
      s.pat=new Map();s.A0=new Float64Array(nn);s.per=2*Nb/npo;s.dg=new Float64Array(nf);s.Y=new Float64Array(nf);s.x=new Float64Array(nf);s.dA=new Float64Array(nn);
      s.stk=new Int32Array(nf);s.flag=new Int32Array(nf);s.end=new Int32Array(nf)}

    /** triangles of the whole mesh with the rotor turned by `shift` band steps, and the sign each corner carries */
    conn(shift){const s=this,T=s.T.slice(),S=new Float64Array(3*s.ne);
      for(let e=0,z=0;e<s.ne;e++)for(let i=0;i<3;i++,z++){S[z]=s.WR[e]>>i&1?s.anti:1;if(e>=s.nband0&&T[z]>=s.nA0&&T[z]<s.nA0+s.Nb){const k=T[z]-s.nA0-shift,q=floor(k/s.Nb);T[z]=s.nA0+k-q*s.Nb;if(q&1)S[z]*=s.anti}}
      return{T,S}}
    /** elimination order and symbolic factor for one shift; kept, because every current level reuses it */
    pattern(shift){const s=this,hit=s.pat.get(shift);if(hit)return hit;const{ne,Nb,nf,nn,fmap}=s,{T,S}=s.conn(shift);
      const cnt=new Int32Array(nf+1);for(let e=0;e<ne;e++)for(let i=0;i<3;i++){const a=fmap[T[3*e+i]];if(a>=0)for(let j=1;j<3;j++)if(fmap[T[3*e+(i+j)%3]]>=0)cnt[a+1]++}
      for(let i=0;i<nf;i++)cnt[i+1]+=cnt[i];const raw=new Int32Array(cnt[nf]),fill=cnt.slice(0,nf);
      for(let e=0;e<ne;e++)for(let i=0;i<3;i++){const a=fmap[T[3*e+i]];if(a>=0)for(let j=1;j<3;j++){const b=fmap[T[3*e+(i+j)%3]];if(b>=0)raw[fill[a]++]=b}}
      // nested dissection on (angle, layer): cut where the cut has fewer nodes; the graph itself shows the wrap-around neighbours
      const th=new Float64Array(nf),ly=new Float64Array(nf),turn=shift*s.span/Nb;for(let i=0;i<nn;i++){const a=fmap[i];if(a>=0){th[a]=mod(s.TH[i]+(i<s.nrot?turn:0),s.span)+1e-7*s.lay[i];ly[a]=s.lay[i]+1e-3*th[a]}}
      const order=new Int32Array(nf),own=new Int32Array(nf);let tag=0,pos=nf;
      const cut=L=>{if(L.length<=6){for(let i=L.length-1;i>=0;i--)order[--pos]=L[i];return}
        let l0=1e9,l1=-1;for(const i of L){if(ly[i]<l0)l0=ly[i];if(ly[i]>l1)l1=ly[i]}const nl=l1-l0+1,key=L.length/nl>=nl?th:ly;L.sort((a,b)=>key[a]-key[b]);
        const m=L.length>>1,ta=++tag,tb=++tag;for(let i=0;i<L.length;i++)own[L[i]]=i<m?ta:tb;
        const edge=(a,b,o)=>{const E=[];for(let i=a;i<b;i++){const v=L[i];for(let q=cnt[v];q<cnt[v+1];q++)if(own[raw[q]]==o){E.push(v);break}}return E};
        const ea=edge(0,m,tb),eb=edge(m,L.length,ta),E=ea.length<eb.length?ea:eb;for(const v of E){own[v]=0;order[--pos]=v}
        const X=[],Y=[];for(const v of L)if(own[v]==ta)X.push(v);else if(own[v]==tb)Y.push(v);cut(Y);cut(X)};
      cut(Array.from({length:nf},(_,i)=>i));
      const inv=new Int32Array(nf);for(let k=0;k<nf;k++)inv[order[k]]=k;
      // upper triangle by columns, the diagonal kept apart; emap says where each element's three off-diagonal terms go
      const pn=new Int32Array(3*ne);for(let z=0;z<3*ne;z++){const a=fmap[T[z]];pn[z]=a<0?-1:inv[a]}
      const mark=new Int32Array(nf).fill(-1),at=new Int32Array(nf),Ap=new Int32Array(nf+1),Ai=new Int32Array(raw.length>>1),emap=new Int32Array(3*ne).fill(-1),head=new Int32Array(nf).fill(-1),nxt=new Int32Array(3*ne);let nz=0;
      const I=[0,0,1],J=[1,2,2];for(let e=0;e<ne;e++)for(let q=0;q<3;q++){const a=pn[3*e+I[q]],b=pn[3*e+J[q]];if(a<0||b<0)continue;const c=max(a,b);nxt[3*e+q]=head[c];head[c]=3*e+q}
      for(let c=0;c<nf;c++){for(let z=head[c];z>=0;z=nxt[z]){const q=z%3,e=z-q,r=min(pn[e+I[q]],pn[e+J[q]]);if(mark[r]!=c){mark[r]=c;at[r]=nz;Ai[nz++]=r}emap[z]=at[r]}Ap[c+1]=nz}
      const par=new Int32Array(nf),flag=s.flag,Lp=new Int32Array(nf+1);
      for(let k=0;k<nf;k++){par[k]=-1;flag[k]=k;for(let q=Ap[k];q<Ap[k+1];q++)for(let i=Ai[q];flag[i]!=k;i=par[i]){if(par[i]==-1)par[i]=k;Lp[i+1]++;flag[i]=k}}
      for(let k=0;k<nf;k++)Lp[k+1]+=Lp[k];
      const o={T,S,pn,order,Ap,Ai,nz,emap,par,Lp};s.pat.set(shift,o);return o}

    residual(P,A,f,r){const{ne,K,D,nl,nulin,tab,fmap}=this,{T,S}=P,nn=r.length;for(let i=0;i<nn;i++)r[i]=-f[i];
      for(let e=0,z=0,k=0;e<ne;e++,z+=3,k+=6){const t0=T[z],t1=T[z+1],t2=T[z+2],s0=S[z],s1=S[z+1],s2=S[z+2],a=A[t0]*s0,b=A[t1]*s1,c=A[t2]*s2;
        const k0=K[k]*a+K[k+1]*b+K[k+2]*c,k1=K[k+1]*a+K[k+3]*b+K[k+4]*c,k2=K[k+2]*a+K[k+4]*b+K[k+5]*c;let nu=nulin[e];
        if(nl[e]>=0){const N=tab[nl[e]],x=(k0*a+k1*b+k2*c)/D[e]/9*(NT-1);if(x>=NT-1)nu=N[NT-1];else{const i=x|0;nu=N[i]+(N[i+1]-N[i])*(x-i)}}
        r[t0]+=nu*k0*s0;r[t1]+=nu*k1*s1;r[t2]+=nu*k2*s2}
      let q=0;for(let i=0;i<nn;i++)if(fmap[i]>=0)q+=r[i]*r[i];return sqrt(q)}

    /** one Newton step: assemble the tangent, factor it as L D Lt (up-looking, after T. Davis's LDL), solve for -r into dA */
    step(P,A,r){const s=this,{ne,nf,K,D,nl,nulin,tab,fmap,dg,Y,x,stk,flag,end,dA}=s,{T,S,pn,emap,Ap,Ai,par,Lp,order}=P,lnz=Lp[nf];
      if(!s.Ax||s.Ax.length<P.nz)s.Ax=new Float64Array(P.nz*1.1|0);if(!s.Lx||s.Lx.length<lnz){s.Lx=new Float64Array(lnz*1.1|0);s.Li=new Int32Array(lnz*1.1|0)}const{Ax,Lx,Li}=s;Ax.fill(0);dg.fill(0);Y.fill(0);
      for(let e=0,z=0,k=0;e<ne;e++,z+=3,k+=6){const s0=S[z],s1=S[z+1],s2=S[z+2];let nu=nulin[e],K0=0,K1=0,K2=0,w=0;
        if(nl[e]>=0){const a=A[T[z]]*s0,b=A[T[z+1]]*s1,c=A[T[z+2]]*s2;K0=K[k]*a+K[k+1]*b+K[k+2]*c;K1=K[k+1]*a+K[k+3]*b+K[k+4]*c;K2=K[k+2]*a+K[k+4]*b+K[k+5]*c;
          const N=tab[nl[e]],x=(K0*a+K1*b+K2*c)/D[e]/9*(NT-1);if(x>=NT-1)nu=N[NT-1];else{const i=x|0,dn=N[i+1]-N[i];nu=N[i]+dn*(x-i);w=dn>0?2*dn*(NT-1)/9/D[e]:0}}
        const a=pn[z],b=pn[z+1],c=pn[z+2];if(a>=0)dg[a]+=nu*K[k]+w*K0*K0;if(b>=0)dg[b]+=nu*K[k+3]+w*K1*K1;if(c>=0)dg[c]+=nu*K[k+5]+w*K2*K2;
        let q=emap[z];if(q>=0)Ax[q]+=(nu*K[k+1]+w*K0*K1)*s0*s1;q=emap[z+1];if(q>=0)Ax[q]+=(nu*K[k+2]+w*K0*K2)*s0*s2;q=emap[z+2];if(q>=0)Ax[q]+=(nu*K[k+4]+w*K1*K2)*s1*s2}
      flag.fill(-1);
      for(let k=0;k<nf;k++){let top=nf;flag[k]=k;end[k]=Lp[k];for(let q=Ap[k];q<Ap[k+1];q++){let i=Ai[q],l=0;Y[i]=Ax[q];for(;flag[i]!=k;i=par[i]){stk[l++]=i;flag[i]=k}while(l>0)stk[--top]=stk[--l]}
        let d=dg[k];for(;top<nf;top++){const i=stk[top],y=Y[i],e=end[i];Y[i]=0;for(let q=Lp[i];q<e;q++)Y[Li[q]]-=Lx[q]*y;const l=y/dg[i];d-=l*y;Li[e]=k;Lx[e]=l;end[i]=e+1}
        if(!(d>0))throw Error('tangent not positive');dg[k]=d}
      for(let i=0;i<fmap.length;i++)if(fmap[i]>=0)Y[fmap[i]]=-r[i];for(let k=0;k<nf;k++)x[k]=Y[order[k]];
      for(let k=0;k<nf;k++){const v=x[k];for(let q=Lp[k];q<Lp[k+1];q++)x[Li[q]]-=Lx[q]*v}
      for(let k=nf-1;k>=0;k--){let v=x[k]/dg[k];for(let q=Lp[k];q<Lp[k+1];q++)v-=Lx[q]*x[Li[q]];x[k]=v}
      for(let k=0;k<nf;k++)Y[order[k]]=x[k];for(let i=0;i<fmap.length;i++)dA[i]=fmap[i]>=0?Y[fmap[i]]:0}

    /** I3: ampere-turns per coil of the three phases; A: starting guess. -> torque per metre, flux linkage per turn per metre, A */
    solve(shift,I3,A,tol){const s=this,P=s.pattern(shift),{nn,dA,fmap}=s,f=new Float64Array(nn);tol=tol||s.tol;let ref=0;for(let i=0;i<nn;i++){f[i]=s.fm[i]+I3[0]*s.pc[0][i]+I3[1]*s.pc[1][i]+I3[2]*s.pc[2][i];if(fmap[i]>=0)ref+=f[i]*f[i]}
      ref=sqrt(ref)+1e-30;A=Float64Array.from(A||s.A0);let A1=new Float64Array(nn),r=new Float64Array(nn),r1=new Float64Array(nn),rn=s.residual(P,A,f,r),it=0;
      while(it<40&&rn>tol*ref){s.step(P,A,r);let om=1,n1=0;for(let q=0;q<6;q++){for(let i=0;i<nn;i++)A1[i]=A[i]+om*dA[i];n1=s.residual(P,A1,f,r1);if(n1<rn*(1-.1*om))break;om*=.5}
        [A,A1]=[A1,A];[r,r1]=[r1,r];rn=n1;it++}
      s.A0=A;return{A,it,conv:rn/ref,T:s.arkkio(P,A),lam:s.linkage(A)}}
    linkage(A){return this.pc.map(c=>{let v=0;for(let i=0;i<c.length;i++)v+=c[i]*A[i];return v*this.t})}
    arkkio(P,A){const s=this;let w=0;for(let e=s.nband0;e<s.ne;e++){let bx=0,by=0;for(let i=0;i<3;i++){const z=3*e+i,a=A[P.T[z]]*P.S[z];bx+=s.c[z]*a;by-=s.b[z]*a}
        const x=s.cen[2*e],y=s.cen[2*e+1],r=hypot(x,y),d=2*s.D[e];bx/=d;by/=d;w+=(bx*x+by*y)/r*(by*x-bx*y)*s.D[e]}
      return w/(MU0*abs(s.rB-s.rA))*s.t*(s.g.outrunner?-1:1)}
    vec(l){let x=0,y=0;for(let k=0;k<3;k++){x+=2/3*l[k]*cos(2*PI/3*k);y+=2/3*l[k]*sin(2*PI/3*k)}return[hypot(x,y),atan2(y,x)]}
    /** where the magnet flux points and which way it turns, from no-load solutions at shift 0 and 15 electrical degrees on */
    findD(a,b){const s=this;a=a||s.solve(0,[0,0,0]);b=b||s.solve(s.Nb/(12*s.npo),[0,0,0],a.A);const[m,t0]=s.vec(a.lam),t1=s.vec(b.lam)[1];s.th0=t0;s.rotdir=sin(t1-t0)>0?1:-1;return s.lam0=m}
    currents(shift,NI){const ph=this.th0+this.rotdir*(this.g.p*shift*this.span/this.Nb+PI/2);return[0,1,2].map(k=>NI*cos(ph-2*PI/3*k))}
    /** The machine 60 electrical degrees later is the same machine: every tooth takes the field of a tooth some places back, every pole that of
        another pole, with a sign. Exact physics; with alike=true also exact on this mesh, but for the gap circle on the stator side (cubic interpolation). */
    sixth(A){const s=this,{Q,p}=s.g;if(s.six===undefined){s.six=null;for(let n=0;n<Q;n++)if(mod(Q-6*p*n,3*Q)==0){s.six=[n,(Q-6*p*n)/(3*Q)];break}}
      if(!s.six)return null;const[n,m]=s.six,sg=m%2?-1:1,an=q=>q%2?s.anti:1,B=new Float64Array(s.nn);
      s.circ.forEach(([a,N,blk],l)=>{
        if(blk){const by=(l<s.nRotCirc?-m:n)*blk;for(let i=0;i<N;i++){const j=i+by,q=floor(j/N);B[a+j-q*N]=sg*an(q)*A[a+i]}}
        else{const off=n*N/s.nq,v=k=>{const q=floor(k/N);return an(q)*A[a+k-q*N]};for(let i=0;i<N;i++){const x=i-off,k=floor(x+1e-9),u=x-k;
          B[a+i]=sg*(u<1e-8?v(k):-u*(u-1)*(u-2)/6*v(k-1)+(u+1)*(u-1)*(u-2)/2*v(k)-(u+1)*u*(u-2)/2*v(k+1)+(u+1)*u*(u-1)/6*v(k+2))}}});return B}
  }

  /** The work for one motor, as a generator. Each yield is a message for the page and a place to stop; `ask` is the page's live queue of [level index, position]. */
  function*job(motor,o={},ask=[]){const now=()=>performance.now(),t0=now(),g=motor.g,nf=o.nf||24,L=o.L||motor.L||.012,TM=o.TM??80,FF=o.FF||.5,h=o.h||1.4,tol=o.tol||3e-4;
    const Br=brAt(o.Br20||BR20[motor.mg]||1.4,TM),m=new Machine(g,{stat:motor.stat,rot:motor.rot,Br,h,tol,alike:!o.direct||!!o.alike}),nn=m.nn,nt=m.nband0;
    const levels=[...new Set([0,...(o.levels||[-.5,-.2,.2,.5,1])])].sort((a,b)=>a-b),z=levels.indexOf(0),NIpk=o.NIpk||60e6*coilArea(g)*FF*Math.SQRT2;
    const shift=Array.from({length:nf},(_,k)=>rint(k*m.per/nf)),six=nf%6==0&&!o.direct&&m.sixth(m.A0)?nf/6:nf;
    const f0=m.solve(0,[0,0,0]);let am=0;for(const a of f0.A)am=max(am,abs(a));
    const xy=[],tri=[],wrap=[];for(let i=0;i<nn;i++)xy.push([m.R[i]*cos(m.TH[i])*1e3,m.R[i]*sin(m.TH[i])*1e3]);for(let e=0;e<nt;e++){tri.push([m.T[3*e],m.T[3*e+1],m.T[3*e+2]]);wrap.push(m.WR[e])}
    const nul=()=>new Array(nf).fill(null);
    yield{type:'open',ms:now()-t0,F:{src:{tag:'computed',from:`solved in your browser just now: 2D finite elements with steel saturation, ${m.ne} triangles in 1/${m.t} of the machine, magnets ${Br.toFixed(2)} T at ${TM} °C, Newton residual below ${tol}`+(six<nf?`; ${six} rotor positions solved per current, the other ${nf-six} follow from the machine's 60° electrical symmetry`:'')},
      note:'layout of data/field.json, but A is Float32Array in Wb/m',A_unit:'Wb/m',Amax_Wb_per_m:1.15*am,t:m.t,span:m.span,anti:m.anti,nrot:m.nrot,step_rad:m.span/m.Nb,Q:g.Q,p:g.p,outrunner:g.outrunner,xy,tri,wrap,ntri_rotor:m.ntrRot,
      mat:Array.from(m.mat.subarray(0,nt)),coil_phase:m.ph,coil_sign:m.sg,L,NI_max:NIpk,nsolve:six,frames:levels.map(l=>({level:l,NI_pk:l*NIpk,shift,torque_Nm:nul(),lam_Wb_per_m:nul(),direct:nul(),A:nul()}))}};
    const sol=levels.map(()=>new Array(six));let last=z;
    const todo=()=>{const free=l=>sol[l].findIndex(x=>!x);if(!sol[z][0])return[z,0];if(six>1&&!sol[z][1])return[z,1];
      for(;ask.length;){const[l,k]=ask[0];if(sol[l]&&!sol[l][k%six])return[l,k%six];ask.shift();if(sol[l])last=l}
      if(free(z)>=0)return[z,free(z)];if(free(last)>=0)return[last,free(last)];                                                   // finish the level the page is using
      const c=levels.map((v,l)=>[v>0?v:.01-v+1,l]).filter(x=>free(x[1])>=0).sort((a,b)=>a[0]-b[0])[0];return c&&[c[1],free(c[1])]};
    for(let j;(j=todo());){const[l,k]=j,lv=levels[l],near=levels.map((v,i)=>[abs(v-lv),i]).filter(x=>sol[x[1]][k]).sort((a,b)=>a[0]-b[0]).map(x=>x[1]);
      let guess=sol[l][k-1]?.A;if(near.length){const a=sol[near[0]][k].A,b=near.length>1&&sol[near[1]][k].A,w=b?(lv-levels[near[0]])/(levels[near[0]]-levels[near[1]]):9;guess=a;if(abs(w)<1.6){guess=new Float64Array(nn);for(let i=0;i<nn;i++)guess[i]=a[i]+w*(a[i]-b[i])}}
      const r=l==z&&k==0?f0:m.solve(shift[k],l==z?[0,0,0]:m.currents(shift[k],lv*NIpk),guess);if(r.conv>5*tol)throw Error('no convergence');sol[l][k]=r;last=l==z?last:l;
      if(l==z&&k==1){if(nf==24)m.findD(sol[z][0],r);else m.findD()}
      const fr=[];for(let q=k,A=r.A,T=r.T,lam=r.lam;;){fr.push({k:q,A:Float32Array.from(A),torque_Nm:T*L,lam,direct:q==k});q+=six;if(q>=nf)break;A=m.sixth(A);T=m.arkkio(m.pat.get(shift[q])||m.conn(shift[q]),A);lam=m.linkage(A)}
      yield{type:'frames',l,frames:fr,newton:r.it,ms:now()-t0}}
    yield{type:'done',ms:now()-t0}}
  return{Machine,job,coilArea,winding,nuTable,brAt,BR20}}
