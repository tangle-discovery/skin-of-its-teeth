// The search as a country: every motor solved, drawn as its own true section at 1:1, standing where its numbers put it.
//   west to east    heat in the walking duty
//   south to north  how far its magnets are from failing; zero is sea level, so motors that would lose their magnets stand under water
//   height          N·m per kg
// Motors are pushed aside only where two would overlap; the ruled lines are pushed by the same amount, so a motor still sits between its own lines.
import {SheetGL} from './atlas-gl.js';
import {Lay,Scale,RANK,orderOf} from './atlas-lay.js';
import {Land,trail,rise,LOW,HIGH} from './atlas-land.js';
import {Sizing,evaluate,designOf as mk,WHY,MASS_NOTE} from './sizing.js';
import {raw,PAPER,INK,INK2,FAINT,RED,HEAT,pitchFor} from './ink.js';
const {PI,sin,cos,abs,max,min,hypot,exp,log,floor,round,sqrt}=Math,TAU=2*PI,clamp=(x,a,b)=>max(a,min(b,x)),ss=(a,b,x)=>{x=clamp((x-a)/(b-a),0,1);return x*x*(3-2*x)},now=()=>performance.now();
const mix1=(a,b,t)=>a+(b-a)*t;
const N1=(x,d=0)=>Number(x).toLocaleString('en-US',{maximumFractionDigits:d,minimumFractionDigits:d});
export const SLOW=60;          // everything turns 60 times slower than real
const FACE={let:'"Drawing Letter","Arial Narrow",sans-serif'};

class Letters{ // every word on the sheet, lettered once into one texture
  constructor(gl){this.gl=gl;this.cv=document.createElement('canvas');this.cv.width=2048;this.cv.height=2048;this.g=this.cv.getContext('2d');this.clear()}
  clear(){this.m=new Map();this.x=0;this.y=0;this.g.fillStyle='#000';this.g.fillRect(0,0,2048,2048);this.dirty=true}
  get(t,slant=0){const key=slant?t+'/s':t;let e=this.m.get(key);if(e)return e;const H=54,g=this.g;g.font=`38px ${FACE.let}`;const adv=g.measureText(t).width,w=Math.ceil(adv)+20+(slant?12:0);if(this.x+w>2048){this.x=0;this.y+=H}if(this.y+H>2048){this.clear();return this.get(t,slant)}
    g.lineJoin='round';g.lineWidth=11;g.strokeStyle='#0f0';g.fillStyle='#f00';g.setTransform(1,0,slant?-.28:0,1,this.x+10,this.y+40);g.strokeText(t,0,0);g.fillText(t,0,0);g.setTransform(1,0,0,1,0,0);e=[this.x/2048,this.y/2048,(this.x+w)/2048,(this.y+H)/2048,w/H,adv];this.m.set(key,e);this.x+=w+2;this.dirty=true;return e}
  flush(){if(this.dirty){this.gl.letters(this.cv);this.dirty=false}}}

export const ARRANGE=[{key:'map',name:'Heat and margin',x:'heat',y:'margin'}];
const AX={heat:{f:v=>+v.toFixed(1)+' W',steps:[10,5,2,1,.5]},margin:{f:v=>abs(v)<1e-6?'sea level':(v<0?'\u2212':'')+abs(v).toFixed(v*10%1?2:1)+' T',steps:[.2,.1,.05,.02]}};
const COOL=11.5,HOT=21;          // W at the base torque: where the ground starts to warm and where it burns

export function createAtlas(host,{data,winner=null,view,onpick=()=>{},onhover=()=>{},onchange=()=>{},inset,known=null,built=null}={}){
  const cv=document.createElement('canvas');cv.className='at-cv';cv.setAttribute('aria-hidden','true');cv.style.cssText='position:absolute;inset:0;width:100%;height:100%;display:block';host.prepend(cv);
  const S=new Sizing(data),gl=new SheetGL(cv),T=new Letters(gl),C=data.cols,n=S.n,ids=new Map(C.id.map((d,i)=>[d,i])),{o:order,random}=orderOf(C.id),F=k=>new Float32Array(k);
  const G=new Lay(C),{R,X,Y,tx,ty}=G;G.wet.set(S.demag);const ang=new Float64Array(n),hue=F(n),pop=F(n),dots=F(n*8),bins=new Int32Array(64),hShown=F(n),BASE=S.base,val={mass:S.mass,heat:S.heat,margin:S.margin,order,score:F(n)};
  for(let i=0;i<n;i++){ang[i]=(i*2.399)%TAU;if((C.Bmin[i])===undefined)throw Error('atlas.json: no Bmin')}
  { const phase=(Q,p)=>{let x=0,y=0,m=0;for(let k=0;k<Q;k++){const q=(k*p)%Q,s=floor(6*q/Q),a=TAU*q/Q-s*PI/3;x+=cos(a);y+=sin(a);m++}return Math.atan2(y,x)};
    gl.params(i=>[C.Q[i],C.p[i],C.out[i],C.mag[i],C.Rso[i],C.Rsi[i],C.g[i],C.hm[i],C.hry[i],C.hsy[i],C.bt[i],C.bo[i],C.ht[i],C.ht2[i],C.alpha[i],phase(C.Q[i],C.p[i]),C.stat[i],C.rot[i],0,0],n)}
  const st={shift:0,shiftTo:0,trail:[],ledAt:BASE,keep:-1,was:0,stale:true,knee:BASE,arr:ARRANGE[0],cut:n,leader:-1,open:-1,openK:0,hover:-1,settle:1,job:null,cold:true,hot:0,heatLo:10,heatHi:24};let sc,box,D=null,P_=F(12*256),L_=F(12*256),TT=F(12*256),sort=new Int32Array(n+1),run=true;
  const at=i=>typeof i=='number'?i:ids.get(i)??-1,win=winner!=null&&ids.has(winner)?ids.get(winner):-1;

  const OWN=[.64*BASE,BASE,1.43*BASE];
  const W0=()=>view?.W>50?view.W:host.clientWidth||innerWidth,H0=()=>view?.H>50?view.H:host.clientHeight||innerHeight;
  // ---- sizing, in slices short enough not to be felt
  const score=()=>{for(let i=0;i<n;i++)val.score[i]=S.mass[i]+S.wW*S.heat[i]+S.wC*S.cost[i]},all=(k,g)=>{S.run(k,S.len,0,n,g);score()};
  const pre=data.start,narrow=W0()<=760,P0=pre&&pre.n===n&&pre.id0===C.id[0]&&pre.id1===C.id[n-1]?pre:null;
  if(P0){S.short=P0.short;S.gear.set(P0.gear);S.J.set(P0.J);S.near=new Int16Array(n*3);for(let i=0;i<n;i++)for(let k=0;k<3;k++)S.near[i*3+k]=P0.near[k][i];S.nn=3;S.ownReady=true;S.recall(st.knee,P0.why);score()}
  else{S.shortlist(OWN,max(1,floor(n/60)));all(st.knee,S.short)}
  function work(ms){const j=st.job;if(!j)return false;const t=now(),step=j.full?12:j.own?40:200;while(j.i<n&&now()-t<ms){const b=min(n,j.i+step);if(j.own){S.own(j.i,b,OWN);j.i=b;continue}if(!j.full&&S.near&&S.ownReady)S.quick(j.knee,S.len,j.i,b);else S.run(j.knee,S.len,j.i,b,j.full?S.live:S.short);for(let i=j.i;i<b;i++)val.score[i]=S.mass[i]+S.wW*S.heat[i]+S.wC*S.cost[i];j.i=b}
    if(j.i>=n&&j.own){S.ownReady=true;st.job={knee:st.knee,i:0,full:true};return true}
    if(j.i>=n){st.knee_done=j.knee;st.job=j.full?null:st.knee!=j.knee?{knee:st.knee,i:0}:S.ownReady?{knee:st.knee,i:0,full:true}:{own:true,i:0};lead();emit();if(!j.full&&st.knee==j.knee&&(st.knee_fit??BASE)!=j.knee){st.knee_fit=j.knee;goal={...scales(),t:2.4}}}if(!j.own)aim();return true}
  function lead(){let b=-1,s=1/0;const q=st.job?.knee??st.knee;for(let i=0;i<n;i++)if(order[i]<st.cut&&S.chosen(i)&&val.score[i]<s){s=val.score[i];b=i}
    let g=null;for(let i=0;i<n;i++)if(order[i]<st.cut&&val.score[i]<s&&!S.why[i]&&C.makeable[i]&&!C.out[i]&&!S.chosen(i)){const r=S.retry(i,q);if(r.s<s){s=r.s;b=i;g=r.q}}if(g){[S.gear[b],S.J[b]]=g;const o=S.one(b,g[0],g[1],q/S.derate,{});S.L[b]=o.L;S.mass[b]=o.mass;S.heat[b]=o.heat;S.cost[b]=o.cost;S.tot[b]=o.tot;val.score[b]=s}
    const ch=b!=st.leader;if(ch){if(st.leader>=0&&st.trail[0]?.i!=st.leader&&!st.play)st.trail.unshift({i:st.leader,q:st.ledAt});st.trail=st.trail.filter(t=>t.i!=b).slice(0,3);st.leader=b;st.stale=true}st.ledAt=st.job?.knee??st.knee;if(ch)emit();return ch}
  let count=[0,0,0];const emit=()=>{count=[0,0,0];for(let i=0;i<n;i++)if(order[i]<st.cut)count[S.why[i]]++;onchange(state())};

  // ---- places
  const scales=()=>{const a=st.arr,{w,h}=st;return{x:new Scale(Array.from(val[a.x]),w,RANK[a.x]),y:new Scale(Array.from(val[a.y]),h,RANK[a.y]),w,h}};
  function frame0(){box=G.paper(st.asp||W0()/H0(),W0()<=760);st.w=G.w;st.h=G.h;sc=scales();aim();fam=null}
  function aim(){if(!sc)return;seat=null;const a=st.arr,g=G.box;for(let i=0;i<n;i++){tx[i]=sc.x.at(val[a.x][i]);ty[i]=sc.y.at(val[a.y][i])}st.settle=1;D=null}
  /** our own motor stands where its real magnets put it, not where the search found it: a guest among the crowd, for whom the neighbours move aside. Only at the torque it was built for, and only when the crowd is at rest */
  let seat=null;function sit(){if(seat||!step||!sc||st.knee!=BASE||(st.knee_done??BASE)!=BASE||st.settle>0||st.polish>0||goal)return seat;if(!D)bend();const i=step.i,[x,y]=D.at(sc.x.at(step.heat),sc.y.at(built.margin)),r0=R[i]+9,m=[];
    for(let j=0;j<n;j++){const dx=X[j]-x,dy=Y[j]-y,d=hypot(dx,dy);if(d>1100)continue;if(d<900){const k=d<1?1:sqrt(d*d+2100*(1-d/900))/max(d,1);X[j]=x+(d<1?1:dx)*k;Y[j]=y+dy*k}m.push(j)}
    for(let q=0;q<260;q++){let bad=0;for(let a=0;a<m.length;a++){const j=m[a];{const dx=X[j]-x,dy=Y[j]-y,d=hypot(dx,dy)||1,o=r0+R[j]-d;if(o>0){X[j]+=dx/d*o;Y[j]+=dy/d*o;if(o>1)bad++}}for(let b=0;b<a;b++){const l=m[b],dx=X[j]-X[l],dy=Y[j]-Y[l],w=R[j]+R[l]+5;if(abs(dx)>w||abs(dy)>w)continue;const d=hypot(dx,dy)||1,o=w-d;if(o<=0)continue;if(o>4.6)bad++;const e=o/d*.5;X[j]+=dx*e;Y[j]+=dy*e;X[l]-=dx*e;Y[l]-=dy*e}}if(q>3&&!bad)break}
    st.sent=false;sp=null;return seat={i,x,y}}
  /** at the torque the sheet was packed for, everybody knows his place: go home, do not push. True when all stand there */
  const packed=()=>P0&&st.knee==BASE&&(st.knee_done??BASE)==BASE&&st.arr.key=='map'&&st.asp==P0[narrow?'tall':'wide'].aspect?P0[narrow?'tall':'wide']:null;
  function glide(q,k){for(let i=0;i<n;i++){X[i]+=(q.x[i]*P0.unit-X[i])*k;Y[i]+=(q.y[i]*P0.unit-Y[i])*k}if(k<1)return;G.shore={x:box[0],c:260,y:Float32Array.from(q.shore)};st.settle=st.polish=0;D=fam=null;st.stale=true;st.sent=false}
  const chosen=()=>seat&&st.leader==seat.i&&!st.play&&st.knee==BASE?seat:null;
  let goal=null;function follow(dt){if(!goal)return;const k=1-exp(-dt*2.2);sc.x.mix(goal.x,k);sc.y.mix(goal.y,k);if((goal.t-=dt)<0){sc.x.mix(goal.x,1);sc.y.mix(goal.y,1);goal=null}aim()}
  function settle(){if(goal){sc.x.mix(goal.x,1);sc.y.mix(goal.y,1);goal=null;aim()}G.settle(sc.y.at(0));st.settle=0;D=null}
  // ---- how far the crowd pushed the paper: averaged displacement on a coarse net, bends the contour lines
  function bend(){const c=170,w=Math.ceil((box[2]-box[0])/c)+2,h=Math.ceil((box[3]-box[1])/c)+2,a=F(w*h*3);for(let i=0;i<n;i++){const u=floor((tx[i]-box[0])/c),v=floor((ty[i]-box[1])/c);if(u<0||v<0||u>=w||v>=h)continue;const k=(v*w+u)*3;a[k]+=X[i]-tx[i];a[k+1]+=Y[i]-ty[i];a[k+2]+=1}
    let b=a;for(let r=0;r<5;r++){const o=F(w*h*3);for(let v=0;v<h;v++)for(let u=0;u<w;u++)for(let k=0;k<3;k++){let s=0;for(let p=-1;p<=1;p++)for(let q=-1;q<=1;q++)s+=b[(clamp(v+p,0,h-1)*w+clamp(u+q,0,w-1))*3+k]*(p?1:2)*(q?1:2);o[(v*w+u)*3+k]=s/16}b=o}
    D={c,w,h,b,at(x,y){const u=clamp((x-box[0])/c-.5,0,w-1.001),v=clamp((y-box[1])/c-.5,0,h-1.001),i=floor(u),j=floor(v),f=u-i,g=v-j;let s=[0,0,.15];for(let k=0;k<3;k++)s[k]+=(b[(j*w+i)*3+k]*(1-f)+b[(j*w+i+1)*3+k]*f)*(1-g)+(b[((j+1)*w+i)*3+k]*(1-f)+b[((j+1)*w+i+1)*3+k]*f)*g;return[x+s[0]/s[2],y+s[1]/s[2]]}};D.cache=new Map()}
  // the land from the motors that stand on it. Away from the torque the gears were sized for, height is only relative: the same span from lowest to highest
  let land=null,gAge=9,ink_=F(12*4096),low=LOW,high=HIGH;
  const peak=i=>LOW+(BASE*1e3/S.mass[i]-low)/(high-low)*(HIGH-LOW);
  let grounds=0,cool=COOL,hot=HOT;function ground(quick){grounds++;const m=[];for(let i=0;i<n;i+=7)m.push(BASE*1e3/S.mass[i]);m.sort((a,b)=>a-b);const own=st.knee==BASE;if(own){let b=0;for(let i=0;i<n;i++)b=max(b,BASE*1e3/S.mass[i]);st.top=b*1.002}{const q=[];for(let i=0;i<n;i+=7)q.push(S.heat[i]);q.sort((a,b)=>a-b);const v=q[q.length>>1];if(own)st.mid=v;   // another torque brings other weather, but only three quarters of it (in the exponent), or the whole land would burn and nothing could be read
      const k=(v/(st.mid||v))**.75;cool=COOL*k;hot=HOT*k;st.sent=false}if(st.settle>0)G.fitShore(sc.y.at(0),.35);low=own?st.top*LOW/HIGH:m[floor(m.length*.004)];high=own?st.top:m[m.length-1]*1.004;
    land=new Land({n,X,Y,show:i=>order[i]<st.cut,peak,heat:i=>S.heat[i],shore:x=>G.shoreAt(x),box,c:quick?300:150});gl.ground(land.texture(cool,hot));sp=null;crest_=null;
    if(quick)gl.ink.n=0;else{let k=0;const box_=[box[0]+130,box[1]+130,box[2]-130,box[3]-130];land.hachures((a,b,c,d,w,al)=>{ink_=put(ink_,k++,[a,b,c,d,ink.r,ink.g,ink.b,al,w,0,0,0])},box_,view?.W<=760?1.35:1);gl.keep(ink_,k)}}
  let walk_=null;function walk(){if(walk_&&walk_.k==st.knee_done)return walk_.p.filter(i=>order[i]<st.cut);walk_={k:st.knee_done,p:trail(order,val.score,i=>S.chosen(i))};return walk_.p.filter(i=>order[i]<st.cut)}
  /** width of a motor on the screen, css px */
  const late=i=>.55+.95*((i*.618034)%1);
  const ringPx=()=>76*view.H/view.h;
  function contour(ax,v){const key=ax+v;let c=D.cache.get(key);if(c)return c;c=[];const K=30;for(let i=0;i<=K;i++){const u=-.16+1.24*i/K;{const g=-.24+1.40*i/K;c.push(ax=='x'?D.at(sc.x.at(v),g*sc.h):D.at(g*sc.w,sc.y.at(v)))}}D.cache.set(key,c);return c}
  /** the commonest kinds of motor and where each stands thickest: their names, once you are close enough */
  let fam=null;
  function families(){if(fam&&fam.t==st.knee_done)return fam.l;const m=new Map();for(let i=0;i<n;i++){const k=C.Q[i]+'/'+C.p[i]+'/'+C.out[i];(m.get(k)||m.set(k,[]).get(k)).push(i)}const l=[];
    for(const a of m.values()){if(a.length<9)continue;let best=-1,bc=0;const s=a.length>160?a.filter((_,k)=>k%2==0):a;for(const i of s){let c=0;for(const j of s)if(hypot(X[i]-X[j],Y[i]-Y[j])<420)c++;if(c>bc){bc=c;best=i}}let x=0,y=0,c=0;for(const j of s)if(hypot(X[best]-X[j],Y[best]-Y[j])<420){x+=X[j];y+=Y[j];c++}
      const i=a[0];l.push({x:x/c,y:y/c,n:a.length,t:`${C.Q[i]} slots, ${2*C.p[i]} poles`+(C.out[i]?', rotor outside':'')})}l.sort((a,b)=>b.n-a.n);fam={t:st.knee_done,l};return l}

  { const h=[...S.heat].filter((_,i)=>!S.why[i]).sort((a,b)=>a-b),m=h.length;if(m>9){st.heatLo=h[floor(m*.02)]*.92;st.heatHi=h[floor(m*.97)]*1.08} }
  if(P0){const q=P0[narrow?'tall':'wide'];view&&(st.asp=q.aspect);box=G.paper(q.aspect,narrow);st.w=G.w;st.h=G.h;sc=scales();aim();for(let i=0;i<n;i++){X[i]=q.x[i]*P0.unit;Y[i]=q.y[i]*P0.unit}G.shore={x:box[0],c:260,y:Float32Array.from(q.shore)};st.settle=0}else{frame0();settle()}
  lead();st.knee_done=BASE;st.job=P0?null:{own:true,i:0};
  document.fonts?.load('38px "Drawing Letter"').then(()=>{T.clear()}).catch(()=>{});

  // ---- drawing
  const put=(a,k,v)=>{if(a.length<(k+1)*12){const b=F(a.length*2);b.set(a);a=b}a.set(v,k*12);return a};const ink=raw(INK),ink2=raw(INK2),faint=raw(FAINT),red=raw(RED);
  let nl=0,nt=0,used=[];const line=(a,b,w,c,al,dash=0,s0=0,s1=0)=>{L_=put(L_,nl++,[a[0]-f.ox,a[1]-f.oy,b[0]-f.ox,b[1]-f.oy,c.r,c.g,c.b,al,w,dash,s0,s1])};
  let segs=[];const cross=b=>segs.some(q=>{let t0=0,t1=1;const dx=q[2]-q[0],dy=q[3]-q[1];for(const[p,r]of[[-dx,q[0]-b[0]+4],[dx,b[2]+4-q[0]],[-dy,q[1]-b[1]+4],[dy,b[3]+4-q[1]]]){if(abs(p)<1e-9){if(r<0)return false}else{const t=r/p;if(p<0)t0=max(t0,t);else t1=min(t1,t)}}return t0<=t1}),seg=(p,q)=>{const a=proj(p[0],p[1]),b=proj(q[0],q[1]);segs.push([a[0],a[1],b[0],b[1]])};let own=[],own2=[],num=[],lab=[],all_=[];
  const word=(t,x,y,px,o={})=>{const e=T.get(t),w=px*e[4]*1.42,h=px*1.42,ax=o.ax??.5,ay=o.ay??.5,s=proj(x,y);if(o.keep){if(s[0]<-10||s[0]>view.W+10)return false;const l=s[0]-w*ax+(o.dx||0),d=max(6-l,0)+min(view.W-6-w-l,0);o.dx=(o.dx||0)+d}const X0=s[0]-w*ax+(o.dx||0),Y0=s[1]-h*(1-ay)-(o.dy||0),bx=[X0,Y0,X0+w,Y0+h];if(s[0]<-w||s[0]>view.W+w||s[1]<-h||s[1]>view.H+h)return false;
    if(!o.force)for(const u of used)if(bx[0]<u[2]+7&&bx[2]+7>u[0]&&bx[1]<u[3]+3&&bx[3]+3>u[1])return false;if((o.a??1)<.3||!o.force&&cross(bx))return false;used.push(bx);all_.push([...bx,t]);(o.bare?own2:own).push([bx[0]+4,bx[1]+3,bx[2]-4,bx[3]-3]);const d=f.dpr;TT=put(TT,nt++,[x-f.ox,y-f.oy,w*d,h*d,e[0],e[1],e[2],e[3],(-w*ax+(o.dx||0))*d,(-h*ay+(o.dy||0))*d,o.c??0,o.a??1]);return true};
  let res=1,fs=16,fn=0;
  let f={};const proj=(x,y,z=0)=>{const m=f.vp;x-=f.ox;y-=f.oy;const w=m[3]*x+m[7]*y+m[11]*z+m[15];return[((m[0]*x+m[4]*y+m[8]*z+m[12])/w+1)/2*view.W,(1-(m[1]*x+m[5]*y+m[9]*z+m[13])/w)/2*view.H]};
  function camera(){const d=view.dpr*res,W=round(view.W*d),H=round(view.H*d),ox=view.x,oy=view.y,p=view.cam.projectionMatrix.elements,v=view.cam.matrixWorldInverse.elements,m=F(16);
    for(let c=0;c<4;c++)for(let r=0;r<4;r++){let s=0;for(let k=0;k<4;k++)s+=p[k*4+r]*v[c*4+k];m[c*4+r]=s}for(let r=0;r<4;r++)m[12+r]+=m[r]*ox+m[4+r]*oy;
    const e=view.cam.position;gl.size(W,H);f={vp:m,ox,oy,eye:[e.x-ox,e.y-oy,e.z],w:W,h:H,dpr:d,pxk:p[5]*H/2,pitch:pitchFor(view.pxPerMm)}}
  // a contour is drawn where its own neighbours leave it room: round numbers first, finer ones as you come closer
  function rules(k){const W=view.W,H=view.H,I=pad(),ft=proj(view.x,box[3]-120)[1]+15,fl=proj(box[0]+120,view.y)[0]+6;
    for(const ax of['x','y']){const key=st.arr[ax],a=AX[key],r=sc[ax],Z=a.steps,f0=Z[Z.length-1],mm=view.h/view.H;const v1=r.hi+(r.hi-r.lo)*.35;
      for(let v=Math.ceil((r.lo-(r.hi-r.lo)*.04)/f0-1e-6)*f0,c=0;v<=v1&&c<900;v+=f0,c++){v=+v.toFixed(6);if(v<0||(key=='order'&&v>n))continue;const m0=(ax=='x'?view.x:view.y),px=r.at(v);if(abs(px-m0)>reach+900)continue;
        let lv=0;while(lv<Z.length-1&&abs(v/Z[lv]-round(v/Z[lv]))>1e-6)lv++;const s=Z[lv],gap=(r.at(v+s)-r.at(v-s))/2/mm,sh=ss(ax=='x'?84:62,ax=='x'?120:92,gap);if(sh<=0)continue;
        const p=contour(ax,v);let best=null,bd=1e9;const big=lv==0||(lv==1&&gap>300);
        for(let i=0;i+1<p.length;i++){const q=p[i],u=p[i+1];if(min(q[0],u[0])<box[0]+120||max(q[0],u[0])>box[2]-120||min(q[1],u[1])<box[1]+120||max(q[1],u[1])>box[3]-120)continue;if(max(q[0],u[0])<view.x-reach||min(q[0],u[0])>view.x+reach||max(q[1],u[1])<view.y-reach||min(q[1],u[1])>view.y+reach)continue;
          line(q,u,.8,ink2,(v==0&&ax=='y'?0:.30)*k*sh);const A=proj(q[0],q[1]),B=proj(u[0],u[1]);const want=ax=='x'?max(I.t+16,ft):max(I.l+4,fl),a0=ax=='x'?A[1]:A[0],b0=ax=='x'?B[1]:B[0];const g=clamp((want-a0)/((b0-a0)||1),0,1),e=abs(a0+(b0-a0)*g-want);if(e<bd){bd=e;best=[q[0]+(u[0]-q[0])*g,q[1]+(u[1]-q[1])*g]}}
        if(best)marks.push([a.f(v),best[0],best[1],{px:13,c:2,bare:1,ax:ax=='x'?.5:0,ay:ax=='x'?0:.5,a:k*sh}])}}}
  let marks=[];const pad=()=>inset?inset():{l:14,b:20,t:14,r:14};
  // what stands on the land besides motors: ground marks only, the page writes the words
  let sp=null,camps=[];
  const tested=known?.rows?(()=>{const m=new Map();for(const r of known.rows)if(r.quantity.startsWith('Motor constant'))m.set(r.motor,r.computed/r.published-1);return[...m].map(([motor,e])=>({motor,e})).sort((a,b)=>a.e-b.e)})():[];
  // our motor with the magnet we really use: same drawing, its own solved torque, sized like all the others
  const step=(()=>{const i=built?.id==null?-1:ids.get(built.id)??-1;if(i<0||!(built.margin>0))return null;const c={};for(const k in C)c[k]=[C[k][i]];[c.T1,c.T2,c.T3]=built.T.map(v=>[v]);const g=data.mats?.mg?.indexOf(built.built);if(g>=0)c.mg=[g];const s=new Sizing({...data,cols:c});s.run(BASE,s.len,0,1,s.live);return{i,heat:s.heat[0],mass:s.mass[0]}})();
  const station=()=>W0()<=760?[sc.w*.10,box[1]*.66,sc.w*.80/21]:[sc.w*.58,box[1]*.62,sc.w*.0175];
  function places(a,mark){camps=[];const u=1/view.pxPerMm,pa=raw(PAPER),dbl=(p,q,w,c=ink,al=a)=>{line(p,q,w+2.6,pa,al*.8);line(p,q,w,c,al)};
    if(view.h>420){const w=walk(),p=w.map(i=>[X[i],Y[i]]),d=f.dpr;let l=0;   // legs between motors that really were the best so far; nothing in between was tried, so the legs are straight
      for(let i=0;i+1<p.length;i++)line(p[i],p[i+1],4,pa,a*.75);for(let i=0;i+1<p.length;i++){const m=l+hypot(p[i+1][0]-p[i][0],p[i+1][1]-p[i][1])/u;line(p[i],p[i+1],1.6,ink,a,8,l*d,m*d);seg(p[i],p[i+1]);l=m}
      const dot=(x,y,q,c,w)=>{for(let k=0;k<12;k++)line([x+q*cos(k/12*TAU),y+q*sin(k/12*TAU)],[x+q*cos((k+1)/12*TAU),y+q*sin((k+1)/12*TAU)],w,c,a)};
      for(let k=0;k<p.length;k++){const[x,y]=p[k],q=max(3.4*u,R[w[k]]+3*u);if(w[k]==st.leader)continue;dot(x,y,q,pa,4.6);dot(x,y,q,ink,1.7);camps.push([k+1,x,y,q]);const s=proj(x,y),g=max(5,q/u+2);used.push([s[0]-g,s[1]-g+7,s[0]+g,s[1]+(k?g-3:g-6)])}
      if(p.length){const[x,y]=p[0],s=8*u,b=y+max(6*u,R[w[0]]+6*u);for(const[g,h,c]of[[5,.8,pa],[1.8,1,ink]]){line([x-s,b],[x,b+s*1.5],g,c,a*h);line([x,b+s*1.5],[x+s,b],g,c,a*h);line([x+s*1.2,b],[x-s*1.2,b],g,c,a*h)}}}
    const i=st.leader,own=chosen();if(i>=0){const x=X[i],y=Y[i]+max(R[i]+4*u,9*u),s=11*u;mark(i,red,a,own?1.7:2.4);{const s=proj(X[i],Y[i]),g=max(12,R[i]/u+4);used.push([s[0]-g,s[1]-g-(own?0:14),s[0]+g,s[1]+g])}
      if(!own&&view.h>1100){const A=[x-s*.62,y],B=[x+s*.62,y],T=[x,y+s*1.1];dbl(A,B,2,red);dbl(B,T,2,red);dbl(T,A,2,red);line([x-.8*u,y+s*.42],[x+.8*u,y+s*.42],2.4,red,a)}
      // our motor: a red square round its ring, and the step from what the search found to what the real magnets give
      if(own){const e=[own.x,own.y],h=max(R[i]+max(3,4*u),8*u),d=hypot(e[0]-x,e[1]-Y[i]),c=[(e[0]-x)/d,(e[1]-Y[i])/d],o=max(R[i]+6*u,15*u),l=d-h*1.35;if(view.h>700)for(let s0=o;s0<l;s0+=11*u)dbl([x+c[0]*s0,Y[i]+c[1]*s0],[x+c[0]*min(l,s0+7*u),Y[i]+c[1]*min(l,s0+7*u)],1.7,red);seg([x,Y[i]],e);
        const q=[[-1,-1],[1,-1],[1,1],[-1,1]];for(const[w,k,g]of[[6,pa,.85],[2.8,red,1]])for(let j=0;j<4;j++){const v=q[j],z=q[(j+1)%4],m=w/2*u,tx_=Math.sign(z[0]-v[0])*m,ty_=Math.sign(z[1]-v[1])*m;line([e[0]+v[0]*h-tx_,e[1]+v[1]*h-ty_],[e[0]+z[0]*h+tx_,e[1]+z[1]*h+ty_],w,k,a*g)}
        if(ringPx()<=6.4)line([e[0]-3*u,e[1]],[e[0]+3*u,e[1]],6,red,a);const p=proj(e[0],e[1]),g=h/u+5;used.push([p[0]-g,p[1]-g,p[0]+g,p[1]+g])}
      if(st.shift>1e-5&&st.knee==BASE&&!st.play){const[x0,y0]=own?[own.x,own.y]:[X[i],Y[i]],q=BASE*1e3/S.mass[i],k=7*u,dq=q*st.shift/(1-st.shift),b=y0+max(R[i]+4*u,9*u)+s*1.5,X_=x0-34*u;   // the staff stands left of our motor, off the trail; the dashes carry its height over
        dbl([X_,b],[X_,b+dq*k+k*2],1.6);for(let j=0;j<=dq+2;j++)line([X_-3*u,b+j*k],[X_+3*u,b+j*k],1,ink,a);for(let j=-3;j<8;j+=2)line([X_+(j*4)*u,b],[X_+(j*4+4.5)*u,b],1.4,ink2,a);dbl([X_-13*u,b+dq*k],[X_+13*u,b+dq*k],2.4)}}
    // the bought motors: one stake each, a flag to the right where we said too much, to the left where too little
    if(tested.length&&view.h>700){const[x0,y0,st_]=station(),m=tested.length;dbl([x0-st_*.5,y0],[x0+(m-.5)*st_,y0],1.3);tested.forEach((q,j)=>{const x=x0+j*st_,h=19*u,l=clamp(abs(q.e)*70,1.5,min(11,st_/u*.8))*u*Math.sign(q.e||1);dbl([x,y0],[x,y0+h],1.2);for(let r=0;r<4;r++)line([x,y0+h-r*1.3*u],[x+l*(1-r*.16),y0+h-r*1.3*u-.5*u],1.5,ink,a)})}}
  /** room for a box of w x h pixels beside a mark, no farther than far pixels, at the home view: the emptiest side wins, and nothing may cover water, another box or the trail */
  function room(x,y,w,h,far,taken,u,near,water){const W=w*u,H=h*u,I=pad(),hm=A.home(),legs=walk().map(i=>[X[i],Y[i]]),pairs=legs.slice(1).map((e,i)=>[legs[i],e]),us=chosen();if(us)pairs.push([[X[us.i],Y[us.i]],[us.x,us.y]]);let b=null;for(let k=0;k<32;k++)for(let g=near;g<=far;g+=14){const a=k/32*TAU,ca=cos(a),sa=sin(a),cx=x+ca*g*u+Math.sign(ca)*min(1,abs(ca)*1.7)*W/2,cy=y+sa*g*u+Math.sign(sa)*min(1,abs(sa)*1.7)*H/2,x0=cx-W/2,x1=cx+W/2,y0=cy-H/2,y1=cy+H/2;let c=g*.006;
      const sx0=(x0-hm.x)/u+view.W/2,sx1=sx0+w,sy0=view.H/2-(y1-hm.y)/u,sy1=sy0+h;if(sx0<8||sx1>view.W-8||sy0<I.t+2||sy1>view.H-8)c+=60;for(const q of (I.keep||[]).slice(0,1))if(sx0<q[2]&&sx1>q[0]&&sy0<q[3]&&sy1>q[1])c+=40;
      for(const t of taken)if(x0<t[2]&&x1>t[0]&&y0<t[3]&&y1>t[1])c+=30;for(let i=0;i<7;i++)for(let j=0;j<4;j++){const X_=x0+W*i/6,Y_=y0+H*j/3;c+=land.at(land.dens,X_,Y_)*.35+(water?0:land.at(land.D,X_,Y_)<60?1.2:0)}
      for(const[e,g]of pairs)for(let q=0;q<=40;q++){const X_=e[0]+(g[0]-e[0])*q/40,Y_=e[1]+(g[1]-e[1])*q/40;if(X_>x0&&X_<x1&&Y_>y0&&Y_<y1)c+=1.5}
      if(!b||c<b.c)b={c,lx:ca<0?x1:x0,ly:cy,side:ca<0?-1:1,box:[x0-10*u,y0-8*u,x1+10*u,y1+8*u]}}if(!b||b.c>=30)return null;taken.push(b.box);return b}
  /** a name set letter by letter along a line on the land, in screen pixels, so it keeps its size */
  function along(t,pts,px,o={}){const p=pts.map(q=>proj(q[0],q[1])),L=[0];for(let i=1;i<p.length;i++)L.push(L[i-1]+hypot(p[i][0]-p[i-1][0],p[i][1]-p[i-1][1]));const k=px/38,sp_=px*(o.space??.16),g=[...t].map(c=>[c,T.get(c,o.slant)]),W=g.reduce((a,q)=>a+q[1][5]*k+sp_,-sp_),all=L[L.length-1];if(W>all*1.02)return false;if(o.from==null)return(o.tries||[.5,.3,.7,.1,.9,0,1]).some(from=>along(t,pts,px,{...o,from}));let x=(all-W)*o.from,d=f.dpr;const put_=[];
    for(const[c,e]of g){const w=e[5]*k,m=x+w/2;x+=w+sp_;if(c==' ')continue;let i=1;while(i<L.length-1&&L[i]<m)i++;const u=(m-L[i-1])/(L[i]-L[i-1]||1),X_=p[i-1][0]+(p[i][0]-p[i-1][0])*u,Y_=p[i-1][1]+(p[i][1]-p[i-1][1])*u,q0=max(0,i-2),q1=min(p.length-1,i+1),an=-Math.atan2(p[q1][1]-p[q0][1],p[q1][0]-p[q0][0]);if(cross([X_-w*.6,Y_-px*.6,X_+w*.6,Y_+px*.6]))return false;for(const b of used)if(X_+w*.6>b[0]-4&&X_-w*.6<b[2]+4&&Y_+px*.6>b[1]-4&&Y_-px*.6<b[3]+4)return false;if(X_<12||X_>view.W-12||Y_<pad().t+8||Y_>view.H-12)return false;for(const b of pad().keep||[])if(X_>b[0]-6&&X_<b[2]+6&&Y_>b[1]-12&&Y_<b[3]+12)return false;put_.push([X_,Y_,an,e,w])}
    for(const[X_,Y_,an,e,w]of put_){const v=view.ray(X_,Y_),h=54*k*d,W_=e[4]*54*k*d,z=(o.c??0)+4*max(1,round((((an/TAU+.5)%1+1)%1)*1000));TT=put(TT,nt++,[v.x-f.ox,v.y-f.oy,W_,h,e[0],e[1],e[2],e[3],-w*d/2-10*k*d,-h*.42,z,o.a??1]);used.push([X_-w*.6,Y_-px*.6,X_+w*.6,Y_+px*.6])}{for(const[X_,Y_,an,e,w]of put_)all_.push([X_-w*.5,Y_-px*.5,X_+w*.5,Y_+px*.5,t]);const n_=put_.length,G_=max(1,Math.ceil(n_/4));for(let i=0;i<n_;i+=G_){const q=put_.slice(i,i+G_);own.push([min(...q.map(v=>v[0]-v[4]/2))-2,min(...q.map(v=>v[1]))-px*.55,max(...q.map(v=>v[0]+v[4]/2))+2,max(...q.map(v=>v[1]))+px*.55])}}return true}
  /** the crest of the ridge behind the beach: the highest ground in each column, from where it rises to where it falls */
  let crest_=null;function crest(low=.62){if(crest_?.[low])return crest_[low];const o=[];for(let x=0;x<=sc.w;x+=260){let b=-1,y=0;const s=G.shoreAt(x);for(let q=s+500;q<s+3600;q+=120){const h=land.at(land.H,x,q)*land.at(land.sure,x,q);if(h>b){b=h;y=q}}o.push([x,y,b])}let k=0,a=0,z=0;for(let i=0;i<o.length;i++)if(o[i][2]>o[k][2])k=i;const top=o[k][2];a=z=k;while(a>0&&o[a-1][2]>top*low)a--;while(z<o.length-1&&o[z+1][2]>top*low)z++;let p=o.slice(a,z+1);for(let r=0;r<8;r++)p=p.map((q,i)=>i&&i<p.length-1?[q[0],(p[i-1][1]+q[1]*2+p[i+1][1])/4,q[2]]:q);return(crest_=crest_||{})[low]=p}
  const names=a=>{if(!land||view.h<A.home().h*.34)return;const ph=view.W<=760,px=ph?15:22,c=crest();along('the lightest motors',c,px,{a,space:.34})||along('the lightest motors',c,px-3,{a,space:.10})||along('the lightest motors',crest(.45),px-(ph?1:3),{a,space:.12,tries:[.5,.4,.6,.3]})||along('the lightest motors',crest(.45),px-3,{a,space:.06,tries:[.5,.4,.6,.3,.7]});
    const sea=[];for(let x=sc.w*(ph?.10:.42);x<=sc.w*(ph?.95:.92);x+=300)sea.push([x,G.shoreAt(x)-(ph?2100:1750)]);along('the drowned coast',sea,px,{a,slant:1,c:2,space:.30});
    const hot=[];for(let y=sc.h*.86;y>=sc.h*.22;y-=300)hot.push([sc.w*(.985)+sc.w*.02*sin(y/sc.h*5),y]);along('the hot side',hot,px,{a,c:2,space:.34})};
  /** what the two directions mean, once each, on the clear paper inside the top corners */
  const axes=a=>{if(st.arr.key!='map'||view.h<A.home().h*.55)return;const u=1/view.pxPerMm,ph=view.W<=760,px=ph?13:17,y=box[3]-120-(ph?32:37)*u;word('\u2191 harder to lose its magnets',box[0]+120+(ph?7:14)*u,y,px,{ax:0,a});word('hotter \u2192',box[2]-120-(ph?6:14)*u,y,px,{ax:1,a})};
  let shown=[];
  let reach=0;
  function draw(t){camera();gl.begin();used=[];nl=nt=0;const k=st.openK,calm=1-k,ppm=view.pxPerMm;reach=view.h*max(.62,.62*view.W/view.H)*(1+1.6*sin(min(view.tilt,1.2)))+90;
    if(!D){bend()}const far=ss(900,3600,view.h),near=1-ss(700,3000,view.h);for(const q of pad().keep||[])used.push(q);segs=[];all_=[];gl.own=own;gl.num=num=own2;own=[];own2=[];
    marks=[];gl.net(f,box,1-.55*k);gl.land(f,box,0,st.clock,mix1(.35,1,calm),near);gl.kept(f,clamp(.62+.5*view.pxPerMm/.075*.35,.7,1.5),calm*mix1(.10,.80,far));
    rules(calm*ss(420,900,view.h));
    // near front and coast: nothing tried lies beyond
    let nv=0;const ex=reach;for(let i=0;i<n;i++){if(pop[i]<=0||abs(X[i]-view.x)>ex||abs(Y[i]-view.y)>ex||(i==st.open&&k>.02&&!seat))continue;sort[nv++]=i}const own_=chosen(),home_=own_&&!(st.open==own_.i&&k>.02)&&ringPx()>6.4;if(home_)sort[nv++]=n;const Yq=i=>i==n?own_.y:Y[i];
    const s=sort.subarray(0,nv);shown=s;if(view.tilt>.01)s.sort((a,b)=>Yq(b)-Yq(a));if(P_.length<nv*12)P_=F(nv*15);
    // towards a wide box the rings thin out one by one
    const big_=(gl.free||[]).filter(b=>b[2]-b[0]>=400);const big=1;for(let q=0;q<nv;q++){const g=s[q]==n,i=g?own_.i:s[q],xi=g?own_.x:X[i],yi=g?own_.y:Y[i],o=q*12,p=g?1:pop[i],w=S.why[i],lone=i==st.open?1:1-.86*k;let fd=min(1,p*1.6)*lone*(w==1?.9:w==2?.45:1);if(big_.length){const c=proj(xi,yi);for(const b of big_){const F=clamp((b[2]-b[0])*.25,12,200),e=hypot(max(b[0]-c[0],0,c[0]-b[2]),max(b[1]-c[1],0,c[1]-b[3]))/F,q=(i*.754878)%1;fd*=clamp((e-q*.85)/.15,0,1)}}if(num.length){const c=proj(xi,yi),r=R[i]*ppm;for(const b of num)if(c[0]+r>b[0]&&c[0]-r<b[2]&&c[1]+r>b[1]&&c[1]-r<b[3]){fd*=.12;break}}P_[o]=i;P_[o+1]=xi-f.ox;P_[o+2]=yi-f.oy;P_[o+3]=max(.5,hShown[i]);P_[o+4]=ang[i]%TAU;P_[o+5]=hue[i];P_[o+6]=w==1?1:w==2?2:0;P_[o+7]=fd;P_[o+8]=big*(p<1?.25+.75*p*(2-p):1);P_[o+9]=0;P_[o+10]=w==1?0:rise(peak(i))*.8;P_[o+11]=0}
    gl.lines(f,L_,nl);nl=0;gl.specks(f,st.dots?dots:null,n,calm);gl.pucks(f,P_,nv,.9*calm*ss(260,900,view.h));gl.land(f,box,1,st.clock,calm,near);
    const mark=(i,c,a,w)=>{if(i<0)return;const big=1,r=max(R[i]+max(2.2,2.5/ppm),6.5/ppm),K=view.h<400?220:72,z=ringPx()>7?hShown[i]:0;for(let q=0;q<K;q++){const u=q/K*TAU,v=(q+1)/K*TAU;line([X[i]+r*cos(u),Y[i]+r*sin(u)],[X[i]+r*cos(v),Y[i]+r*sin(v)],w,c,a,0,0,z)}return r};
    if(calm>.01){places(calm,mark);for(const q of marks)word(q[0],q[1],q[2],q[3].px,q[3]);if(st.hover>=0)mark(st.hover,ink,calm,1.6);
      axes(calm);names(calm);for(const[k,x,y,q]of camps){const u=1/ppm,o={a:calm,bare:1};   // the number stands on whichever side of its camp is free
        [[x,y+q,.5,0,0],[x+q,y,0,.5,8],[x-q,y,1,.5,-8],[x,y-q,.5,1,0]].some(([a,b,ax,ay,dx])=>word(String(k),a,b+(ay==1?-5*u:0),13,{...o,ax,ay,dx}))}
      }
    lab=all_;T.flush();gl.lines(f,L_,nl);gl.texts(f,TT,nt)}

  const A={canvas:cv,gl_:gl,sizing:S,arrangements:ARRANGE.map(({key,name})=>({key,name})),winner:win,n,random,
    start(){run=true},stop(){run=false},get id(){return C.id},
    frame({t=0,dt=0}={}){if(!run||!view.W)return;const c0=now(),wall=clamp(t-(st.t0??t),0,.25);st.t0=t;if(dt>0){fs+=(dt*1e3-fs)*.05;if(++fn>90&&fs>24&&res>.62){res*=.82;fn=0}}const still=dt<=0||view.calm;const busy=work(st.job?.full||st.job?.own?4:7);
      if(still&&(st.job||st.settle>0||st.polish>0))st.sent=false;let hold=false;
      if(st.settle>0){if(still){   // reduced motion: the crowd finds its new places out of sight, a few milliseconds in every frame, and the sheet is drawn again when it stands
        if(goal){sc.x.mix(goal.x,1);sc.y.mix(goal.y,1);goal=null;aim()}const q=packed();if(q)glide(q,1);else{do{G.relax(.095,1);G.pressure(1,.9);st.settle-=.5/60;if((st.k=(st.k|0)+1)%20==0)G.fitShore(sc.y.at(0),.35)}while(now()-c0<14&&st.settle>0);st.polish=900;D=null;if(st.settle<=0){st.settle=0;fam=null;st.stale=true}else hold=true}}else if(packed()){follow(dt);glide(packed(),1-exp(-dt*5));if(!goal)st.settle-=dt*1.2;D=null;if(st.settle<=0){if(goal){sc.x.mix(goal.x,1);sc.y.mix(goal.y,1);goal=null;aim()}glide(packed(),1)}}else{const e=st.arrT!=null?min(1,(st.arrT+=dt)/1.1):1;follow(dt);const p=1-exp(-dt*(e<1?5:6));const t0=now();G.relax(p,1);G.pressure(1,.9);if(now()-t0<5){G.pressure(1,.8);G.relax(0,2)}st.polish=900;st.settle=max(0,st.settle-dt*(busy||goal?0:.5));D=null;if(st.settle<=0){fam=null;st.stale=true}}}
      else if(st.polish>0){for(let q=still?30:1;q>0&&st.polish>0;q--){st.polish--;if(st.polish>600&&st.polish%3==0)G.pressure(1,.5);G.relax(0,1);if(!G.tight&&st.polish<840||now()-c0>14)break}if(st.polish%20==0)D=null;if(!G.tight&&st.polish<840){st.polish=0;D=null;st.stale=true}}
      if(st.shift!=st.shiftTo){st.shift+=(st.shiftTo-st.shift)*(still?1:1-exp(-dt*5));if(abs(st.shift-st.shiftTo)<2e-5)st.shift=st.shiftTo}
      if(st.play){st.pt+=still?wall:dt;let u=clamp(st.pt/st.play,0,1);if(still)u=floor(u*12+1e-6)/12;   // reduced motion: twelve steps instead of a film
        if(round(u*n)!=st.cut)A.setCut(u);if(u>=1){st.play=0;st.keep=-1}}
      sit();gAge+=still?wall:dt;{const q=!still&&st.settle>0||st.play>0;if((st.stale&&!q)||(q&&gAge>.32)||(st.quick&&!q)){ground(q);st.quick=q;gAge=0;st.stale=false}}
      // rings open where they are wide enough to be seen as rings, the nearest to the middle of the view first, and only so many at a time; all the others stay specks
      const ring=ringPx(),cap=(view.W<=760?700:1500)*(gl.lite?.5:1),span=view.h*.72*max(1,view.W/view.H);let rc=0,fx=view.x,fy=view.y;if(st.leader>=0&&(gl.free||[]).some(b=>b[2]-b[0]>=400)){const q=chosen();fx=q?q.x:X[st.leader];fy=q?q.y:Y[st.leader]}   // something large lies on the middle of the sheet: open the rings around our motor instead
      if(ring>5.5){bins.fill(0);for(let i=0;i<n;i++){if(order[i]>=st.cut&&i!=st.keep)continue;const b=floor(hypot(X[i]-fx,Y[i]-fy)*late(i)/span*48);if(b<64)bins[b]++}let c=0,b=0;while(b<64&&c+bins[b]<=cap)c+=bins[b++];rc=(b>=64?9:b/48)*span}let moved=st.settle>0||st.play>0||st.polish>0||busy||!st.sent;
      const k=1-exp(-max(dt,0)*6);for(let i=0;i<n;i++){const on=order[i]<st.cut||i==st.keep,d=rc?hypot(X[i]-fx,Y[i]-fy)*late(i):0,v=on&&rc&&d<rc&&ring>6.4+3.2*d/span?1:0,was=pop[i];pop[i]=still?v:v>was?min(1,was+dt*2.6):v<was?max(0,was-dt*3.5):was;if(pop[i]!=was)moved=true;const L=clamp(S.L[i],2,45),h=clamp((S.heat[i]-st.heatLo)/(st.heatHi-st.heatLo),0,1);hShown[i]+=(L-hShown[i])*(still?1:k);hue[i]+=(h-hue[i])*(still?1:k)}
      if(moved){st.sent=true;for(let i=0;i<n;i++){const o=i*8;dots[o]=X[i];dots[o+1]=Y[i];dots[o+2]=(S.heat[i]-cool)/(hot-cool);dots[o+3]=rise(peak(i));dots[o+4]=S.why[i];dots[o+5]=order[i]<st.cut||i==st.keep?1-ss(.45,1,pop[i]):0}}st.dots=moved;
      // one knee speed for all of them, 60 times slowed: each rotor turns at its own gear ratio times that speed
      if(!still){const w=data.model.wrms/SLOW*dt;for(let i=0;i<n;i++)if(!S.why[i])ang[i]=(ang[i]+S.G[S.gear[i]].ratio*w)%TAU}
      st.clock=(st.clock||20)+(still?0:dt);fly(dt);A.cpu=now()-c0;const seen=view.x+','+view.y+','+view.h+','+view.tilt+','+view.W+','+view.H;if(hold&&seen==st.seen)return;st.seen=seen;draw(t)},
    /** the whole country, clear of what the page keeps for itself */
    home(){const w=box[2]-box[0],h=box[3]-box[1],I=pad(),ih=max(100,view.H-I.t-I.b),iw=max(100,view.W-(I.l+I.r)*.4),H=max(w/iw,h/ih)*view.H;return{x:(box[0]+box[2])/2,y:(box[1]+box[3])/2+(I.t-I.b)/2*H/view.H,h:H,tilt:0,yaw:0,off:[0,0]}},
    /** where the page may hang its words: the point on the land, and open paper or water close by. {key,x,y,lx,ly,side} in sheet mm */
    places(){if(!f.vp||!land)return[];const hm=A.home(),key=[view.W,view.H,round(hm.h),st.knee_done,st.leader,land===sp?.land,!!chosen()].join();if(sp&&sp.key==key)return sp.l;const u=hm.h/view.H,ph=view.W<=760,taken=[],l=[],w=walk(),i=st.leader,own=chosen();for(const j of w)taken.push([X[j]-9*u,Y[j]-9*u,X[j]+9*u,Y[j]+9*u]);if(own)taken.push([own.x-11*u,own.y-11*u,own.x+11*u,own.y+11*u]);
      const add=(key,x,y,W,H,far,near,water)=>{const o=room(x,y,W,H,far,taken,u,near,water);l.push({key,x,y,lx:o?o.lx:null,ly:o?o.ly:null,lw:W,lh:H,side:o?o.side:1})};
      {const[x,y]=own?[own.x,own.y]:i>=0?[X[i],Y[i]]:[0,0];if(i>=0)ph?add('summit',x,y,160,58,80,24):add('summit',x,y,215,64,120,28);if(own){ph?add('found',X[i],Y[i],152,24,60,18):add('found',X[i],Y[i],180,24,90,20);const mx=(X[i]+x)/2,my=(Y[i]+y)/2;ph?add('link',mx,my,122,40,46,10):add('link',mx,my,256,24,70,12)}}if(w.length>2)ph?add('trail',X[w[0]],Y[w[0]],145,24,46,22):add('trail',X[w[0]],Y[w[0]],215,64,80,24);
      if(tested.length){const[x,y,d]=station();ph?add('survey',x+d*8,y,145,24,46,24,1):add('survey',x+d*10,y,215,64,80,26,1)}ph?add('edge',-sc.w*.02,sc.h*.55,145,24,46,0):add('edge',-sc.w*.03,sc.h*.55,230,64,80,0);
      sp={land,l,key:[view.W,view.H,round(hm.h),st.knee_done,st.leader,true,!!own].join()};return l},
    /** paper to be left free for words: up to six boxes [x0,y0,x1,y1] in CSS pixels; motors and engraving fade out under them */
    clear(b=[]){gl.free=b.slice(0,6)},
    /** our own motor stands at its square, all others where they were found */
    place(i){i=at(i);if(i<0)return null;const q=step&&i==step.i&&sit();return{x:q?q.x:X[i],y:q?q.y:Y[i],r:R[i],z:hShown[i]}},height(i){return hShown[at(i)]},angle(i){return ang[at(i)]},
    pick(x,y){const q=chosen(),u=view.h/view.H;if(ringPx()<7){const i=st.leader;return i>=0&&min(hypot(X[i]-x,Y[i]-y),q?hypot(q.x-x,q.y-y):1/0)<20*u?C.id[i]:null}if(q&&hypot(q.x-x,q.y-y)<R[q.i]+6*u)return C.id[q.i];const g=max(4,18*view.h/view.H);let b=-1,bd=1e9;for(let i=0;i<n;i++){if(pop[i]<.5)continue;const d=hypot(X[i]-x,Y[i]-y)-R[i];if(d<g&&d<bd){bd=d;b=i}}return b<0?null:C.id[b]},
    setOpen(i,k){st.open=k>0?at(i):-1;st.openK=clamp(k,0,1)},
    setTorque(q){q=clamp(q,60,240);if(q==st.knee)return;st.knee=q;if(!st.job||st.job.full||st.job.own)st.job={knee:q,i:0};emit()},
    setLength(mm){S.len=mm;st.job={knee:st.knee,i:0}},
    setCut(u){st.cut=round(clamp(u,0,1)*n);st.stale=true;st.sent=false;if(!lead())emit()},
    /** from any state, also in the middle of a replay; with a motor open the page closes it first */
    replay(sec=14){st.play=max(1,sec);st.pt=0;st.hover=-1;st.keep=-1;A.setCut(0)},get replaying(){return!!st.play},stopReplay(){st.play=0;st.sent=false},
    arrange(key){const a=ARRANGE.find(q=>q.key==key);if(!a||a==st.arr)return;st.arr=a;st.arrT=0;frame0();st.settle=1.4;emit()},
    design(i){return mk(S,at(i),{knee:st.knee})},info(i){i=at(i);if(i<0)return null;const e=evaluate(S,i,{knee:st.knee}),w=S.why[i];return{...e,index:i,why:w,verdict:WHY[w],isWinner:i==win,isLeader:i==st.leader,family:`${C.Q[i]} slots, ${2*C.p[i]} poles`,outer:!!C.out[i],rotorAngle:ang[i],height:hShown[i],tried:order[i]+1,stage:order[i]<random?'random':'evolved',squeeze:w==2?S.squeeze(i,st.knee):null}},
    describe(i){const q=A.info(i);if(!q)return'';const s=`${q.family}${q.outer?', rotor outside':''}: `;return q.why==1?s+'its magnets would lose strength for good at peak current and 100 °C.':q.why==2?s+`cannot give ${N1(st.knee)} N·m in the space.`+(q.squeeze?.J?` Squeezed to ${N1(q.squeeze.L)} mm it would need ${N1(q.squeeze.J)} amperes per square millimetre.`:''):s+`${(q.mass_g/1e3).toFixed(2)} kg, ${st.knee==BASE?(st.knee/q.mass_g*1e3).toFixed(0)+' N·m per kg':'gears not resized'}, ${q.heat_W.toFixed(1)} W of heat, ${N1(q.length_mm)} mm long.`+(q.made?'':' Too fine to make as drawn.')},
    ranked(m=20){const o=[];for(let i=0;i<n;i++)if(!S.why[i]&&C.makeable[i])o.push(i);return o.sort((a,b)=>val.score[a]-val.score[b]).slice(0,m).map(i=>C.id[i])},
    /** for the key: up to this many N·m per kg the ground is gentle, above it stands the mountain */
    get gentle(){return low+.60*(high-low)},
    /** the summit's staff, in CSS pixels */
    coast(){const i=st.leader,q=chosen();return f.vp&&i>=0?proj(q?q.x:X[i],(q?q.y:Y[i])+R[i]+20/view.pxPerMm):null},
    /** the summit if our machine weighed the share q less: a surveyor's staff, one tick to 1 N·m per kg, old height dashed, new height solid. Returns pixels between the two, null away from the torque the gears were sized for */
    shiftCoast(q=0,snap=false){st.shiftTo=clamp(q,0,.3);if(snap)st.shift=st.shiftTo;if(!q)return 0;if(st.knee!=BASE||st.leader<0)return null;const v=BASE*1e3/S.mass[st.leader];return 7*v*st.shiftTo/(1-st.shiftTo)},
    /** for the test: motors on the wrong side of the drawn waterline */
    check(){let wrong=0,dead=0;for(let i=0;i<n;i++){const d=S.why[i]==1;dead+=d;wrong+=(Y[i]<G.shoreAt(X[i]))!=d}let gap=1/0;if(seat)for(let i=0;i<n;i++)gap=min(gap,hypot(X[i]-seat.x,Y[i]-seat.y)-R[i]-R[seat.i]);return{wrong,dead,n,seat:seat&&[round(seat.x),round(seat.y)],gap}},
    /** for the test: how many label boxes touch another or a surveyed line; how much is drawn */
    labels(){let hit=0;const b=lab;for(let i=0;i<b.length;i++)for(let j=0;j<i;j++)if(b[i][4]!=b[j][4]&&b[i][0]<b[j][2]&&b[i][2]>b[j][0]&&b[i][1]<b[j][3]&&b[i][3]>b[j][1])hit++;return{words:[...new Set(b.map(q=>q[4]))],touching:hit,onLines:b.filter(q=>cross([q[0]+4,q[1]+4,q[2]-4,q[3]-4])).map(q=>q[4]),rings:shown.length,specks:n,strokes:gl.ink.n,lines:nl,letters:nt,grounds,res,polish:st.polish|0,job:!!st.job}},
    lite(on=true){gl.lite=on;res=on?.6:1},
    state,attach,overlap:()=>G.overlap(),get box(){return box}};
  function state(){return{knee:st.knee,leader:st.leader<0?null:C.id[st.leader],cut:st.cut,n,random,works:count[0],demag:count[1],noFit:count[2],arrangement:st.arr.key,busy:!!st.job,replaying:!!st.play}}

  // ---- hands: pan, pinch, wheel, keys, with inertia. Only while view.mode=='sheet'
  let vel=[0,0],zv=null,hold=false,keys={};
  const lim=()=>{const h=A.home().h;return[70,h*1.12]},bound=()=>{view.x=clamp(view.x,box[0],box[2]);view.y=clamp(view.y,box[1],box[3])},lean=h=>{const H=A.home().h;return .5*ss(H*.95,H*.35,h)*ss(60,170,h)+0};
  function fly(dt){if(view.mode!='sheet'||view.fl)return;let ch=false;
    if(zv){const p=zv,h=exp(log(view.h)+(log(p.h)-log(view.h))*(dt>0?1-exp(-dt*11):1)),a=view.ray(p.x,p.y);view.h=h;view.tilt=lean(h);view.sync();const b=view.ray(p.x,p.y);view.x+=a.x-b.x;view.y+=a.y-b.y;if(abs(log(p.h/h))<.002)zv=null;ch=true}
    const K=(keys.ArrowRight?1:0)-(keys.ArrowLeft?1:0),J=(keys.ArrowUp?1:0)-(keys.ArrowDown?1:0);if(K||J){vel[0]+=(K*view.h*1.1-vel[0])*min(1,dt*8);vel[1]+=(J*view.h*1.1-vel[1])*min(1,dt*8)}
    if(!hold&&(abs(vel[0])+abs(vel[1]))>view.h*.004){view.x+=vel[0]*dt;view.y+=vel[1]*dt;const e=exp(-dt*(K||J?0:3.4));vel[0]*=e;vel[1]*=e;ch=true}
    if(ch){bound();view.sync()}}
  const zoomTo=(h,x,y)=>{const[a,b]=lim();zv={h:clamp(h,a,b),x,y}};
  function attach(el){const P=new Map();let mv=0,t0=0,pin=null,last=0;el.style.touchAction='none';const loc=e=>{const r=el.getBoundingClientRect();return[e.clientX-r.left,e.clientY-r.top]},on=()=>view.mode=='sheet';
    el.addEventListener('pointerdown',e=>{if(!on())return;view.stop?.();P.set(e.pointerId,loc(e));mv=0;t0=now();pin=null;hold=true;vel=[0,0];last=t0;try{el.setPointerCapture(e.pointerId)}catch{}});
    el.addEventListener('pointermove',e=>{if(!on())return;const q=P.get(e.pointerId),c=loc(e);if(!q){if(e.pointerType=='mouse'){const r=view.ray(...c),h=at(A.pick(r.x,r.y)??-1);if(h!=st.hover){st.hover=h;onhover(h<0?null:A.info(h));el.style.cursor=h<0?'grab':'pointer'}}return}
      mv+=abs(c[0]-q[0])+abs(c[1]-q[1]);const t=now();if(P.size==1&&mv>6){const a=view.ray(...q),b=view.ray(...c),dt=max(.004,(t-last)/1e3),dx=a.x-b.x,dy=a.y-b.y;view.x+=dx;view.y+=dy;const k=min(1,dt*18);vel[0]+=(dx/dt-vel[0])*k;vel[1]+=(dy/dt-vel[1])*k;bound();view.sync();last=t}
      P.set(e.pointerId,c);if(P.size==2){mv=99;const[a,b]=[...P.values()],d=hypot(a[0]-b[0],a[1]-b[1]),m=[(a[0]+b[0])/2,(a[1]+b[1])/2];if(pin){const g=view.ray(...pin.m);const[l,u]=lim();view.h=clamp(view.h*pin.d/d,l,u);view.tilt=lean(view.h);view.sync();const r=view.ray(...m);view.x+=g.x-r.x;view.y+=g.y-r.y;bound();view.sync()}pin={d,m};vel=[0,0]}});
    const up=e=>{if(!P.has(e.pointerId))return;const c=P.get(e.pointerId),tap=P.size==1&&mv<=8&&now()-t0<650&&e.type=='pointerup';P.delete(e.pointerId);pin=null;hold=P.size>0;if(now()-last>90)vel=[0,0];if(tap&&on()){const r=view.ray(...c),i=A.pick(r.x,r.y);if(i!=null){vel=[0,0];zv=null;st.hover=-1;onpick(A.info(i))}else if(ringPx()<9)zoomTo(view.h*.36,...c)}};
    el.addEventListener('pointerup',up);el.addEventListener('pointercancel',up);
    el.addEventListener('wheel',e=>{if(!on())return;const out=e.deltaY>0,[,b]=lim();if(out&&view.h>=b*.97&&!e.ctrlKey)return;e.preventDefault();view.stop?.();const k=e.deltaMode?18:1;zoomTo((zv?zv.h:view.h)*exp(clamp(e.deltaY*k,-160,160)*(e.ctrlKey?.01:.0022)),...loc(e))},{passive:false});
    el.addEventListener('dblclick',e=>{if(on())zoomTo(view.h*.4,...loc(e))});
    el.addEventListener('keydown',e=>{if(!on())return;if(e.key.startsWith('Arrow')){keys[e.key]=1;e.preventDefault();if(view.calm){const s=view.h*.2;view.x+=s*((e.key=='ArrowRight')-(e.key=='ArrowLeft'));view.y+=s*((e.key=='ArrowUp')-(e.key=='ArrowDown'));bound();view.sync()}}else if(e.key=='+'||e.key=='='||e.key=='-'){zoomTo((zv?zv.h:view.h)*(e.key=='-'?1.45:.69),view.W/2,view.H/2);e.preventDefault()}else if(e.key=='Enter'){const i=A.pick(view.x,view.y);if(i!=null)onpick(A.info(i))}else if(e.key=='Home'||e.key=='0'){view.to(A.home(),1.2);e.preventDefault()}});
    el.addEventListener('keyup',e=>{delete keys[e.key]});el.addEventListener('blur',()=>{keys={}})}
  return A}
export {WHY,MASS_NOTE};
