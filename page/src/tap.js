import{h}from'./util.js';import{s}from'./charts.js';
// Tap the magnet ring: two computed notes, made here with WebAudio and only after a touch. The mark beside them says the same without sound.
let ac=null;
function sound(hz){const A=window.AudioContext||window.webkitAudioContext;if(!A)return;try{ac??=new A;ac.resume?.();const t=ac.currentTime+.01,g=ac.createGain(),o=ac.createOscillator();o.frequency.value=hz;g.gain.setValueAtTime(0,t);g.gain.linearRampToValueAtTime(.16,t+.002);g.gain.exponentialRampToValueAtTime(.0001,t+.7);o.connect(g).connect(ac.destination);o.start(t);o.stop(t+.72)}catch{}}
const tens=v=>(Math.round(v/10)*10).toLocaleString('en-US');
/** T = {empty:[lo,hi],filled:[lo,hi]} in Hz, the lowest note with soft and with stiff glue */
export function tapper(T,calm){if(!T?.empty||!T?.filled)return null;
  const W=250,mark=s('svg',{viewBox:`0 0 ${W} 34`,width:W,height:34,'aria-hidden':'true'}),line=s('path',{fill:'none',stroke:'currentColor','stroke-width':1.3}),say=h('p',{class:'src','aria-live':'polite'});mark.append(line);
  mark.style.display='none';
  const hit=k=>{mark.style.display='';const[a,b]=T[k],hz=(a+b)/2,x=tens(a)==tens(b)?tens(a):`${tens(a)} to ${tens(b)}`;sound(hz);let d='M0 17';for(let i=1;i<=W*2;i++){const u=i/2;d+=`L${u} ${(17-15*Math.exp(-u/70)*Math.sin(u*hz/2600)).toFixed(1)}`}
    line.setAttribute('d',d);if(!calm)line.animate?.([{strokeDasharray:'2400',strokeDashoffset:'2400'},{strokeDasharray:'2400',strokeDashoffset:'0'}],{duration:700,easing:'ease-out'});say.textContent=`${x} Hz, slits ${k}. A computed note, not a recording; how long it rings is our guess.`};
  return h('div',{class:'tap'},h('p',{},'Tap the ring. Glue in the slits between the magnets lifts its note.'),h('div',{class:'two'},h('button',{type:'button',class:'btn',onclick:()=>hit('filled')},'Slits filled'),h('button',{type:'button',class:'btn',onclick:()=>hit('empty')},'Slits empty')),mark,say)}
