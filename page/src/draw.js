// Draws the solid machine as ink on paper. Pass 1 renders every part into colour + a data buffer (part number, normal, depth);
// pass 2 finds the edges in that buffer and inks them: heavy round cut faces and outlines, light along creases. The result is laid over the sheet.
import * as THREE from 'three';
import {raw,MAT,INK,PAPER,WEIGHT,hatchGLSL,pitchFor} from './ink.js';
export const U={uC1:{value:0},uC2:{value:0},uSlice:{value:0},uSliceZ:{value:0},uPlain:{value:0},uPitch:{value:1.2},uW:{value:.05},uZs:{value:1},uInk:{value:raw(INK)},uPaper:{value:raw(PAPER)},uL:{value:new THREE.Vector3(-.5,.62,.6).normalize()}};
// uC1..uC2: angles bounding the wedge that is cut out (machine coordinates), equal = nothing removed
const cut=`uniform float uC1,uC2,uSlice,uSliceZ,uOwnCut,uOwnSlice,uDz;in vec3 vW;
bool gone(vec3 q){if(uOwnCut>.5&&uC2>uC1){float a=mod(atan(q.y,q.x)-uC1,6.2831853);if(a<uC2-uC1)return true;}return uOwnSlice>.5&&uSlice>.5&&q.z-uDz<uSliceZ;}`;
const vs=`out vec3 vW,vN,vP,vV;uniform float uZs;uniform vec3 uBr;uniform float uBz;void main(){vec4 w=modelMatrix*vec4(position,1.);if(uBr.x>0.)w.xy*=1.+uBr.x*(1.-smoothstep(uBz,uBz+7.,position.z))*(cos(uBr.y*(atan(w.y,w.x)-uBr.z))+(uBr.y<2.5?.7:0.))/max(1.,length(w.xy));vW=w.xyz;vP=position;vN=normalize(mat3(modelMatrix)*normal);vV=normalize(mat3(viewMatrix)*vec3(vN.xy,vN.z/(uZs*uZs)));gl_Position=projectionMatrix*(viewMatrix*w);}`;
const fs=`precision highp float;precision highp int;layout(location=0) out vec4 oC;layout(location=1) out vec4 oD;
in vec3 vN,vP,vV;${cut}${hatchGLSL}
uniform vec3 uWash,uInk,uPaper,uL,uTint,uCCol,uHot;uniform float uPlain,uTintA,uPitch,uW,uFade,uSel,uId,uCR,uHeat,uFlip;uniform int uHatch,uShade,uNC;uniform vec3 uC[12];
void main(){if(gone(vW))discard;vec3 c;vec3 n;float depth=-(viewMatrix*vec4(vW,1.)).z,cutf=0.;vec3 ink=mix(uInk,uHot,uHeat);
 float s=0.;for(int i=0;i<12;i++){if(i>=uNC)break;s=max(s,uC[i].z*(1.-smoothstep(uCR*.7,uCR*1.2,distance(vW.xy,uC[i].xy))));}
 vec3 base=mix(mix(uWash,uTint,uTintA),uCCol,s);
 if(gl_FrontFacing){n=normalize(vN);vec3 v=normalize(cameraPosition-vW);
  // light fixed to the sheet, upper left, as in every drawing office
  float d=dot(normalize(vV),uL),tone=clamp(.52-.62*d,0.,1.);
  c=base*(1.02-.2*tone);
  float side=1.-abs(n.z);
  if(uPlain<.5&&uShade==1&&side>.6){float r=length(vP.xy),a=atan(vP.y,vP.x),k=floor(6.2831853*r/(uPitch*.62)/4.+.5)*4.,w=uW*(.15+2.1*tone*tone);float x=a*k/6.2831853;float dd=abs(fract(x)-.5),px=fwidth(x);px=min(px,.5);float ln=1.-smoothstep(w/(uPitch*.62)-px,w/(uPitch*.62)+px,.5-dd);c=mix(c,ink,ln*smoothstep(.34,.6,tone)*.85);}
  else if(uPlain<.5&&uShade==2&&side>.6){float w=uW*(.2+1.8*tone*tone);c=mix(c,ink,hl(vP.z,uPitch*.8,w)*smoothstep(.45,.75,tone)*.7);}
  else c*=1.-.06*tone;
 }else{ // we look into the solid through a cut: this pixel is the cut face. Find where the ray crossed the cutting plane.
  vec3 C=cameraPosition,D=vW-C;float T=-1.;int f=0;
  if(uOwnCut>.5&&uC2>uC1)for(int i=0;i<2;i++){float a=i==0?uC1:uC2;vec2 m=vec2(-sin(a),cos(a));float t=-dot(C.xy,m)/dot(D.xy,m);if(t>0.&&t<1.&&dot((C+D*t).xy,vec2(cos(a),sin(a)))>0.&&t>T){T=t;f=i+1;}}
  if(uOwnSlice>.5&&uSlice>.5){float t=(uSliceZ+uDz-C.z)/D.z;if(t>0.&&t<1.&&t>T){T=t;f=3;}}
  vec3 q=C+D*max(T,0.);vec2 p=f==3?q.xy:vec2(length(q.xy),q.z-uDz);n=f==3?vec3(0.,0.,-1.):f==1?vec3(sin(uC1),-cos(uC1),0.):vec3(-sin(uC2),cos(uC2),0.);
  c=mix(base,uPaper,.12);float h=uPlain>.5?0.:hatch(vec2(p.x,p.y*uFlip),uHatch,uPitch,uW);c=mix(c,ink,h*.78);cutf=1.;depth=-(viewMatrix*vec4(q,1.)).z;}
 c=mix(c,mix(c,ink,.25),uSel);
 oC=vec4(c*uFade,uFade);oD=vec4(uId+cutf*.5+uHeat*.2,n.x+n.y*.37,n.z,depth);}`;
let hk=0;
export function part(mat,{id=1,cut:cu=1,slice=0,shade=1,flip}={}){const m=MAT[mat]||MAT.steel,own={uOwnCut:{value:cu},uBr:{value:new THREE.Vector3()},uBz:{value:1e6},uOwnSlice:{value:slice},uDz:{value:0},uWash:{value:raw(m.wash)},uTint:{value:raw(PAPER)},uTintA:{value:0},uHot:{value:raw('#c23a12')},uHeat:{value:0},uFade:{value:1},uSel:{value:0},uId:{value:id},uHatch:{value:m.hatch},uShade:{value:shade},uFlip:{value:flip??(hk++%2?1:-1)},uNC:{value:0},uC:{value:Array.from({length:12},()=>new THREE.Vector3())},uCCol:{value:raw(PAPER)},uCR:{value:1}};
  const r=new THREE.ShaderMaterial({glslVersion:THREE.GLSL3,uniforms:{...U,...own},vertexShader:vs,fragmentShader:fs,side:THREE.DoubleSide});r.own=own;return r}
/** flat coloured triangles lying on a cut face (the computed field) */
export const flat=own=>new THREE.ShaderMaterial({glslVersion:THREE.GLSL3,uniforms:{...U,...own},vertexColors:true,side:THREE.DoubleSide,vertexShader:`out vec3 vW,vC;void main(){vC=color;vec4 w=modelMatrix*vec4(position,1.);vW=w.xyz;gl_Position=projectionMatrix*viewMatrix*w;}`,
  fragmentShader:`precision highp float;layout(location=0) out vec4 oC;layout(location=1) out vec4 oD;in vec3 vC;${cut}uniform float uFade;void main(){if(gone(vW))discard;oC=vec4(vC*uFade,uFade);oD=vec4(63.5,0.,-1.,-(viewMatrix*vec4(vW,1.)).z);}`});
export class Drawing{
  constructor(canvas){const r=this.r=new THREE.WebGLRenderer({canvas,alpha:true,antialias:false,premultipliedAlpha:true,powerPreference:'high-performance'});r.outputColorSpace=THREE.LinearSRGBColorSpace;r.setClearColor(0,0);r.autoClear=false;
    this.scene=new THREE.Scene();this.camM=new THREE.PerspectiveCamera();this.camM.matrixAutoUpdate=false;this.camM.matrixWorldAutoUpdate=false;this.M=new THREE.Matrix4();
    const q=this.q=new THREE.ShaderMaterial({glslVersion:THREE.GLSL3,uniforms:{tC:{value:null},tD:{value:null},uPx:{value:new THREE.Vector2()},uK:{value:1},uInk:U.uInk,uZ:{value:1},uIn:{value:1}},transparent:true,depthTest:false,depthWrite:false,blending:THREE.CustomBlending,blendSrc:THREE.OneFactor,blendDst:THREE.OneMinusSrcAlphaFactor,
      vertexShader:`out vec2 vU;void main(){vU=uv;gl_Position=vec4(position.xy,0.,1.);}`,
      fragmentShader:`precision highp float;in vec2 vU;out vec4 o;uniform sampler2D tC,tD;uniform vec2 uPx;uniform float uK,uZ,uIn;uniform vec3 uInk;
vec2 edge(vec4 a,vec2 d){vec4 b=texture(tD,vU+d*uPx),c=texture(tD,vU-d*uPx);float ia=floor(a.r),e=0.,k=0.;
 // different part, or cut face against anything else
 float di=max(step(.45,abs(b.r-a.r)),step(.45,abs(c.r-a.r)));float curv=abs(b.a+c.a-2.*a.a);
 e=di;k=max(max(distance(a.gb,b.gb),distance(a.gb,c.gb))>.42?1.:0.,curv>uZ?1.:0.);return vec2(e,k);}
void main(){vec4 c=texture(tC,vU),a=texture(tD,vU);float e=0.,k=0.;vec2 E;
 for(int i=0;i<4;i++){float t=float(i)*.785398;vec2 d=vec2(cos(t),sin(t));E=edge(a,d*uK*${(WEIGHT.outline*.62).toFixed(2)});e=max(e,E.x);E=edge(a,d*uK*${(WEIGHT.crease*.7).toFixed(2)});k=max(k,E.y);
  {vec4 b=texture(tD,vU+d*uPx*uK*${(WEIGHT.cut*.55).toFixed(2)}),f=texture(tD,vU-d*uPx*uK*${(WEIGHT.cut*.55).toFixed(2)});float ca=step(.45,fract(a.r)),cb=step(.45,fract(b.r)),cf=step(.45,fract(f.r));if((ca+cb+cf)>.5&&(abs(b.r-a.r)>.45||abs(f.r-a.r)>.45))e=1.;}}
 float ink=max(e,k*.72)*uIn;o=vec4(mix(c.rgb,uInk,ink),max(c.a,ink*step(.001,max(c.a,e))));}`});
    this.quad=new THREE.Mesh(new THREE.PlaneGeometry(2,2),q);this.quad.frustumCulled=false;this.qs=new THREE.Scene();this.qs.add(this.quad);this.qc=new THREE.Camera()}
  /** drawn at least at two pixels per screen pixel and scaled down by the browser: that is the antialiasing (ids cannot be averaged) */
  size(W,H,dpr,ss=2){dpr=Math.max(dpr,ss);this.r.setPixelRatio(dpr);this.r.setSize(W,H,false);const w=Math.round(W*dpr),h=Math.round(H*dpr);this.rt?.dispose();const rt=this.rt=new THREE.WebGLRenderTarget(w,h,{count:2,samples:0,depthBuffer:true,minFilter:THREE.LinearFilter,magFilter:THREE.LinearFilter,generateMipmaps:false});
    rt.textures[1].type=THREE.HalfFloatType;rt.textures[1].minFilter=rt.textures[1].magFilter=THREE.NearestFilter;this.q.uniforms.tC.value=rt.textures[0];this.q.uniforms.tD.value=rt.textures[1];this.q.uniforms.uPx.value.set(1/w,1/h);this.q.uniforms.uK.value=dpr}
  /** place = {x,y,top,k,lift}: sheet position of the axis, machine z that touches the paper, axial growth 0..1 */
  camera(view,place){const{x,y,top,k,lift=0}=place,M=this.M.set(-1,0,0,x, 0,1,0,y, 0,0,-k,top*k+lift, 0,0,0,1),c=this.camM;c.matrixWorldInverse.multiplyMatrices(view.cam.matrixWorldInverse,M);c.matrixWorld.copy(c.matrixWorldInverse).invert();c.projectionMatrix.copy(view.cam.projectionMatrix);c.projectionMatrixInverse.copy(view.cam.projectionMatrixInverse);U.uZs.value=k}
  render(view){const z=view.pxPerMm;U.uPitch.value=pitchFor(z);U.uW.value=WEIGHT.hatch/2/z;this.q.uniforms.uZ.value=Math.max(.35,2.2/z);const r=this.r;r.setRenderTarget(this.rt);r.clear();r.render(this.scene,this.camM);r.setRenderTarget(null);r.clear();r.render(this.qs,this.qc)}
  clear(){this.r.setRenderTarget(null);this.r.clear()}
}
