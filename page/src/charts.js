import {h,fmt} from './util.js';
const NS='http://www.w3.org/2000/svg';export const s=(t,a={},...k)=>{const e=document.createElementNS(NS,t);for(const i in a)if(a[i]!=null)e.setAttribute(i,a[i]);e.append(...k);return e};
export const nice=(a,b,n=4)=>{const r=(b-a)||1,p=10**Math.floor(Math.log10(r/n)),q=r/n/p,st=(q<1.5?1:q<3?2:q<7?5:10)*p,o=[];for(let v=Math.ceil(a/st-1e-9)*st;v<=b+st*1e-6;v+=st)o.push(+v.toPrecision(12));return o};
/** strip chart with one cursor that can be dragged. series:[{name,y,color}] */
export function strip(el,{x,series,unit,title,xlab,limit,onseek,xfmt}){el.replaceChildren();const W=el.clientWidth||320,H=el.clientHeight||96,l=36,r=8,t=20,b=18;
  const all=series.flatMap(q=>q.y);let lo=Math.min(...all),hi=Math.max(...all);if(limit!=null&&limit<hi*1.6)hi=Math.max(hi,limit);if(lo>0&&lo<hi*.4)lo=0;const pad=(hi-lo)*.06||1;hi+=pad;if(lo<0)lo-=pad;const X=v=>l+(v-x[0])/(x[x.length-1]-x[0])*(W-l-r),Y=v=>H-b-(v-lo)/(hi-lo)*(H-t-b);
  const g=s('svg',{width:W,height:H,viewBox:`0 0 ${W} ${H}`,role:'slider',tabindex:0,'aria-label':title+', drag to move through time','aria-valuemin':fmt(x[0],2),'aria-valuemax':fmt(x[x.length-1],2),'aria-valuenow':fmt(x[0],2)});
  g.append(s('text',{x:0,y:13,class:'ct'},title+', '+unit));for(const v of nice(lo,hi,2))g.append(s('line',{x1:l,x2:W-r,y1:Y(v),y2:Y(v),class:v==0?'c0':'cg'}),s('text',{x:l-5,y:Y(v)+4,class:'cx','text-anchor':'end'},fmt(v,2)));
  const XT=nice(x[0],x[x.length-1],4);for(const v of XT)g.append(s('text',{x:Math.min(X(v),W-r-12),y:H-4,class:'cx','text-anchor':'middle'},fmt(v,2)+(v==XT[XT.length-1]?' '+xlab:'')));
  if(limit!=null&&limit<=hi)g.append(s('line',{x1:l,x2:W-r,y1:Y(limit),y2:Y(limit),class:'cl'}),s('text',{x:W-r,y:Y(limit)-3,class:'cx','text-anchor':'end'},'limit '+fmt(limit,0)));
  for(const q of series)g.append(s('path',{d:'M'+q.y.map((v,i)=>X(x[i]).toFixed(1)+' '+Y(v).toFixed(1)).join('L'),stroke:q.color,class:'cs'}));
  if(series.length>1){const k=h('div',{class:'key'},series.map(q=>h('span',{},h('i',{style:'background:'+q.color}),q.name)));el.append(k)}
  const cur=s('line',{y1:t,y2:H-b,class:'cu'}),dots=series.map(q=>s('circle',{r:4,fill:q.color,class:'cd'}));g.append(cur,...dots);el.append(g);
  const seek=e=>{const R=g.getBoundingClientRect(),u=Math.max(0,Math.min(1,(e.clientX-R.left-l)/(W-l-r)));onseek(x[0]+u*(x[x.length-1]-x[0]))};
  g.style.touchAction='pan-y';g.addEventListener('pointerdown',e=>{g.setPointerCapture(e.pointerId);seek(e)});g.addEventListener('pointermove',e=>{if(e.buttons)seek(e)});let now=x[0];
  g.addEventListener('keydown',e=>{const d={ArrowRight:1,ArrowLeft:-1}[e.key];if(d){e.preventDefault();const S=x[x.length-1]-x[0];onseek(x[0]+(((now-x[0])/S+d*.02+1)%1)*S)}});
  let li=-1;return v=>{now=v;const px=X(v);cur.setAttribute('x1',px);cur.setAttribute('x2',px);dots.forEach((d,i)=>{d.setAttribute('cx',px);d.setAttribute('cy',Y(samp(x,series[i].y,v)))});const k=Math.round(v*50);if(k!=li){li=k;g.setAttribute('aria-valuenow',fmt(v,2))}}}
export function samp(x,y,v){if(!y||!y.length)return null;let a=0,b=x.length-1;if(v<=x[0])return y[0];if(v>=x[b])return y[b];while(b-a>1){const m=(a+b)>>1;x[m]<=v?a=m:b=m}return y[a]+(y[b]-y[a])*(v-x[a])/(x[b]-x[a])}

/** a word beside its own line, where it touches no line, no other word and stays in the frame. lines: point lists in px; on: the line it names */
function word(g,t,cls,on,lines,box,taken,px=15,near=6){const w=t.length*px*.5+4,h=px,B=[];for(const[x,y,far=0]of on)for(const up of[1,0])for(const f of[0,.5,1]){const x0=x-w*f,y0=up?y-h-5:y+5;if(x0<box[0]+3||x0+w>box[2]-3||y0<box[1]-2||y0+h>box[3]-2)continue;let c=taken.some(q=>x0<q[2]+6&&x0+w>q[0]-6&&y0<q[3]+3&&y0+h>q[1]-3)?50:far;
    for(const L of lines)for(const p of L)if(p[0]>x0-3&&p[0]<x0+w+3){const d=p[1]<y0-1?y0-p[1]:p[1]>y0+h+1?p[1]-y0-h:-9;if(d<0)c+=4;else if(L!=on&&d<near)c+=.4}
    B.push([c+(up?0:.3),x0,y0])}
  B.sort((a,b)=>a[0]-b[0]);const q=B[0];if(!q||q[0]>=4)return;taken.push([q[1],q[2],q[1]+w,q[2]+h]);g.append(s('text',{x:q[1]+2,y:q[2]+h-3,class:cls},t))}
/** What is asked of the motor, between what it can give one way and the other. Both limits run all the way across, so the band narrows where the joint turns fast.
 *  o={x,asked,up,down,fresh:{up,down},least:{at,ratio},names:{asked,low},xlab,label,onseek}; up and down are both positive. Returns the playhead */
export function gap(el,o){el.replaceChildren();const{x,asked,up,down,fresh,least}=o,W=el.clientWidth||320,H=el.clientHeight||120,l=32,r=6,t=6,b=17,neg=y=>y.map(v=>-v),dn=neg(down),fd=fresh&&neg(fresh.down),hi=Math.max(...asked,...up,...(fresh?.up||[]))*1.03,lo=Math.min(...asked,...dn,...(fd||[]))*1.03,x1=x[x.length-1];
  const X=v=>l+(v-x[0])/(x1-x[0])*(W-l-r),Y=v=>H-b-(v-lo)/(hi-lo)*(H-t-b),P=y=>y.map((v,i)=>X(x[i]).toFixed(1)+' '+Y(v).toFixed(1)),D=y=>'M'+P(y).join('L'),pt=y=>y.map((v,i)=>[X(x[i]),Y(v)]),g=s('svg',{width:W,height:H,viewBox:`0 0 ${W} ${H}`,role:'slider',tabindex:0,'aria-label':o.label,'aria-valuemin':fmt(x[0],2),'aria-valuemax':fmt(x1,2),'aria-valuenow':fmt(x[0],2)});
  g.append(s('path',{class:'gf',d:D(up)+'L'+P(dn).reverse().join('L')+'Z'}));
  for(const v of nice(lo,hi,4))g.append(s('line',{x1:l,x2:W-r,y1:Y(v),y2:Y(v),class:v==0?'c0':'cg'}),s('text',{x:l-5,y:Math.max(11,Y(v)+4),class:'cx','text-anchor':'end'},fmt(v,0)));
  const XT=nice(x[0],x1,4);for(const v of XT)g.append(s('text',{x:Math.min(X(v),W-r-12),y:H-3,class:'cx','text-anchor':'middle'},fmt(v,2)+(v==XT[XT.length-1]?' '+o.xlab:'')));
  if(fresh)g.append(s('path',{class:'gn',d:D(fresh.up)}),s('path',{class:'gn',d:D(fd)}));
  g.append(s('path',{class:'gl2',d:D(up)}),s('path',{class:'gl2',d:D(dn)}),s('path',{class:'cs',stroke:'var(--ink)',d:D(asked)}));
  const A0=pt(asked),U0=pt(up),N0=pt(dn),lines=[A0,U0,N0,...(fresh?[pt(fresh.up),pt(fd)]:[])],bx=[l,t,W-r,H-b],tk=[],lim=(v,a)=>a<0?-samp(x,down,v):samp(x,up,v);
  // a buzz on top of what is asked, drawn larger than it is: o.buzz={t,rip,k,label}
  if(o.buzz){const q=o.buzz,Z=q.t.map((v,i)=>[X(v),Y(samp(x,asked,v)+(i%2?1:-1)*q.rip[i]*q.k)]);g.append(s('path',{class:'bz',d:'M'+Z.map(p=>p.map(v=>v.toFixed(1)).join(' ')).join('L')}));{const t0=q.t[0],t1=q.t[q.t.length-1],low=H<=100;g.append(s('text',{x:X(t0+(t1-t0)*(low?.24:.5)),y:low?Y(0)+15:Y(-42),class:'bw','text-anchor':'middle'},low?q.brief:q.label))}}
  // where the two come closest
  if(least){const p=X(least.at),a=samp(x,asked,least.at),y0=Y(a),y1=Y(lim(least.at,a)),V=[],on=[];for(let q=0;q<=8;q++){const y=y0+(y1-y0)*q/8;V.push([p,y]);for(const f of[5,14,26,40,56])for(const e of[0,18])on.push([p+f,y+e,f/30+e/7],[p-f,y+e,f/30+e/7])}for(let y=t;y<H-b;y+=8)V.push([p,y]);
    g.append(s('path',{class:'gt',d:`M${p} ${y0}V${y1}M${p-4} ${y0}h8M${p-4} ${y1}h8`}));lines.push(V);word(g,o.times(least.ratio),'gx',on,lines,bx,tk,H>100?18:15,H>100?6:2)}
  if(H>100){word(g,o.names.asked,'cq',A0,lines,bx,tk);word(g,o.names.low,'cg2',U0,lines,bx,tk)}
  const cur=s('line',{y1:t,y2:H-b,class:'cu'}),A=s('circle',{r:4,class:'cd',fill:'var(--ink)'}),B=s('circle',{r:4,class:'cd',fill:'var(--blue)'});g.append(cur,A,B);el.append(g);
  const seek=e=>{const q=g.getBoundingClientRect(),u=Math.max(0,Math.min(1,(e.clientX-q.left-l)/(W-l-r)));o.onseek(x[0]+u*(x1-x[0]))};let now=x[0],li=-1;
  g.style.touchAction='pan-y';g.addEventListener('pointerdown',e=>{g.setPointerCapture(e.pointerId);seek(e)});g.addEventListener('pointermove',e=>{if(e.buttons)seek(e)});g.addEventListener('keydown',e=>{const d={ArrowRight:1,ArrowLeft:-1}[e.key];if(d){e.preventDefault();const S=x1-x[0];o.onseek(x[0]+(((now-x[0])/S+d*.02+1)%1)*S)}});
  return v=>{now=v;const p=X(v),a=samp(x,asked,v),q=lim(v,a);cur.setAttribute('x1',p);cur.setAttribute('x2',p);A.setAttribute('cx',p);A.setAttribute('cy',Y(a));B.setAttribute('cx',p);B.setAttribute('cy',Y(q));const j=Math.round(v*50);if(j!=li){li=j;g.setAttribute('aria-valuenow',fmt(v,2));g.setAttribute('aria-valuetext',`${fmt(v,2)} s, asked ${fmt(Math.abs(a),0)}, can give ${fmt(Math.abs(q),0)} newton metres`)}o.read?.(Math.abs(a),Math.abs(q))}}
/** The same against speed: the limit falls as the joint turns faster. Right of the middle the motor drives, left of it brakes. The loop is one cycle of the movement.
 *  o={speed,cases:{low,fresh},w,asked,x,names,label} */
export function loop(el,o){el.replaceChildren();const W=el.clientWidth||320,H=el.clientHeight||120,l=32,r=8,t=6,b=17,{speed,cases}=o,m=o.w.map((w,i)=>[w*o.asked[i]<0?-Math.abs(w):Math.abs(w),Math.abs(o.asked[i])]),mx=Math.min(speed[speed.length-1],Math.max(8,...m.map(q=>Math.abs(q[0])))*1.12),n=speed.findIndex(v=>v>=mx)+1||speed.length,hi=Math.max(...cases.fresh.drive_Nm,...cases.fresh.brake_Nm)*1.03;
  const X=v=>l+(Math.max(-mx,Math.min(mx,v))+mx)/(2*mx)*(W-l-r),Y=v=>H-b-v/hi*(H-t-b),g=s('svg',{width:W,height:H,viewBox:`0 0 ${W} ${H}`,role:'img','aria-label':o.label}),side=(c,k,d)=>speed.slice(0,n).map((v,i)=>X(d*v).toFixed(1)+' '+Y(c[k][i]).toFixed(1)),line=c=>'M'+side(c,'brake_Nm',-1).reverse().join('L')+'M'+side(c,'drive_Nm',1).join('L');
  const lp='M'+m.map(q=>X(q[0]).toFixed(1)+' '+Y(q[1]).toFixed(1)).join('L')+'Z';g.append(s('path',{class:'gf','fill-rule':'evenodd',d:'M'+side(cases.low,'brake_Nm',-1).reverse().join('L')+'L'+side(cases.low,'drive_Nm',1).join('L')+`L${X(mx)} ${Y(0)}L${X(-mx)} ${Y(0)}Z`+lp}));
  for(const v of nice(0,hi,3))g.append(s('line',{x1:l,x2:W-r,y1:Y(v),y2:Y(v),class:v==0?'c0':'cg'}),s('text',{x:l-5,y:Math.max(11,Y(v)+4),class:'cx','text-anchor':'end'},fmt(v,0)));g.append(s('line',{x1:X(0),x2:X(0),y1:t,y2:H-b,class:'cg'}));
  g.append(s('text',{x:W-r,y:H-3,class:'cx','text-anchor':'end'},'rad/s'));for(const v of nice(-mx,mx,W>340?6:4))if(X(v)<W-r-44)g.append(s('text',{x:X(v),y:H-3,class:'cx','text-anchor':'middle'},fmt(Math.abs(v),0)));
  g.append(s('path',{class:'gn',d:line(cases.fresh)}),s('path',{class:'gl2',d:line(cases.low)}),s('path',{class:'cs',stroke:'var(--ink)',d:lp}));
  {const pt=(k,d)=>speed.slice(0,n).map((v,i)=>[X(d*v),Y(cases.low[k][i])]),A0=m.map(q=>[X(q[0]),Y(q[1])]),L0=[...pt('brake_Nm',-1).reverse(),...pt('drive_Nm',1)],bx=[l,t,W-r,H-b],tk=[],hh=Y(hi*.42);for(const[e,x0,w]of[['start',l+5,46],['end',W-r-4,46]]){g.append(s('text',{x:x0,y:hh,class:'cx','text-anchor':e},e=='start'?'braking':'driving'));tk.push(e=='start'?[x0,hh-12,x0+w,hh+3]:[x0-w,hh-12,x0,hh+3])}
    word(g,o.names.asked,'cq',A0,[A0,L0],bx,tk);word(g,o.names.low,'cg2',L0,[A0,L0],bx,tk)}
  const D=s('circle',{r:4.6,class:'cd',fill:'var(--ink)'}),E=s('line',{class:'cu'}),B=s('circle',{r:4,class:'cd',fill:'var(--blue)'});g.append(E,B,D);el.append(g);
  return v=>{const w=samp(o.x,o.w,v),a=samp(o.x,o.asked,v),k=w*a<0,q=samp(speed,cases.low[k?'brake_Nm':'drive_Nm'],Math.abs(w)),p=X(k?-Math.abs(w):Math.abs(w));D.setAttribute('cx',p);D.setAttribute('cy',Y(Math.abs(a)));B.setAttribute('cx',p);B.setAttribute('cy',Y(q));E.setAttribute('x1',p);E.setAttribute('x2',p);E.setAttribute('y1',Y(Math.abs(a)));E.setAttribute('y2',Y(q));o.read?.(Math.abs(a),q)}}
