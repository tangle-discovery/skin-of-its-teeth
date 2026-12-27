export const $=s=>document.querySelector(s);
export async function unpack(id,raw){const t=document.getElementById(id).textContent.trim();if(!t||t[0]=='%')return null;const q=atob(t),b=new Uint8Array(q.length);for(let i=0;i<q.length;i++)b[i]=q.charCodeAt(i);
  const r=new Response(new Blob([b]).stream().pipeThrough(new DecompressionStream('deflate-raw')));return raw?r.arrayBuffer():r.json()}
export function h(tag,at={},...kids){const e=document.createElement(tag);for(const k in at){const v=at[k];if(v==null||v===false)continue;k.startsWith('on')?e.addEventListener(k.slice(2),v):k=='html'?e.innerHTML=v:e.setAttribute(k,v===true?'':v)}e.append(...kids.flat().filter(k=>k!=null&&k!==false));return e}
export const fmt=(x,d=1)=>x==null||!isFinite(x)?"–":Math.abs(x)>0&&Math.abs(x)<10**-d&&d>=2?Number(x).toPrecision(3).replace("-","−"):Number(x).toLocaleString('en-US',{maximumFractionDigits:d,minimumFractionDigits:0}).replace('-','−');
