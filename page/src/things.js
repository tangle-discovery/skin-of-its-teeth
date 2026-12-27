// The edge of the map: what would make the lightest machine lighter. Five things lie on the empty paper: a magnet, a gear tooth, copper, iron, the can.
// The visitor bets on one, then lifts each by hand. A thing can be held anywhere, but it only means something at the marks, because only those were worked out:
// as it is, 10% better, and one further point. Two together were not worked out, so lifting one lets the others down. The summit answers.
import {h} from './util.js';import {s} from './charts.js';import {tag} from './sections.js';import {pc} from './margin.js';
const {min,max,round,abs,hypot}=Math,lc=t=>t[0].toLowerCase()+t.slice(1);
// drawn in a 100 x 100 box, standing on y=96
const DRAW={
  magnet:'<path d="M10 46 32 28h58v48L68 96H10z" fill="#d97b72"/><path d="M10 46h58v50M68 46 90 28"/><path class="ht" d="M12 60 24 47M12 74 38 47M12 88 52 47M20 95 66 48M34 95 67 61M48 95 67 75M61 95 67 89"/><path d="M68 46v50l22-20V28z" fill="#c2655c"/><text x="31" y="81">N</text>',
  gears:'<path d="M2 96V78h16c8-4 11-18 14-36 3-15 6-24 18-24s15 9 18 24c3 18 6 32 14 36h16v18z" fill="#9fb6d6"/><path class="ht" d="M6 95 22 79M22 95 44 73M36 95 66 65M50 95 70 75M64 95 76 83M78 95 92 81M34 69 60 43M38 51 64 25M43 32 54 21"/><path class="hot" d="M82 77c-8-4-11-18-14-36-2-11-4-18-9-21.500"/>',
  cooling:'<g fill="#e39f7c"><circle cx="17" cy="79" r="16.500"/><circle cx="50" cy="79" r="16.500"/><circle cx="83" cy="79" r="16.500"/><circle cx="33.500" cy="50.500" r="16.500"/><circle cx="66.500" cy="50.500" r="16.500"/><circle cx="50" cy="22" r="16.500"/></g><path class="ht" d="M6 84 24 66M10 92 30 72M39 84 57 66M43 92 63 72M72 84 90 66M76 92 96 72M22 56 40 38M26 63 46 43M55 56 73 38M59 63 79 43M39 27 57 9M43 35 63 15"/>',
  steel:'<path id="lam" d="M4 96 18 80h12l5-9h9l3 9h8l3-9h9l3 9h12l14 16z" fill="#c2cfe0"/><path d="M4 83 18 67h12l5-9h9l3 9h8l3-9h9l3 9h12l14 16z" fill="#c2cfe0"/><path d="M4 70 18 54h12l5-9h9l3 9h8l3-9h9l3 9h12l14 16z" fill="#c2cfe0"/><path d="M4 57 18 41h12l5-9h9l3 9h8l3-9h9l3 9h12l14 16z" fill="#c2cfe0"/><path d="M4 44 18 28h12l5-9h9l3 9h8l3-9h9l3 9h12l14 16z" fill="#c2cfe0"/>',
  can:'<path d="M6 34v44c0 10 20 18 44 18s44-8 44-18V34" fill="#dcdfdc"/><ellipse cx="50" cy="34" rx="44" ry="17" fill="#dcdfdc"/><ellipse cx="50" cy="34" rx="35" ry="12.500" fill="#eceee8"/><path class="ht" d="M12 87V47M18 90V50M24 92V52M30 94V53"/><path d="M15 34c0 5 16 14 35 14s35-9 35-14" fill="none"/>'};
export class Things{
  /** o={lift(saving share)->px or null, verdict(nodes), calm} */
  constructor(host,E,o){this.E=E;this.o=o;this.bet=null;this.at={};this.seen={};this.L=E.levers;this.el=h('div',{id:'things',role:'group','aria-label':'Five things that could be better'});host.append(this.el);this.k=1;
    // the sheet is paper, not glass: a touch on it does not reach the map under it
    for(const t of['pointerdown','pointerup','click','dblclick'])this.el.addEventListener(t,e=>e.stopPropagation())}
  size(W,H){this.W=W;this.H=H;this.el.style.width=W+'px';this.el.style.height=H+'px';this.cw=W/this.L.length;this.t=min(this.cw*.86,112);this.two=this.cw<90?18:0;this.run=H-this.t-112-this.two;this.make()}
  y(k,l){return this.run*k/l.points.length}
  make(){const base=this.H-62-this.two,g=s('svg',{viewBox:`0 0 ${this.W} ${this.H}`,width:this.W,height:this.H,'aria-hidden':'true'});this.head=h('p',{class:'th'});this.el.replaceChildren(g,this.head);this.g=g;this.items=this.L.map((l,i)=>{const x=(i+.5)*this.cw,t=this.t,b=h('div',{class:'thing',tabindex:0,style:`width:${t}px;height:${t}px;left:${x-t/2}px;top:${base-t}px`}),p=s('svg',{viewBox:'0 0 100 100',width:t,height:t,'aria-hidden':'true'});p.innerHTML=DRAW[l.key]||'';b.append(p);
      const nm=h('div',{class:'tn',style:`left:${x-this.cw/2}px;width:${this.cw}px;top:${base+7}px`}),it={l,i,x,b,nm,y:0,marks:[]};
      // the guide it is lifted along, with a mark at each point that was worked out
      it.gd=s('g',{class:'gd'});it.gd.append(s('path',{d:`M${x-t/2+4} ${base}H${x+t/2-4}`,class:'fl'}));const gx=x-t/2-1;it.gd.append(s('path',{d:`M${gx} ${base}V${base-this.run-8}`,class:'gl'}));l.points.forEach((q,k)=>{const y=base-this.y(k+1,l);it.gd.append(s('path',{d:`M${gx-5} ${y}h10`}),s('text',{x:gx+5,y:y+14},q.step))});g.append(it.gd);
      this.hands(it);this.el.append(b,nm);return it});if(this.o.close)this.el.append(h('button',{type:'button',class:'x','aria-label':'Close, back to the whole map',onclick:()=>this.o.close()},'×'));this.show()}
  hands(it){const b=it.b,l=it.l;let p=null;const near=y=>{let k=0,d=1e9;for(let j=0;j<=l.points.length;j++){const e=abs(this.y(j,l)-y);if(e<d){d=e;k=j}}return[k,d]};
    b.addEventListener('pointerdown',e=>{e.stopPropagation();e.preventDefault();b.focus({preventScroll:true});b.setPointerCapture(e.pointerId);p={y:e.clientY,y0:it.y,mv:0}});
    b.addEventListener('pointermove',e=>{if(!p)return;const d=(p.y-e.clientY)/this.k;p.mv=max(p.mv,abs(d));if(!this.bet||p.mv<4)return;b.classList.add('held');it.y=max(0,min(this.run,p.y0+d));const[k,q]=near(it.y);if(q<9)this.set(it,k,true);this.move(it)});
    const up=e=>{if(!p)return;const tap=p.mv<4&&e.type=='pointerup';p=null;b.classList.remove('held');if(tap)return this.tap(it);if(!this.bet)return;const[k]=near(it.y);this.set(it,k);it.y=this.y(this.at[l.key]||0,l);this.move(it)};b.addEventListener('pointerup',up);b.addEventListener('pointercancel',up);
    b.addEventListener('keydown',e=>{const k=this.at[l.key]||0,d={ArrowUp:1,ArrowRight:1,ArrowDown:-1,ArrowLeft:-1}[e.key];if(e.key=='Enter'||e.key==' '){e.preventDefault();e.stopPropagation();this.tap(it)}else if(d&&this.bet){e.preventDefault();e.stopPropagation();this.set(it,max(0,min(l.points.length,k+d)));it.y=this.y(this.at[l.key]||0,l);this.move(it)}})}
  tap(it){if(!this.bet){this.bet=it.l.key;this.show();return}const k=((this.at[it.l.key]||0)+1)%(it.l.points.length+1);this.set(it,k);it.y=this.y(k,it.l);this.move(it)}
  set(it,k){const key=it.l.key;if((this.at[key]||0)==k)return;this.at={[key]:k};if(k)this.seen[key]=1;for(const q of this.items)if(q!=it&&q.y){q.y=0;this.move(q)}const p=it.l.points[k-1],px=this.o.lift(p?p.saving_pct/100:0);this.show(px);if(this.L.every(q=>this.seen[q.key])&&!this.done){this.done=true;this.last()}}
  /** the answer, at the head of the sheet */
  last(){const v=this.verdict();this.head.replaceChildren(v.text+' ',this.o.why?h('button',{type:'button',onclick:()=>this.o.why()},v.same?'How we worked it out':'Why we were wrong'):'')}
  move(it){it.b.style.transform=`translateY(${-it.y}px)`}
  show(px){const E=this.E,k0=Object.keys(this.at).find(k=>this.at[k]),cur=this.L.find(l=>l.key==k0),p=cur?.points[this.at[k0]-1];
    this.head.replaceChildren(...(!this.bet?['What keeps this machine from being lighter? Suppose one of these became 10% better, and the best motor and gears were chosen again. ',h('b',{},'Touch the one that would take off most.')]
      :!p&&this.done?[]:!p?['Now lift each one. It only counts at the marks: we worked out nothing in between. ',h('b',{},'Watch the summit.')]:[h('b',{},`${pc(p.saving_pct)} lighter. `),`${p.text?p.text[0].toUpperCase()+p.text.slice(1):cur.name+' '+p.step+' better'}: from ${round(E.base_g)} to ${round(p.mass_g)} g in our mass model.`]));
    if(!p&&this.done)this.last();
    this.el.classList.toggle('betting',!this.bet);
    for(const it of this.items){const l=it.l,k=this.at[l.key]||0,q=l.points[k-1],sn=this.seen[l.key],b=it.b;b.classList.toggle('mine',this.bet==l.key);b.setAttribute('role',this.bet?'slider':'button');b.setAttribute('aria-label',l.name+(this.bet?'':': bet on this one'));if(this.bet){b.setAttribute('aria-valuemin',0);b.setAttribute('aria-valuemax',l.points.length);b.setAttribute('aria-valuenow',k);b.setAttribute('aria-valuetext',q?`${q.step} better, ${pc(q.saving_pct)} lighter`:'as it is')}
      it.nm.replaceChildren(l.name,...(sn?[h('b',{},pc(l.points[0].saving_pct)),l.predicted_pct!=null?h('i',{},'we said '+pc(l.predicted_pct)):'']:this.bet==l.key?[h('i',{},'your bet')]:[]))}}
  verdict(){const L=this.L,best=L.reduce((a,b)=>b.points[0].saving_pct>a.points[0].saving_pct?b:a),ours=L.reduce((a,b)=>(b.predicted_pct||0)>(a.predicted_pct||0)?b:a),me=L.find(q=>q.key==this.bet);
    return{same:best==ours,text:`You bet on ${lc(me.name)}. We bet on ${lc(ours.name)}. It is ${lc(best.name)}: ${pc(best.points[0].saving_pct)} lighter for 10% better.${best==ours?'':` For that one we had said ${pc(best.predicted_pct)}.`}`}}
  /** lies on the paper: moves and grows with it */
  place(x,y,k,on){this.k=k;const vis=on&&k>.09;if(this.el.hidden==vis)this.el.hidden=!vis;if(!vis)return;this.el.style.transform=`translate(${x.toFixed(1)}px,${y.toFixed(1)}px) scale(${k.toFixed(4)}) translate(-50%,-50%)`;const far=k<.55;if(this.far!==far){this.far=far;this.el.inert=far;this.el.classList.toggle('far',far)}}
}
