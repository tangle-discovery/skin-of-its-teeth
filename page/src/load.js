// Load it until something gives. A beam torque wrench stands on the output: the beam bends, the pointer stays straight and reads the torque.
// Up to what the motor can give it holds, and its copper heats (heat.js, live). Harder than that only the ground can push: no heat, the load climbs to the first part that gives.
import {h,$,fmt} from './util.js';import {Heat} from './heat.js';import {tag} from './sections.js';
const fill=(e,...k)=>e.replaceChildren(...k.flat().filter(q=>q!=null&&q!==false)),{min,max,abs,exp,sin,cos,round,ceil,PI}=Math,BREAK=/break|crack|snap|shear|tear/i,cap=t=>t[0].toUpperCase()+t.slice(1);
export class Load{
  /** c = {S,view,notes,P2,spot,calm,host,asked(),chart(),room()} */
  constructor(br,net,c){this.br=br;this.c=c;this.heat=new Heat(net);this.hits=(br.hit||[]).slice().sort((a,b)=>a.torque_Nm-b.torque_Nm);this.on=false;this.max=round(br.hold.motor_max_Nm);this.lim=br.hold.limit_C;this.top=ceil(max(this.max*1.5,...this.hits.map(q=>q.torque_Nm*1.06))/50)*50;this.q=0}
  enter(){const S=this.c.S;this.on=true;this.was=S.play;S.play=false;this.heat.reset(S.mode);this.t0=this.heat.x.slice();this.clear();this.c.chart();this.c.room()}
  leave(){if(!this.on)return;this.mend(true);this.on=false;this.c.S.play=this.was&&!this.c.calm;this.c.chart();this.c.room()}
  clear(){this.q=0;this.want=null;this.t=0;this.rate=1;this.i=0;this.gone=null;this.shake=0;this.blow=false}
  /** put everything back: as warm as before, whole */
  mend(quiet){const g=this.gone;this.whole();this.clear();this.heat.x=this.t0.slice();if(g&&!quiet){this.c.room();this.c.chart()}}
  whole(){for(const p of this.c.S.mach?.parts||[]){p.grp.visible=true;p.own.uHeat.value=0}this.c.host.style.transform='';const s=$('#slip');s.hidden=true;s.className='';this.gone=null}
  letGo(){if(this.gone)return this.mend();this.want=0;this.t=0}
  hold(){if(this.gone||this.i)this.mend();this.aim(this.max)}
  /** the ground pushes: on to the next part that gives */
  hit(){if(this.gone){const g=this.gone;this.whole();if(g.hold)this.heat.x=this.t0.slice();this.c.room();this.c.chart()}if(this.i>=this.hits.length)this.i=0;this.blow=true;this.want=this.hits[this.i].torque_Nm+1}
  aim(q){this.want=q;this.blow=false;this.t=0;this.plan(q)}
  /** a wait of more than a quarter of a minute is shown faster, and says so */
  plan(q){this.rate=1;if(q<2||q>this.max+.5)return;const s=this.heat.until(q,this.lim,7200);this.rate=s==null?60:s<=16?1:ceil(s/14)}
  drag(d){if(this.gone)return;this.want=null;this.blow=false;this.q=max(0,min(this.top,this.q+d));clearTimeout(this.pt);this.pt=setTimeout(()=>this.plan(this.q),160)}
  key(d){if(!this.gone)this.aim(max(0,min(this.top,(round((this.want??this.q)/10)+d)*10)))}
  /** temperature of a part while loaded */
  temp(id){const i=/^coil/.test(id)?0:/^stator/.test(id)?1:/^(housing|cover|plate)/.test(id)?2:/^(mag|rotor)/.test(id)?3:null;return i==null?null:this.heat.x[i]}
  step(dt){if(!this.on)return;this.clock=(this.clock||0)+dt;if(this.gone){this.q*=exp(-dt*5);this.shake=max(0,this.shake-dt);const k=this.c.calm?0:this.shake*(this.gone.big?16:5);this.c.host.style.transform=k>.2?`translate(${(sin(this.clock*91)*k).toFixed(1)}px,${(cos(this.clock*77)*k).toFixed(1)}px)`:'';return}
    if(this.want!=null){const d=this.want-this.q,v=(this.blow?300:8+abs(d)*5)*dt;this.q=abs(d)<=v||this.c.calm?this.want:this.q+v*(d<0?-1:1)}
    const q=this.q,x=this.heat.x;if(q>this.max+.5){this.t=0;const g=this.hits[this.i];if(g&&q>=g.torque_Nm)return this.fail({...g,big:BREAK.test(g.what)})}
    else if(q>=2){this.t+=dt*this.rate;if(this.heat.step(dt*this.rate,q)>=this.lim){x[0]=this.lim;return this.fail({...this.br.hold,hold:true,torque_Nm:q,s:this.t})}}
    else if(x[0]>this.t0[0]+.3)this.heat.step(dt*20,0);else this.heat.x=this.t0.slice();
    this.say()}
  btn(t,f){return h('button',{type:'button',class:'btn',onclick:f},t)}
  fail(g){this.gone=g;this.want=null;this.blow=false;this.shake=.4;if(!g.hold)this.i++;const next=!g.hold&&this.hits[this.i],a=this.c.asked(),T=round(g.torque_Nm);
    this.card(g,g.hold?[h('b',{},this.lim+' °C'),` after ${fmt(g.s,g.s<20?1:0)} s at ${T}\u00a0N·m`]:[h('b',{},T+' N·m'),a?` ${fmt(g.torque_Nm/a,1)}× a run’s peak`:''],[
      next?this.btn('Push harder',()=>this.hit()):null,!g.hold&&!next&&this.br.last?this.btn('And the magnets?',()=>this.lastOne()):null,g.hold&&this.hits.length?this.btn('Now hit it',()=>this.hit()):null,this.btn(g.hold?'Let it cool':'Mend it',()=>this.mend())]);this.dive(g)}
  lastOne(){const g={...this.br.last,last:true};this.whole();this.gone=g;this.card(g,null,[this.btn('Mend it',()=>this.mend())]);this.c.room(true);this.dive(g)}
  card(g,num,btns){const s=$('#slip');s.hidden=false;s.className='gone';fill(s,h('button',{type:'button',class:'x','aria-label':'Mend it',onclick:()=>this.mend()},'×'),h('h2',{role:'status'},cap(g.what)),num?h('p',{class:'num'},...num):null,h('p',{},g.sentence),g.pessimistic_Nm&&g.pessimistic_Nm<g.torque_Nm-5?h('p',{},`${this.c.sized?`We sized the knee for ${this.c.sized} N·m. `:''}With everything against us this comes at ${g.pessimistic_Nm}.`):null,h('p',{},tag({tag:'computed',from:g.src})),h('p',{class:'two'},btns));this.c.chart()}
  /** the camera goes to the part that gave */
  dive(g){const{view,S}=this.c;if(/needles/.test(g.part))for(const p of S.mach.parts)if(p.id.startsWith(g.part.split('.')[0]+'.washer'))p.grp.visible=false;
    // the second sun stands behind the planets in the opening: take those away to show its teeth
    if(/\.sun$/.test(g.part))for(const p of S.mach.parts){const m=/^stage(\d)\.(planet|needles|washer|pin)(?:\.(\d+))?/.exec(p.id);if(!m)continue;const l=m[3]!=null&&S.K?.S[m[1]-1]?.pl[m[3]];if(!l||cos(l.phi-S.c0)>cos(S.cu+.45))p.grp.visible=false}
    const q=this.c.spot({at:{part:g.part}});if(!q)return;const ph=view.W<=760,s=$('#slip'),h1=this.c.open().h*(g.hold||g.last?.66:.4),k=view.h/h1,cx=view.W/2,cy=view.H/2,tx=ph?cx:(s.offsetLeft+s.offsetWidth+min(view.W,$('#block').offsetLeft))/2,ty=ph?s.offsetTop*.5:view.H*.42;
    view.to({h:h1,off:[tx-cx-(q.p[0]-cx-view.off[0])*k,ty-cy-(q.p[1]-cy-view.off[1])*k]},1)}
  /** what has given is marked, not blown up: copper at its limit glows; dents are dark red spots where the teeth touch */
  paint(red,black,glow){const g=this.gone;if(!g||!g.hold){const u=max(0,min(1,(this.heat.x[0]-55)/(this.lim-55)));if(u&&!g)for(const p of this.c.S.mach.parts)if(p.id.startsWith('coil')){p.own.uTint.value.copy(glow);p.own.uTintA.value=.25+.7*u;p.own.uHeat.value=u}}if(!g||g.last)return;const teeth=/teeth|tooth/.test(g.what);for(const p of this.c.S.mach.parts){if(!p.id.startsWith(g.part))continue;if(g.hold){p.own.uTint.value.copy(glow);p.own.uTintA.value=.95;p.own.uHeat.value=1}else if(teeth&&p.opt.role){p.own.uCCol.value.copy(red);p.own.uHeat.value=.35}else{p.own.uTint.value.copy(red);p.own.uTintA.value=.72;p.own.uHeat.value=.6}}}
  /** the row of words and the line under the machine */
  row(w){return h('div',{class:'crow'},w('l-hold','hold '+this.max,false,()=>this.hold()),w('l-hit','hit it',false,()=>this.hit()),w('l-go',this.gone?'mend it':'let go',false,()=>this.letGo()),h('span',{class:'gap'}),w('l-out','walk on',false,()=>this.leave()))}
  body(){this.big=h('p',{class:'ld','aria-live':'off'});this.small=h('p',{class:'say2'});this.a=this.b='';this.say();return[this.big,this.small]}
  say(){if(!this.big||this.gone)return;const q=this.q,x=this.heat.x[0],T=round(q),deg=round(x)+' °C';let a,b;
    if(q>this.max+.5){a=[h('b',{},T+' N·m'),', more than the motor has'];b='Only the ground can push this hard, for an instant, as when you land. Nothing has time to heat.'}
    else if(q>=2){a=[h('b',{},T+' N·m'),` for ${fmt(this.t,this.rate>1||this.t>20?0:1)} s, copper ${deg}`];b=`We stop at ${this.lim} °C, to spare the enamel.`+(this.rate>1?` The clock runs ${this.rate} times fast.`:'')}
    else if(x>this.t0[0]+.4){a=[`Copper ${deg}, cooling`];b='The clock runs 20 times fast.'}
    else{a=['Pull the wrench until something gives.'];b=`Up to ${this.max} N·m the motor can hold against you, and its copper heats. Beyond that only the ground can push.`}
    const k=a.map(q=>q.textContent??q).join('');if(k!=this.a){this.a=k;this.big.replaceChildren(...a)}if(b!=this.b){this.b=b;this.small.textContent=b}}
  /** the wrench, in screen pixels */
  draw(ph){const{notes:n,view,S,P2}=this.c;if(this.gone)return;const M=S.mach.M,O=P2(0,0,M.total),Y=ph?view.H-$('#curve').offsetHeight-$('#block').offsetHeight-44:view.H-62,L=max(90,Y-O[1]),D=min(ph?view.W*.42:200,L*.95),d=D*this.q/this.top,f=s=>s*s*(3-s)/2,at=s=>[O[0]+d*f(s),O[1]+L*s-abs(d)*.12*s],P=[];
    // it comes out from under the machine: begin where the front edge of the output face stops hiding it
    let edge=O[1];for(let i=0;i<24;i++)edge=max(edge,P2(M.R*.7*cos(i*PI/12),M.R*.7*sin(i*PI/12),M.total)[1]);const s1=min(.45,max(0,(edge-O[1])/L));for(let i=0;i<=16;i++)P.push(at(s1+(1-s1)*i/16));
    n.line('wA',P,'wr a');n.line('wB',P,'wr b');const s0=.8,b=at(s0),u=D/this.top*f(s0),pl=q=>[b[0]-u*q,b[1]],st=this.top>400?100:50;
    n.line('wC',[pl(this.top*1.04),pl(-this.top*.05)],'wr c');n.line('wD',[pl(this.top*1.04),pl(-this.top*.05)],'wr d');n.line('wE',[pl(this.max),pl(0)],'wr e');
    for(let q=0;q<=this.top;q+=st){const p=pl(q);n.line('wt'+q,[[p[0],p[1]-(q%100?3:6)],[p[0],p[1]+6]],'wr t');if(q%200==0||this.top<=400&&q%100==0)n.text('wt'+q,p[0],p[1]+21,String(q),'middle','lb wn')}
    n.line('wP',[[O[0],O[1]+s1*L],[O[0],b[1]-1]],'wr p');n.arrow('wP',O[0],b[1]-1,PI/2,9);const e=at(1);
    n.handle('WR',e[0],e[1],{label:'',cls:'wgrip',name:'Torque wrench on the output, newton metres',value:()=>round(this.q),text:()=>round(this.q)+' newton metres',drag:(x,y,dx)=>this.drag(dx/D*this.top),key:k=>this.key(k)})}
}
