// Notes in the margin: what people learned about this machine in eighty years, met at the part or the moment it is about. One at a time, in the checker's green ink.
// A row says where it belongs in `at` (from places.js):  "<part>", "@<moment>" or "<part>@<moment>".
//   part    a part id or its beginning: housing plate cover encoder stator coil magN rotor shaft stage1.sun stage2.ring stage1.planet stage2.carrier rbrg cbrg obrg output ...
//   moment  apart (pulled along the centre line), still (the joint stands or turns back under load), push (largest torque of the movement), cut (the wedge opened wide), step.<id of a build.json step>,
//           hold (the visitor stopped the movement), fast (motor at its highest speed), walk squat run (that movement chosen), map (the sheet, no motor open)
import {h} from './util.js';import {tag} from './sections.js';
export const KIND={craft:'What hands know',settled:'Learned the hard way',disputed:'Still argued',open:'We found no answer',ours:'Our own sums, checked by no one outside'};
export const MOMENTS=['apart','still','push','cut','walk','squat','run','map'];
export const where=r=>{const[p,m]=String(r.at||'').trim().split('@');return{part:p.trim()||null,moment:(m||'').trim()||null}};
const said=x=>typeof x=='string'?{text:x}:{...x,text:x?.text||x?.position||x?.claim||x?.says||''};
const first=t=>/^.*?[.!?](?=\s|$)/.exec(t||'')?.[0]||t||'';
export class Margin{
  constructor(rows){this.rows=(rows||[]).filter(r=>r.at&&r.at!='@map').map(r=>({...r,at:where(r)}));this.now=null;this.t=0;this.met=new Set;this.held=false}
  of(id){return this.rows.filter(r=>r.at.part&&id.startsWith(r.at.part))}
  /** s: {part (touched), moments:Set, paused}. Touching a part always brings its note; a moment brings its note once, and again if the visitor stops there. */
  tick(s,dt){this.t+=dt;const live=r=>!r.at.moment||s.moments.has(r.at.moment);let r=null;
    if(s.part){const L=this.rows.filter(q=>q.at.part&&s.part.startsWith(q.at.part));r=L.find(q=>q==this.now)||L.sort((a,b)=>this.met.has(a.id)-this.met.has(b.id)||live(b)-live(a)||b.at.part.length-a.at.part.length)[0]||null}
    if(!r&&!s.part&&!this.held){const L=this.rows.filter(q=>q.at.moment&&live(q)&&(s.paused||!this.met.has(q.id)));if(this.now&&!this.touched&&(this.t<9||L.includes(this.now)&&s.paused))r=this.now;else r=L[0]||null}
    if(this.held)r=this.now;if(this.quiet)r=null;
    if(r!=this.now){this.now=r;this.t=0;this.touched=!!s.part;if(r)this.met.add(r.id)}return r}
  dismiss(){this.held=this.quiet=false;this.now=null}
  forget(){this.met.clear();this.now=null;this.held=false}
  sides(r){return[said(r.side_a),said(r.side_b)]}
  line(r){return r.page_line||first(r.claim)}
  /** whole sentences, until there is enough to stand alone */
  short(t){const S=(t||'').match(/[^.!?]+[.!?]+(?=\s|$)|[^.!?]+$/g)||[];let o='';for(const q of S){if(o.length>55||o&&(o+q).length>190)break;o+=q}return o.trim()}
}
const cite=(s,also)=>{if(!s)return null;const t=[s.author,s.title,s.year,s.page?`p. ${String(s.page).replace(/^p\.?\s*/i,'')}`:null].filter(Boolean).join(', ');return h('div',{class:'cite'},s.words?h('blockquote',{},'“'+s.words.replace(/^["“]|["”]$/g,'')+'”'):null,h('p',{},s.url?h('a',{href:s.url,target:'_blank',rel:'noopener'},t):t,also?.length?` and ${also.length} more ${also.length>1?'sources':'source'}`:''))};
const VERDICT={agrees:'Our model agrees.',disagrees:'Our model disagrees.','cannot say':'Our model cannot say.'};
const model=m=>m?h('p',{class:'mod'},h('b',{},VERDICT[m.says]||'Our model.'),' ',m.text||'',' ',m.file?tag({tag:'computed',from:m.file}):null):null;
/** the note unfolded */
export function unfold(r){const p=(k,t)=>t?h('p',{},k?h('b',{},k+' '):null,t):null,S=r.side_a&&r.side_b?[said(r.side_a),said(r.side_b)]:null;
  return[h('p',{class:'kind'},KIND[r.kind]||''),h('h2',{},r.claim),(r.who||r.when)?h('p',{class:'who'},[r.when&&r.who?r.who.replace(/\.$/,''):r.who,r.when].filter(Boolean).join(', ')):null,p('How they found out.',r.how_found_out),
    S?h('div',{class:'sides'},S.map((s,i)=>h('div',{},h('h3',{},i?'Side B':'Side A'),h('p',{},s.text),s.who?h('p',{class:'who'},s.who):null,cite(s.source||s)))):cite(r.source,r.also),
    S?p('The calculation that separates them.',typeof r.test=='string'?r.test:r.test?.text):null,model(r.our_model),p('Why.',r.physics),r.what_would_settle_it?p('What would settle it.',r.what_would_settle_it):null,r.looked?p(r.kind=='open'?'How far we looked for an answer.':'How far we looked.',r.looked):null]}

export const pc=v=>(Math.round(v*10)/10)+'%';
