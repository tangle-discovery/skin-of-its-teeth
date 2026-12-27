// The land under the motors, made from the motors: nothing here is invented scenery.
//   x  heat in the walking duty (W), cool west, hot east
//   y  how far the magnets are from losing strength (tesla above the knee at 100 °C, less 0.03 T). Zero is sea level
//   h  N·m per kg: the relief, the local crest of the motors standing there
// All four fields are averages over the motors nearby, so where nobody tried anything there is open paper.
const {abs,max,min,hypot,exp,floor,sqrt,ceil}=Math,F=k=>new Float32Array(k),clamp=(x,a,b)=>max(a,min(b,x)),ss=(a,b,x)=>{x=clamp((x-a)/(b-a),0,1);return x*x*(3-2*x)};
export const LOW=114,HIGH=158,ROWS=22;      // N·m per kg: foot and top of the relief; rows of hachures from one to the other
/** the relief is stretched, and the key says so: the lower 60% of the span is gentle ground, and what lies above makes the mountain. LOW and HIGH only set the span; the page puts the best motor at HIGH */
export const rise=q=>{const t=clamp((q-LOW)/(HIGH-LOW),0,1);return .24*t+.76*max(0,(t-.60)/.31)**1.3};
export class Land{
  /** X,Y mm; show(i) counts or not; peak(i) N·m per kg; heat(i) W; shore(x) y of the waterline */
  constructor({n,X,Y,show,peak,heat,shore,box,c=150}){const x=box[0],y=box[1],w=ceil((box[2]-x)/c)+1,h=ceil((box[3]-y)/c)+1,N=w*h;let a=F(N*4);this.x=x;this.y=y;this.w=w;this.h=h;this.c=c;this.shore=shore;const A=5281/c/c;   // area of one motor in cells
    for(let i=0;i<n;i++){if(!show(i))continue;const u=(X[i]-x)/c-.5,v=(Y[i]-y)/c-.5,p=floor(u),q=floor(v);if(p<0||q<0||p>=w-1||q>=h-1)continue;const f=u-p,g=v-q,H=peak(i),k=exp(clamp((H-140)/8,-6,5)),T=heat(i);   // the better ones weigh more: it is the crest that is wanted
      for(const[o,m]of[[q*w+p,(1-f)*(1-g)],[q*w+p+1,f*(1-g)],[q*w+w+p,(1-f)*g],[q*w+w+p+1,f*g]]){const z=m*A,b=o*4;a[b]+=z;a[b+1]+=z*k;a[b+2]+=z*k*H;a[b+3]+=z*T}}
    // 1 2 1 across, then 1 2 1 down: the same as nine taps, in a third of the time
    const b1=F(N*4),blur=a=>{for(let v=0;v<h;v++)for(let u=0;u<w;u++){const o=(v*w+u)*4,l=u?o-4:o,r=u<w-1?o+4:o;for(let k=0;k<4;k++)b1[o+k]=(a[l+k]+2*a[o+k]+a[r+k])*.25}const s=w*4;for(let v=0;v<h;v++)for(let u=0;u<w;u++){const o=(v*w+u)*4,d=v?o-s:o,t=v<h-1?o+s:o;for(let k=0;k<4;k++)a[o+k]=(b1[d+k]+2*b1[o+k]+b1[t+k])*.25}return a};
    for(let r=0;r<Math.round(6*(150/c)**2);r++)blur(a);
    this.dens=F(N);this.sure=F(N);this.H=F(N);this.T=F(N);const e=F(N),known=F(N);
    for(let i=0;i<N;i++){const d=a[i*4],b=i*4;this.dens[i]=min(1,d);known[i]=ss(.10,.40,d);this.sure[i]=ss(.22,.55,d);e[i]=known[i]>0?a[b+2]/max(a[b+1],1e-9):LOW+8;this.T[i]=d>.004?a[b+3]/d:0}
    // where nobody stands the surface goes on from its neighbours and sinks slowly: no cliff where the data end, and no strokes there either
    const un=[];for(let i=0;i<N;i++)if(known[i]<1)un.push(i);const sink=(150/c)**-2*.012;
    for(let r=0;r<34;r++)for(let q=0;q<un.length;q++){const i=un[r&1?un.length-1-q:q],u=i%w,k=known[i],m=(e[u?i-1:i]+e[u<w-1?i+1:i]+e[i>=w?i-w:i]+e[i<N-w?i+w:i])/4,own=k>0?a[i*4+2]/max(a[i*4+1],1e-9):0;e[i]+=1.6*(k*own+(1-k)*(m-(m-LOW)*sink)-e[i])}
    for(let i=0;i<N;i++)this.H[i]=rise(e[i]);this.q=e;
    const co=this.coast=[],D=this.D=F(N);for(let q=box[0];q<box[2];q+=c)co.push([q,shore(q)],[q+c,shore(q+c)]);
    for(let v=0;v<h;v++)for(let u=0;u<w;u++){const px=x+(u+.5)*c,py=y+(v+.5)*c;let b=1e12;for(let k=0;k<co.length;k+=2){const s=co[k],t=co[k+1];if(abs(s[0]-px)>abs(py-s[1])+900)continue;const dx=t[0]-s[0],dy=t[1]-s[1],l=dx*dx+dy*dy||1,z=clamp(((px-s[0])*dx+(py-s[1])*dy)/l,0,1),ex=px-s[0]-dx*z,ey=py-s[1]-dy*z,q=ex*ex+ey*ey;if(q<b)b=q}b=sqrt(min(b,1e8));D[v*w+u]=py>shore(px)?b:-b}}
  /** smooth value of a field at a place, and its slope per mm */
  at(f,x,y){const{w,h,c}=this,u=clamp((x-this.x)/c-.5,0,w-1.001),v=clamp((y-this.y)/c-.5,0,h-1.001),i=floor(u),j=floor(v),p=u-i,q=v-j,o=j*w+i;return(f[o]*(1-p)+f[o+1]*p)*(1-q)+(f[o+w]*(1-p)+f[o+w+1]*p)*q}
  slope(f,x,y){const d=this.c*.6;return[(this.at(f,x+d,y)-this.at(f,x-d,y))/2/d,(this.at(f,x,y+d)-this.at(f,x,y-d))/2/d]}
  /** line pieces where a field equals v: [a,b, a,b, ...] */
  level(f,z){const{w,h,c,x,y}=this,o=[];for(let v=0;v<h-1;v++)for(let u=0;u<w-1;u++){const k=v*w+u,q=[f[k]-z,f[k+1]-z,f[k+w+1]-z,f[k+w]-z],s=q.map(t=>t>0);if(s[0]==s[1]&&s[1]==s[2]&&s[2]==s[3])continue;const P=[[u,v],[u+1,v],[u+1,v+1],[u,v+1]],m=[];for(let e=0;e<4;e++){const g=(e+1)%4;if(s[e]!=s[g]){const t=q[e]/(q[e]-q[g]);m.push([x+(P[e][0]+(P[g][0]-P[e][0])*t+.5)*c,y+(P[e][1]+(P[g][1]-P[e][1])*t+.5)*c])}}for(let e=0;e+1<m.length;e+=2)o.push(m[e],m[e+1])}return o}
  /** for the shader: distance to the waterline, relief 0..1, crowd, heat 0..1 */
  texture(lo,hi){const N=this.w*this.h,d=F(N*4);for(let i=0;i<N;i++){d[i*4]=this.D[i]/1e3;d[i*4+1]=this.H[i];d[i*4+2]=this.dens[i];d[i*4+3]=clamp((this.T[i]-lo)/(hi-lo),0,1.4)}return{x:this.x,y:this.y,c:this.c,w:this.w,h:this.h,d}}
  /** pen strokes down the slope, row under row as an engraver sets them: steep ground gets close, heavy strokes, and the side away from the light the heaviest. None where the surface is only continued.
      put(x0,y0,x1,y1,width,alpha) */
  hachures(put,box,fine=1){let k=0;const rnd=i=>{const s=Math.sin(i*127.1+11.7)*43758.5453;return s-floor(s)};let n=0;
    for(let r=1;r<ROWS;r++){const z=r/ROWS,p=this.level(this.H,z);
      for(let i=0;i<p.length;i+=2){const a=p[i],b=p[i+1],l=hypot(b[0]-a[0],b[1]-a[1]),g=this.slope(this.H,(a[0]+b[0])/2,(a[1]+b[1])/2),s=hypot(g[0],g[1])*1e3;if(s<.035)continue;const steep=ss(.05,.62,s),gap=(104-62*steep)*fine,m=floor(l/gap+rnd(k++));
        for(let q=0;q<m;q++){const u=(q+rnd(k++))/m;let x=a[0]+(b[0]-a[0])*u,y=a[1]+(b[1]-a[1])*u;if(x<box[0]||x>box[2]||y<box[1]||y>box[3])continue;const sure=this.at(this.sure,x,y);if(sure<.12)continue;const wet=this.at(this.D,x,y)<0,len=min(1e3/ROWS/s*.9,340)*(.82+.3*rnd(k++));let w0=0;
          for(let r=0;r<3;r++){const e=this.slope(this.H,x,y),t=hypot(e[0],e[1]);if(t<1e-6)break;const dx=-e[0]/t,dy=-e[1]/t;if(!r){const away=dx*.62-dy*.78;w0=(.34+1.05*steep)*(.42+.88*min(1,this.at(this.H,x,y)*1.3))*(.60+.80*max(0,away)-.22*max(0,-away))}const X=x+dx*len/3,Y=y+dy*len/3;put(x,y,X,Y,w0*(1.18-.36*r),(wet?.30:.92)*sure*(.45+.55*steep));n++;x=X;y=Y}}}}
    return n}
}
/** best-so-far motors in the order they were tried: the path the search really walked */
export function trail(order,score,ok){const n=order.length,at=new Int32Array(n);for(let i=0;i<n;i++)at[order[i]]=i;const p=[];let b=1/0;for(let k=0;k<n;k++){const i=at[k];if(ok(i)&&score[i]<b){b=score[i];p.push(i)}}return p}
