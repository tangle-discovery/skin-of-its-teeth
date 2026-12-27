// What is written on the drawing: section arrows, centre line, dimensions, leader notes. Each sits where the thing it names is, and most can be dragged.
import {h} from './util.js';import {s} from './charts.js';
const {min,max}=Math;
export class Notes{
  constructor(host){this.host=host;this.svg=s('svg',{class:'an','aria-hidden':'true'});this.box=h('div',{class:'anh'});host.append(this.svg,this.box);this.L={};this.H={};this.N={}}
  size(W,H){this.W=W;this.Ht=H;this.svg.setAttribute('viewBox',`0 0 ${W} ${H}`);for(const k in this.N)this.fresh(k)}
  fresh(k){const e=this.N[k];if(e)e.w=e.hh=e.y0=undefined}
  begin(){for(const o of[this.L,this.H,this.N])for(const k in o)o[k].on=false}
  end(){for(const o of[this.L,this.H,this.N])for(const k in o){const e=o[k];if(e.was!==e.on){e.was=e.on;for(const x of e.els)x.style.display=e.on?'':'none'}}}
  el(id,tag,at){let e=this.L[id];if(!e){const p=s(tag,at);this.svg.append(p);e=this.L[id]={p,els:[p]}}e.on=true;return e}
  /** polyline in px; cls 'chain' (centre line), 'cutting' (cutting plane), 'dim' */
  line(id,pts,cls){this.el(id,'path',{class:cls}).p.setAttribute('d','M'+pts.map(q=>q[0].toFixed(1)+' '+q[1].toFixed(1)).join('L'))}
  text(id,x,y,t,anchor='middle',cls='lb'){const e=this.el('t:'+id,'text',{class:cls,'text-anchor':anchor});e.p.setAttribute('x',x.toFixed(1));e.p.setAttribute('y',y.toFixed(1));if(e.t!==t)e.p.textContent=e.t=t}
  arrow(id,x,y,a,n=11,cls='head'){const c=Math.cos(a),q=Math.sin(a);this.el('a:'+id,'path',{class:cls}).p.setAttribute('d',`M${x} ${y}L${x-n*c+n*.27*q} ${y-n*q-n*.27*c}L${x-n*c-n*.27*q} ${y-n*q+n*.27*c}Z`)}
  /** draggable mark. o={label,name,value(),text(),drag(px,py,dx,dy),key(dir)} */
  handle(id,x,y,o){let e=this.H[id];if(!e){const b=h('button',{type:'button',class:'grip '+(o.cls||''),role:'slider','aria-label':o.name},h('span',{},o.label));e=this.H[id]={b,els:[b],o};let last=null;
      b.addEventListener('pointerdown',v=>{b.setPointerCapture(v.pointerId);last=[v.clientX,v.clientY];v.preventDefault();b.focus({preventScroll:true})});
      b.addEventListener('pointermove',v=>{if(!last)return;const r=this.host.getBoundingClientRect();e.o.drag(v.clientX-r.left,v.clientY-r.top,v.clientX-last[0],v.clientY-last[1]);last=[v.clientX,v.clientY]});
      const up=()=>{if(last)e.o.done?.();last=null};b.addEventListener('pointerup',up);b.addEventListener('pointercancel',up);
      b.addEventListener('keydown',v=>{const d={ArrowUp:1,ArrowRight:1,ArrowDown:-1,ArrowLeft:-1}[v.key];if(d){v.preventDefault();v.stopPropagation();e.o.key(d);e.o.done?.()}});this.box.append(b)}
    e.o=o;e.on=true;const f=e.b.firstChild;if(f.textContent!==o.label)f.textContent=o.label;x=max(22,min(this.W-22,x));y=max(22,min(this.Ht-22,y));e.b.style.transform=`translate(${x.toFixed(1)}px,${y.toFixed(1)}px)`;const v=o.text();if(e.v!==v){e.v=v;e.b.setAttribute('aria-valuetext',v);e.b.setAttribute('aria-valuenow',o.value())}}
  /** handwritten margin note. o={text,tap,x,y,w,align,at:[px,py],open}: text box at x,y; leader to at */
  hand(id,o){let e=this.N['h:'+id];if(!e){const b=h('button',{type:'button',class:'hand'}),l=s('path',{class:'leader ink2'}),d=s('path',{class:'tip'});this.svg.append(l,d);b.addEventListener('click',()=>e.n.tap?.());this.box.append(b);e=this.N['h:'+id]={b,l,d,els:[b,l,d]}}e.n=o;e.on=true;if(e.b.style.display=='none')e.b.style.display='';
    if(e.a!==o.text){const[a,...r]=o.text.split('\n');e.b.replaceChildren(a);if(r.length){const q=document.createElement('small');q.textContent=r.join(' ');e.b.append(q)}e.a=o.text;e.hh=undefined}e.b.style.width=o.w+'px';e.b.classList.toggle('rt',o.align>0);e.b.classList.toggle('mid',!o.align);e.b.classList.toggle('unk',!!o.open);e.b.classList.toggle('cut1',!!o.more);if(e.c!==(o.cls||'')){e.c=o.cls||'';e.b.className='hand '+e.c;for(const k of[e.l,e.d])k.classList.toggle('ink3',!!o.cls);e.hh=undefined;e.b.classList.toggle('rt',o.align>0)}e.hh??=e.b.offsetHeight;const y=o.up?o.y-e.hh:o.y;e.b.style.transform=`translate(${o.x}px,${y}px) rotate(${o.cls?0:o.align>0?.7:-.7}deg)`;
    if(!o.at){e.l.setAttribute('d','');e.d.setAttribute('d','');return e.hh}
    // a leader drawn by hand is one slight curve
    const dn=o.below,sx=dn?o.x+o.w*(o.align<0?.4:.6):o.align<0?o.x+o.w+3:o.align>0?o.x-3:o.x+o.w/2,sy=dn?y+e.hh+1:o.align?y+Math.min(e.hh/2,22):y-2,[ax,ay]=o.at,mx=(sx+ax)/2+(ay-sy)*.09,my=(sy+ay)/2-(ax-sx)*.09,g=Math.atan2(ay-my,ax-mx);e.l.setAttribute('d',`M${sx.toFixed(1)} ${sy.toFixed(1)}Q${mx.toFixed(1)} ${my.toFixed(1)} ${ax.toFixed(1)} ${ay.toFixed(1)}`);e.l.classList.toggle('dash',!!o.open);
    const p=q=>`${(ax-9*Math.cos(g+q)).toFixed(1)} ${(ay-9*Math.sin(g+q)).toFixed(1)}`;e.d.setAttribute('d',`M${p(.38)}L${ax.toFixed(1)} ${ay.toFixed(1)}L${p(-.38)}`);return e.hh}
  /** small green ring on a part that has a note */
  mark(id,x,y,name,tap){let e=this.H['m:'+id];if(!e){const b=h('button',{type:'button',class:'mk','aria-label':name},h('i'));b.addEventListener('click',()=>e.tap());this.box.append(b);e=this.H['m:'+id]={b,els:[b]}}e.tap=tap;e.on=true;e.b.style.transform=`translate(${x.toFixed(1)}px,${y.toFixed(1)}px)`}
  /** leader notes: text beside the drawing, line to a point on it. arr=[{id,side,at:[px,py],title,value,tap}] */
  leaders(arr,area){const ph=this.W<=760,W=this.W;for(const n of arr){let e=this.N[n.id];if(!e){const b=h('button',{type:'button',class:'note'},h('span',{class:'nv'}),h('span',{class:'nt'})),l=s('path',{class:'leader'}),d=s('circle',{class:'dot',r:2.6});this.svg.append(l,d);b.addEventListener('click',()=>e.n.tap?.());this.box.append(b);e=this.N[n.id]={b,l,d,els:[b,l,d]}}e.n=n;e.on=true;if(e.b.style.display=='none')e.b.style.display='';
       if(e.a!==n.value)e.b.children[0].textContent=e.a=n.value;if(e.c!==n.title){e.b.children[1].textContent=e.c=n.title;e.w=undefined}}
    // on each side, take the order in which no two leaders cross; keep it until they would
    const X=(a,b,c,d)=>{const o=(p,q,r)=>(q[0]-p[0])*(r[1]-p[1])-(q[1]-p[1])*(r[0]-p[0]);return o(a,b,c)*o(a,b,d)<0&&o(c,d,a)*o(c,d,b)<0},perms=L=>L.length<2?[L]:L.flatMap((x,i)=>perms([...L.slice(0,i),...L.slice(i+1)]).map(p=>[x,...p]));this.ord??={};
    const put=(q,side)=>{if(!q.length)return;const top=side<0?area.tl??area.t:area.t;for(const n of q){const e=this.N[n.id];e.w??=e.b.offsetWidth;e.hh??=e.b.offsetHeight}const col=max(...q.map(n=>this.N[n.id].w)),gap=ph?4:26,kx=side<0?area.l+col+(ph?8:26):W-area.r-col-(ph?8:26);
      const lay=o=>{let y=top,t=[];for(const n of o){t.push([[kx,y+13],n.at]);y+=this.N[n.id].hh+gap}return t},bad=o=>{const t=lay(o);let c=0;for(let i=0;i<t.length;i++)for(let j=i+1;j<t.length;j++)if(X(...t[i],...t[j]))c++;return c},len=o=>lay(o).reduce((s,[a,b])=>s+Math.hypot(a[0]-b[0],a[1]-b[1]),0);
      let o=(this.ord[side]||[]).map(id=>q.find(n=>n.id==id)).filter(Boolean);if(o.length!=q.length||bad(o)){o=perms(q).map(p=>[bad(p),len(p),p]).sort((a,b)=>a[0]-b[0]||a[1]-b[1])[0][2];this.ord[side]=o.map(n=>n.id)}
      let y=top;for(const n of o){const e=this.N[n.id],x=side<0?area.l:W-area.r-e.w,sx=side<0?x+e.w+4:x-4,sy=y+13;e.b.style.transform=`translate(${x}px,${y}px)`;e.b.classList.toggle('rt',side>0);e.l.setAttribute('d',`M${sx} ${sy}L${kx} ${sy}L${n.at[0].toFixed(1)} ${n.at[1].toFixed(1)}`);e.d.setAttribute('cx',n.at[0]);e.d.setAttribute('cy',n.at[1]);y+=e.hh+gap}};
    put(arr.filter(n=>n.side<0),-1);put(arr.filter(n=>n.side>0),1)}
}
