// Where every motor goes on the sheet. No drawing and no DOM here, so page/build.mjs can work the first layout out ahead of time (atlas-pack.js) with the same code.
const {PI,cos,sin,abs,max,min,hypot,floor,sqrt}=Math,clamp=(x,a,b)=>max(a,min(b,x)),F=k=>new Float32Array(k);
export const GAP=7;          // clear paper between two motors, mm
/** order in which the search tried them: the random stage first, then evolution here (workers interleaved), then the batch evolved on a second machine, in file order. No clock times were kept */
export function orderOf(ids){const k=ids.map((id,i)=>{const[a,b]=id.split(':'),[m,w]=a.split('_');return[m=='random'?0:m=='evolve'?1:2,+b,+w||0,i]});k.sort((a,b)=>a[0]-b[0]||a[1]-b[1]||a[2]-b[2]);const o=new Int32Array(ids.length);k.forEach((q,r)=>{o[q[3]]=r});return{o,random:k.filter(q=>!q[0]).length}}

/** value -> millimetres along one side of the sheet. Part ruler, part rank, so a crowd gets room; always increasing, so order is kept */
export class Scale{constructor(v,len,rank=.62,edge=0,ends=.002){const a=Float64Array.from(v).sort(),n=a.length,q=u=>{const x=u*(n-1),i=floor(x);return i>=n-1?a[n-1]:a[i]+(a[i+1]-a[i])*(x-i)};this.edge=edge;this.first=a[0];this.last=a[n-1];this.lo=q(edge?0:ends);this.hi=q(edge?1:1-ends/2);const K=64;this.x=[];this.len=len;
    const cdf=v=>{let l=0,h=n;while(l<h){const m=(l+h)>>1;a[m]<v?l=m+1:h=m}return l/n};let c0=cdf(this.lo),c1=cdf(this.hi);for(let i=0;i<=K;i++){const v=this.lo+(this.hi-this.lo)*i/K;this.x.push(((1-rank)*i/K+rank*clamp((cdf(v)-c0)/(c1-c0),0,1))*(1-2*edge)*len+edge*len)}
    for(let r=0;r<2;r++)this.x=this.x.map((x,i)=>i&&i<K?(this.x[i-1]+x*2+this.x[i+1])/4:x)}
  /** beyond the ends the ruler goes on, squeezed: the outermost motor stands 4.5% past the end */
  get s0(){const s=(this.hi-this.lo)/64;return min(.8,.045*64/max(1e-9,(this.lo-this.first)/s))}get s1(){const s=(this.hi-this.lo)/64;return min(.8,.045*64/max(1e-9,(this.last-this.hi)/s))}
  mix(o,k){this.first+=(o.first-this.first)*k;this.last+=(o.last-this.last)*k;this.lo+=(o.lo-this.lo)*k;this.hi+=(o.hi-this.hi)*k;for(let i=0;i<this.x.length;i++)this.x[i]+=(o.x[i]-this.x[i])*k}
  at(v){const K=64,u=(v-this.lo)/(this.hi-this.lo)*K;if(u<0)return this.x[0]+u*this.len/K*this.s0;if(u>=K)return this.x[K]+(u-K)*this.len/K*this.s1;const i=floor(u);return this.x[i]+(this.x[i+1]-this.x[i])*(u-i)}
  /** the value at a place: at() backwards */
  inv(p){const K=64,s=(this.hi-this.lo)/K,x=this.x;if(p<x[0])return this.lo+(p-x[0])/(this.len/K*this.s0)*s;if(p>=x[K])return this.hi+(p-x[K])/(this.len/K*this.s1)*s;let a=0,b=K;while(b-a>1){const m=(a+b)>>1;x[m]<=p?a=m:b=m}return this.lo+(a+(p-x[a])/max(1e-9,x[b]-x[a]))*s}}


/** how much of each axis is rank and how much is plain ruler */
export const RANK={heat:.5,margin:.62};
export class Lay{
  constructor(C){const n=this.n=C.id.length;this.R=F(n);for(let i=0;i<n;i++)this.R[i]=C.out[i]?C.Rsi[i]+C.g[i]+C.hm[i]+C.hry[i]:C.Rso[i];this.X=F(n);this.Y=F(n);this.tx=F(n);this.ty=F(n);this.next=new Int32Array(n);this.head=new Int32Array(1);this.fell=new Uint8Array(n);this.wet=new Uint8Array(n);this.shore=null;this.rank=F(n)}
  /** paper big enough for all of them at true size, in the proportion of the screen */
  paper(aspect,narrow){const n=this.n,A=clamp(aspect,.52,1.9),area=n*(2*37.6+GAP)**2/.50,w=this.w=sqrt(area*A),h=this.h=area/w,m=0;this.box=narrow?[-w*.075,-h*.17,w*1.075,h*1.075]:[-w*.12,-h*.16,w*1.07,h*1.045];this.edge=this.box[1]+20;return this.box}
  /** large crowds first: neighbours share pressure on a coarse net, so thousands spread in a few steps before anyone touches */
  pressure(it,k=.5){const{X,Y,n,box}=this,c=190,x0=box[0]-c*2,y0=box[1]-c*2,w=Math.ceil((box[2]-x0)/c)+3,h=Math.ceil((box[3]-y0)/c)+3,e=F(w*h),b=F(w*h),A=PI*(38+GAP/2)**2/c/c/.80;for(let q=0;q<it;q++){e.fill(0);
      for(let i=0;i<n;i++){if(this.fell[i])continue;const u=(X[i]-x0)/c-.5,v=(Y[i]-y0)/c-.5,a=floor(u),d=floor(v);if(a<0||d<0||a>=w-1||d>=h-1)continue;const f=u-a,g=v-d,o=d*w+a;e[o]+=A*(1-f)*(1-g);e[o+1]+=A*f*(1-g);e[o+w]+=A*(1-f)*g;e[o+w+1]+=A*f*g}
      for(let v=0;v<h;v++)for(let u=0;u<w;u++){const o=v*w+u,wall=x0+(u+.5)*c<-c*.6||y0+(v+.5)*c<-c*.6||x0+(u+.5)*c>this.w+c||y0+(v+.5)*c>this.h+c;e[o]=max(0,e[o]-.94)+(wall?.5:0)}
      for(let r=0;r<2;r++){for(let v=1;v<h-1;v++)for(let u=1;u<w-1;u++){const o=v*w+u;b[o]=(e[o]*4+(e[o-1]+e[o+1]+e[o-w]+e[o+w])*2+e[o-w-1]+e[o-w+1]+e[o+w-1]+e[o+w+1])/16}e.set(b)}
      for(let i=0;i<n;i++){if(this.fell[i])continue;const u=(X[i]-x0)/c-.5,v=(Y[i]-y0)/c-.5,a=floor(u),d=floor(v);if(a<1||d<1||a>=w-2||d>=h-2)continue;const f=u-a,g=v-d,o=d*w+a;const gx=(e[o+1]-e[o])*(1-g)+(e[o+w+1]-e[o+w])*g,gy=(e[o+w]-e[o])*(1-f)+(e[o+w+1]-e[o+1])*f;X[i]-=clamp(gx*c*k,-90,90);Y[i]-=clamp(gy*c*k,-90,90)}}}
  relax(pull,it){const{X,Y,tx,ty,R,n,next,fell,edge}=this,low=edge+190;let head=this.head;const cs=86;for(let q=0;q<it;q++){let tight=0,x0=1e9,y0=1e9,x1=-1e9,y1=-1e9;for(let i=0;i<n;i++){X[i]+=(tx[i]-X[i])*pull;Y[i]+=(ty[i]-Y[i])*pull;if(this.shore)this.hold(i);if(fell[i]){if(Y[i]>edge)Y[i]=edge}else if(Y[i]<low)Y[i]=low;x0=min(x0,X[i]);y0=min(y0,Y[i]);x1=max(x1,X[i]);y1=max(y1,Y[i])}
      const w=floor((x1-x0)/cs)+1,h=floor((y1-y0)/cs)+1;if(head.length<w*h)head=this.head=new Int32Array(w*h);head.fill(-1);
      for(let i=0;i<n;i++){const cx=floor((X[i]-x0)/cs),cy=floor((Y[i]-y0)/cs);for(let b=max(0,cy-1);b<=min(h-1,cy+1);b++)for(let a=max(0,cx-1);a<=min(w-1,cx+1);a++)for(let j=head[b*w+a];j>=0;j=next[j]){let dx=X[i]-X[j],dy=Y[i]-Y[j];const r=R[i]+R[j]+GAP,d2=dx*dx+dy*dy;if(d2>=r*r)continue;let d=sqrt(d2);if(r-d>GAP+.5)tight++;if(d<1e-3){dx=cos(i);dy=sin(i);d=1}const m=(r-d)/d*.5;X[i]+=dx*m;Y[i]+=dy*m;X[j]-=dx*m;Y[j]-=dy*m}
        const k=cy*w+cx;next[i]=head[k];head[k]=i}this.tight=tight;if(!pull&&!tight)break}}
  /** nobody crosses the waterline to make room: they slide along it */
  hold(i){const s=this.shoreAt(this.X[i]),r=this.R[i]+4;if(this.wet[i]){if(this.Y[i]>s-r)this.Y[i]=s-r}else if(this.Y[i]<s+r)this.Y[i]=s+r}
  shoreAt(x){const S=this.shore,u=clamp((x-S.x)/S.c,0,S.y.length-1.001),i=floor(u);return S.y[i]+(S.y[i+1]-S.y[i])*(u-i)}
  /** the waterline between the drowned and the dry as they stand now: halfway between the highest of the one and the lowest of the other, smoothed. y0: where the ruler has zero */
  fitShore(y0,k=1){const{X,Y,n,box,wet}=this,c=260,m=Math.ceil((box[2]-box[0])/c)+2,a=Array.from({length:m},()=>[[],[]]);for(let i=0;i<n;i++){const b=floor((X[i]-box[0])/c+.5);if(b>=0&&b<m)a[b][wet[i]].push(Y[i])}
    let y=F(m),w=F(m);for(let b=0;b<m;b++){const D=[],W=[];for(let q=-1;q<=1;q++)if(a[b+q]){D.push(...a[b+q][0]);W.push(...a[b+q][1])}D.sort((p,q)=>p-q);W.sort((p,q)=>q-p);const d=D[floor(D.length*.03)],e=W[floor(W.length*.03)],ok=d!=null&&e!=null;y[b]=ok?clamp((d+e)/2,y0-900,y0+900):y0;w[b]=ok?1:.06}
    for(let r=0;r<5;r++){const z=F(m),v=F(m);for(let b=0;b<m;b++){let s=0,t=0;for(let q=-1;q<=1;q++){const o=clamp(b+q,0,m-1),g=(q?1:2)*w[o];s+=y[o]*g;t+=g}z[b]=s/t;v[b]=max(w[b],.5*max(w[max(0,b-1)],w[min(m-1,b+1)]))}y=z;w=v}
    if(this.shore&&this.shore.y.length==m&&k<1)for(let b=0;b<m;b++)y[b]=this.shore.y[b]+(y[b]-this.shore.y[b])*k;return this.shore={x:box[0],c,y}}
  overlap(slack=.5){const{X,Y,R,n}=this;let m=0,c=0;for(let i=0;i<n;i++)for(let j=0;j<i;j++){if(abs(X[i]-X[j])>90)continue;const o=R[i]+R[j]-hypot(X[i]-X[j],Y[i]-Y[j]);if(o>slack){c++;m=max(m,o)}}return{pairs:c,worst:m}}
  /** who still stands for the neighbourhood when there is no room for all: `best` first (a list, best motor first), then the next best at least d away, d falling by steps.
      rank[i] = the widest spacing at which motor i is still drawn. A motor whose state is not that of most of its neighbours comes last, so a dead region looks dead. */
  ranks(best,only){const{X,Y,n,rank}=this,q=1.12;rank.fill(0);let x0=1e9,y0=1e9,x1=-1e9,y1=-1e9;for(const i of best){x0=min(x0,X[i]);y0=min(y0,Y[i]);x1=max(x1,X[i]);y1=max(y1,Y[i])}
    const kept=[];for(const d of only||Array.from({length:26},(_,l)=>86*q**(26-l))){const d2=d*d,w=floor((x1-x0)/d)+3,h=floor((y1-y0)/d)+3,H=new Int32Array(w*h).fill(-1),N=this.next,at=i=>(floor((Y[i]-y0)/d)+1)*w+floor((X[i]-x0)/d)+1,put=i=>{const k=at(i);N[i]=H[k];H[k]=i};for(const i of kept)put(i);
      for(const i of best){if(rank[i])continue;const k=at(i);let ok=true;for(let b=-w;b<=w&&ok;b+=w)for(let a=-1;a<=1&&ok;a++)for(let j=H[k+a+b];j>=0;j=N[j]){const dx=X[i]-X[j],dy=Y[i]-Y[j];if(dx*dx+dy*dy<d2){ok=false;break}}if(ok){rank[i]=d;kept.push(i);put(i)}}}
    for(const i of best)if(!rank[i])rank[i]=86}
  settle(y0=0){this.X.set(this.tx);this.Y.set(this.ty);this.shore=null;this.pressure(70,.7);this.relax(.02,30);this.fitShore(y0);this.pressure(20,.5);this.relax(.006,40);this.fitShore(y0);this.relax(0,60)}
}
