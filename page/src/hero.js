// The first second: one picture of the whole machine. This runs before everything else and needs nothing else.
// The drawn machine is opened behind it; `ready` says when it stands there. A touch, a wheel or a key goes on.
(()=>{const e=document.getElementById('hero');if(!e)return;if(location.hash.length>1){e.remove();return}
const still=matchMedia('(prefers-reduced-motion:reduce)').matches;let want=false,ready=false,gone=false,hush=0,t0=0;
const H=window.__hero={up:true,onleave:null,ready(){ready=true;if(want)leave()},go(){want=true;e.classList.add('want');if(ready)leave()}};
function leave(){if(gone)return;gone=true;H.up=false;const sheet=document.getElementById('sheet');sheet.inert=false;sheet.focus({preventScroll:true});H.onleave?.();e.classList.add('go');t0=performance.now();
  // stays until the wheel has come to rest, so that its last turns do not reach the drawing
  const end=()=>{const t=performance.now();if(t-t0<(still?0:1100)||t-hush<180&&t-t0<3000)return setTimeout(end,60);removeEventListener('keydown',key,true);e.remove()};end()}
const key=v=>{if(v.metaKey||v.ctrlKey||v.altKey)return;if(gone){v.stopImmediatePropagation();return}if(v.key=='Tab'||v.key=='Shift')return;v.stopImmediatePropagation();if(['Enter',' ','Escape','ArrowDown','ArrowRight','PageDown','End'].includes(v.key)){v.preventDefault();H.go()}};
addEventListener('keydown',key,true);e.addEventListener('click',()=>H.go());e.addEventListener('wheel',v=>{hush=performance.now();v.preventDefault();if(Math.abs(v.deltaY)>3)H.go()},{passive:false});
let y0=null;e.addEventListener('touchstart',v=>y0=v.touches[0].clientY,{passive:true});e.addEventListener('touchmove',v=>{if(y0!=null&&v.touches.length==1&&Math.abs(v.touches[0].clientY-y0)>24)H.go()},{passive:true});
// let the picture reach the glass before the page starts its own work
const img=e.querySelector('img');H.shown=Promise.race([(img.decode?.()??Promise.resolve()).catch(()=>{}).then(()=>new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(()=>setTimeout(r,60))))),new Promise(r=>setTimeout(r,2500))])})();
