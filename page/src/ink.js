// The drawing's own language: paper, ink, material washes, hatching, line weights. Everything drawn on the sheet takes its marks from here.
// Washes follow the old drawing-office habit of one tint per material (steel blue, copper red-brown, light alloy grey), so colour means material.
import * as THREE from 'three';
export const raw=c=>{const k=new THREE.Color();k.setStyle(c,THREE.LinearSRGBColorSpace);return k}; // display-space colour, as authored
export const PAPER='#eceee8',INK='#11161d',INK2='#48545f',FAINT='#c4cac8',RED='#a8281c';
export const MAT={ // wash, hatch style (ANSI 31 iron, 32 steel, 33 copper/bronze, 34 plastic, 37 insulation, 38 aluminium; 40 magnet and 41 laminations are ours)
  lam:{wash:'#c2cfe0',hatch:41},cofe:{wash:'#b3c0da',hatch:41},steel:{wash:'#aebfd8',hatch:32},pin:{wash:'#f6f6f2',hatch:31},gear:{wash:'#9fb6d6',hatch:32},planet:{wash:'#b9cbe2',hatch:32},brg:{wash:'#c8d2dc',hatch:32},
  alu:{wash:'#dcdfdc',hatch:38},copper:{wash:'#e39f7c',hatch:33},cuB:{wash:'#d98a66',hatch:33},cuC:{wash:'#ecb494',hatch:33},magN:{wash:'#d97b72',hatch:40},magS:{wash:'#85b5a4',hatch:40},magX:{wash:'#c8b6cd',hatch:40},pcb:{wash:'#a9c29a',hatch:37},plastic:{wash:'#e3dcc4',hatch:34}};
export const FLUX=[[0,'#eef0ea'],[.55,'#b3cbe3'],[1.1,'#6796cb'],[1.65,'#2458a8'],[2.2,'#0b2152']];     // |B| in tesla
export const HEAT=['#eceee8','#f3cf9d','#e58a45','#bb3f1a','#5f1206'];
export const LOAD=['#dfe3e6','#d9aecb','#b8598f','#7b1f60','#380930'];
export const WEIGHT={cut:2.1,outline:1.35,crease:.62,hatch:.62,centre:.8,leader:.8};                 // css px
/** hatch(p, style, pitch, w): p in mm on the face, pitch in mm, w half line width in mm; returns ink coverage 0..1 */
export const hatchGLSL=`
float hl(float x,float pitch,float w){float d=abs(fract(x/pitch+.5)-.5)*pitch;float a=fwidth(x)*.75+1e-6;return 1.-smoothstep(w-a,w+a,d);}
float hd(float along,float pitch){return step(fract(along/(pitch*3.2)),.72);}
float hatch(vec2 p,int s,float P,float w){float a=(p.x+p.y)*.70711,b=(p.x-p.y)*.70711;
 if(s==32)return max(hl(a,P*1.5,w),hl(a+P*.42,P*1.5,w));
 if(s==33){float k=mod(floor(a/P+.5),2.);return hl(a,P,w)*(k<.5?1.:hd(b,P));}
 if(s==34)return max(hl(b,P*1.6,w*1.8),hl(b+P*.3,P*1.6,w));
 if(s==37)return max(hl(a,P*1.25,w),hl(b,P*1.25,w));
 if(s==38)return max(hl(a,P*1.5,w),hl(b,P*1.5,w)*hd(a,P));
 if(s==40)return hl(b,P*1.15,w);
 if(s==41)return hl(a,P*.72,w*.8);
 return hl(a,P,w);}`;
/** drawing pitch that stays near \`px\` css pixels while zooming, stepping by octaves of a 1.2 mm pitch */
export const pitchFor=(pxPerMm,px=6)=>1.2*2**Math.round(Math.log2(px/pxPerMm/1.2));
