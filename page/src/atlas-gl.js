// The sheet's drawing: every motor's section evaluated in the fragment shader from its own dimensions (analysis/em/em2d.py, Geo and mesh code), so it is exact at any size.
// A motor stands on the paper as a solid: its section is the top face and its height is its true stack length.
import {raw,PAPER,INK,INK2,FAINT,RED,MAT,HEAT,WEIGHT,hatchGLSL,FLUX} from './ink.js';
const v3=c=>{const k=raw(c);return`vec3(${[k.r,k.g,k.b].map(x=>x.toFixed(4))})`};
const HEAD=`#version 300 es
precision highp float;precision highp int;precision highp sampler2D;
`;
const PV=HEAD+`layout(location=0) in vec2 aQ;layout(location=1) in vec4 a0;layout(location=2) in vec4 a1;layout(location=3) in vec4 a2;
uniform mat4 uVP;uniform vec3 uEye;uniform vec2 uSh;uniform float uPxK;uniform sampler2D uT;
out vec2 vP;flat out vec4 vA,vB,vC,vD,vE,vS;flat out vec2 vO;flat out vec4 vL;flat out float vL2;flat out float vHi;uniform float uPitch;
void main(){int i=int(a0.x)*5;ivec2 z=ivec2(i%1280,i/1280);vA=texelFetch(uT,z,0);vB=texelFetch(uT,z+ivec2(1,0),0);vC=texelFetch(uT,z+ivec2(2,0),0);vD=texelFetch(uT,z+ivec2(3,0),0);vE=texelFetch(uT,z+ivec2(4,0),0);
 vHi=mix(.55,4.2,a2.z);vec2 c=a0.yz;float L=a0.w,sc=a2.x,ez=uEye.z/sc;float inn=1.-vA.z;float Ro=vA.z>.5?vB.y+vB.z+vB.w+vC.x:vB.x,Rb=vA.z>.5?vB.x:vB.y-vB.z-vB.w-vC.x;
 vec2 E=(uEye.xy-c)/sc;float k=ez/(ez-L);vec2 D=E*(1.-k);          // the top face, thrown on the paper from the eye
 float w=(uVP*vec4(c,0.,1.)).w,pp=uPxK*sc/w;                           // device px per motor mm here
 float m=2./pp+.02*Ro;vec2 lo=min(min(vec2(-Ro),D-Ro*k),uSh*L*vHi-Ro)-m,hi=max(max(vec2(Ro),D+Ro*k),uSh*L*vHi+Ro)+m;
 vP=mix(lo,hi,aQ);vO=E;vL=vec4(L,Ro,Rb,k);vS=a1;gl_Position=uVP*vec4(c+vP*sc,0.,1.);vE.w=pp;vL2=uPitch/sc;vE.z=a2.y;}`;
const PF=HEAD+`in vec2 vP;flat in vec4 vA,vB,vC,vD,vE,vS;flat in vec2 vO;flat in vec4 vL;out vec4 o;
uniform vec3 uEye;uniform vec2 uSh;uniform float uDpr,uHeatA;
#define uPitch vL2
flat in float vL2;flat in float vHi;
const float PI=3.14159265;
const vec3 PAPER=${v3(PAPER)},INK=${v3(INK)},INK2=${v3(INK2)},RED=${v3(RED)},LAM=${v3(MAT.lam.wash)},COFE=${v3(MAT.cofe.wash)},STEEL=${v3(MAT.steel.wash)},CUA=${v3(MAT.copper.wash)},CUB=${v3(MAT.cuB.wash)},CUC=${v3(MAT.cuC.wash)},MN=${v3(MAT.magN.wash)},MS=${v3(MAT.magS.wash)},MX=${v3(MAT.magX.wash)};
const vec3 H1=${v3(HEAT[1])},H2=${v3(HEAT[2])},H3=${v3(HEAT[3])},H4=${v3(HEAT[4])};
float HP=1.;
${hatchGLSL.replaceAll('fwidth(x)','(HP*1.2)')}
float px,lk,far;                                                           // mm per device pixel on the face, line scale
float cov(float d){return clamp(.5+d/px,0.,1.);}
float ln(float d,float w){float h=max(.5*w*uDpr*lk*px,.0);return clamp((h-abs(d))/px+.5,0.,1.)*min(1.,2.*h/px)*far;}
vec3 heat(float u){return u<.33?mix(H1,H2,u*3.):u<.72?mix(H2,H3,(u-.33)/.39):mix(H3,H4,(u-.72)/.28);}
float seg(vec2 p,vec2 a,vec2 b){vec2 q=p-a,d=b-a;return length(q-d*clamp(dot(q,d)/dot(d,d),0.,1.));}
/* d outside(+) of the hull of circle 0,r0 and circle c,r1 */
float hull(vec2 p,vec2 c,float r0,float r1){float h=length(c);if(h<1e-3)return length(p)-max(r0,r1);vec2 u=c/h;p=vec2(abs(p.x*u.y-p.y*u.x),dot(p,u));float b=(r0-r1)/h,a=sqrt(max(0.,1.-b*b)),k=dot(p,vec2(-b,a));if(k<0.)return length(p)-r0;if(k>a*h)return length(p-vec2(0.,h))-r1;return dot(p,vec2(a,b))-r0;}
void main(){
 float L=vL.x,Ro=vL.y,Rb=vL.z,k=vL.w,Rpx=Ro*vE.w,fade=vS.w;vec2 P=vP,q=vO+(P-vO)/k;px=length(fwidth(q))*.70711;lk=clamp(Rpx/uDpr/105.,.2,1.);far=smoothstep(7.,34.,Rpx/uDpr);
 float hs=hull(P,vO*(1.-k),Ro,Ro*k),pp=px*k;
 // shadow on the paper, with the light that comes through the bore
 float sh=hull(P,uSh*L*vHi,Ro,Ro),lit=length(P-uSh*L*vHi)-Rb,ds=max(sh,-lit);
 float sA=clamp(.5-ds/pp,0.,1.)*mix(.35,1.,far);float hp=uPitch;HP=pp;sA*=mix(.10,.22,(vHi-.55)/3.65)+.30*hatch(P,31,hp,.3*uDpr*pp)*smoothstep(2.,4.5,hp/pp/uDpr);
 float a=clamp(.5-hs/pp,0.,1.);if(a<=0.&&sA<=0.)discard;
 vec3 col=INK;float al=sA;                                             // paper seen through is left transparent
 float r=length(q);bool dead=vS.z>.5&&vS.z<1.5,burnt=vS.z>1.5;int Q=int(vA.x);float p=vA.y,d=vA.z>.5?-1.:1.;
 vec3 iron=vE.x>.5?COFE:LAM,yoke=vE.y>.5?COFE:STEEL;
 float tc=cov(Ro-r),bc=cov(r-Rb);
 if(a>0.&&tc<1.){ // outer wall
  vec2 dl=P-q;float A=dot(dl,dl),B=dot(q,dl),C=dot(q,q)-Ro*Ro,u=(-B-sqrt(max(0.,B*B-A*C)))/max(A,1e-6);vec2 n=normalize(q+dl*clamp(u,0.,1.));float z=L*(1.-clamp(u,0.,1.)),nl=dot(n,normalize(vec2(-.6,.8)));
  vec3 w=(d>0.?iron:yoke)*(.80+.2*nl);float zp=px*L/max(length(dl),1e-3),Pz=uPitch*.8;HP=zp;w=mix(w,INK,.5*hl(z,Pz,.3*uDpr*zp)*smoothstep(2.,4.,Pz/zp/uDpr)*(.55-.45*nl));
  w=mix(w,INK,max(ln(hs/k,${WEIGHT.outline.toFixed(2)}),ln(r-Ro,${WEIGHT.outline.toFixed(2)})));col=mix(col,w,a);al=mix(al,1.,a);}
 if(r<Rb+px){ // down the bore
  vec2 dl=P-q;float A=dot(dl,dl),B=dot(q,dl),C=dot(q,q)-Rb*Rb,u=A>1e-6?(-B+sqrt(max(0.,B*B-A*C)))/A:9.;float ou=length(P)-Rb;vec2 n=-normalize(q+dl*min(u,1.));float nl=dot(n,normalize(vec2(-.6,.8)));
  vec3 w=(d>0.?yoke:iron)*(.70+.2*nl);float in0=clamp(.5+ou/pp,0.,1.);w=mix(w,INK,ln(ou/k,1.));float ba=in0;col=mix(INK,w,ba);al=mix(sA,1.,ba);}
 if(tc*bc>0.){HP=px;
  vec3 c;vec2 e=vec2(-q.x,q.y);float th=atan(e.y,e.x);if(th<0.)th+=2.*PI;
  float Rs=vB.y,g=vB.z,hm=vB.w,hry=vC.x,hsy=vC.y,bt=vC.z,bo=vC.w,ht=vD.x,h2=ht+vD.y,al_=vD.z,tp=2.*PI/float(Q),pq=PI/p;
  float s=d*(r-Rs),ry=vB.x-d*hsy,sy=d*(r-ry),w=d*(Rs-r)-g;            // s into the stator from its bore, w into the rotor from the magnet face
  float vT=smoothstep(2.2,5.,tp*Rs/px),vM=smoothstep(2.2,5.,pq*Rs/px),hf=smoothstep(2.6,4.6,uPitch/px/uDpr),hw=.31*uDpr*px*lk;
  vec3 cuH=heat(vS.y);if(burnt)cuH=vec3(.17,.10,.09);
  if(s>-.5*g){ // ---- stator
   int kt=int(floor(th/tp));float af=(fract(th/tp)-.5)*tp,aa=abs(af),Y=r*sin(aa),at=asin(min(.98,bt*.5/r)),mid=r*(tp*.5-aa);
   vec3 cavg=mix(cuH,iron,clamp(bt/(tp*r),0.,1.)),cf=PAPER,ink3=vec3(0.);float ink=0.;
   if(vT>0.){
    float ao=tp*.5-asin(min(.95,bo*.5/r)),x=clamp((s-ht)/max(h2-ht,1e-3),0.,1.),hA=mix(ao,at+.18*(tp*.5-at),x),dT=bt*.5-Y;
    float tip=min(h2-s,r*(hA-aa)),ir=max(max(dT,tip),sy),slot=min(s-h2,-sy);
    int sec=(6*((kt*int(p))%Q))/Q;float sg=(sec%2==0)?1.:-1.;int ph=sec%3;ph=ph==0?0:3-ph;
    vec3 cu=ph==0?CUA:ph==1?CUB:CUC;cu=mix(cu,cuH,uHeatA);if(burnt)cu=mix(cuH,vec3(.62,.2,.08),.55*smoothstep(1.2*(tp*Rs-bt)*.12,0.,abs(ir)));
    float ch=hatch(e,33,uPitch,hw)*hf;cu=mix(cu,INK,ch*.55);
    // current now, in this side of the coil: towards the reader a dot, away a cross (analysis/em/em2d.py winding(), torque-making angle)
    float rc=(Rs+d*h2+ry)*.5,cw=rc*(tp*.5-asin(min(.98,bt*.5/rc))),ra=.30*min(cw,abs(ry-Rs-d*h2));
    if(ra/px>3.){float I=sin(vD.w+float(sec)*PI/3.+p*PI/float(Q)-p*vS.x-PI*.5)*(af>0.?1.:-1.),m=sqrt(abs(I));vec2 z=vec2(r*cos(aa)-rc,Y-bt*.5-cw*.5);float zl=length(z);
      float mk=I<0.?cov(ra*.42*m-zl):max(ln(z.x-z.y,1.5),ln(z.x+z.y,1.5))*cov(ra*.95*m-zl)*step(.05,m);float on=smoothstep(3.,6.,ra/px);
      cu=mix(cu,mix(cu,PAPER,.55),cov(ra-zl)*on);cu=mix(cu,INK,max(ln(zl-ra,1.),mk)*on*.9);}
    vec3 fe=mix(iron,INK,hatch(e,41,uPitch,hw)*hf*.62);
    cf=mix(cf,cu,cov(slot));cf=mix(cf,fe,cov(ir));
    ink=max(ln(ir,${WEIGHT.outline.toFixed(2)})*cov(s+.5*px),ln(mid,.8)*cov(slot));}
   float zone=cov(s-ht);cavg=mix(iron,cavg,zone);cavg=mix(cavg,iron,cov(sy));
   c=mix(cavg,cf,vT);c=mix(c,INK,ink*vT);c=mix(PAPER,c,cov(s));c=mix(c,INK,ln(s,${WEIGHT.outline.toFixed(2)})*mix(.8,step(.0,.5),vT)*(vT>0.?max(1.-vT,cov(r*(tp*.5-asin(min(.95,bo*.5/r))-aa))):1.));
  }else{ // ---- rotor
   float t=th-vS.x;t-=2.*PI*floor(t/(2.*PI));float pf=t/pq,kp=floor(pf),f=pf-kp,ee=(1.-al_)*.5,sgn=mod(kp,2.)<.5?1.:-1.;bool hb=vA.w>1.5;
   float me=r*pq*(min(f,1.-f)-ee);vec3 N=dead?mix(MN,PAPER,.86):MN,S=dead?mix(MS,PAPER,.86):MS,X=dead?mix(MX,PAPER,.86):MX;
   vec3 mavg=mix(hb?X:PAPER,(N+S)*.5,al_),m=mavg;float ink=0.;
   if(vM>0.){vec3 mn=sgn>0.?N:S,mb=hb?X:PAPER;
    float ca=cos(vS.x),sa=sin(vS.x);vec2 er=vec2(ca*e.x+sa*e.y,-sa*e.x+ca*e.y);float mh=dead?0.:hatch(er,40,uPitch,hw)*hf*.42;
    m=mix(mix(mb,INK,hb?mh:0.),mix(mn,INK,mh),cov(me));ink=ln(me,${WEIGHT.outline.toFixed(2)});if(dead)ink*=.6;
    float hpx=hm/px;if(hpx>11.*uDpr){bool side=hb&&me<0.;float cA=side?(f>.5?1.:0.):.5,rm=Rs-d*(g+hm*.5),da=(f-cA)*pq;vec2 z=vec2(r*cos(da)-rm,r*sin(da));float dir=side?(f>.5?1.:-1.)*sgn*(d>0.?-1.:1.):sgn;if(side)z=vec2(z.y,z.x);z.x*=dir;
      float wd=side?2.*ee*pq*rm:hm,l=min(.32*hm,.34*wd);float arr=min(seg(z,vec2(-l,0.),vec2(l,0.)),min(seg(z,vec2(l,0.),vec2(l*.35,l*.42)),seg(z,vec2(l,0.),vec2(l*.35,-l*.42))));
      m=mix(m,INK,ln(arr,dead?.7:1.3)*smoothstep(11.,18.,hpx/uDpr)*(dead?.45:.9));}
    m=mix(mavg,m,vM);ink*=vM;}
   float ca=cos(vS.x),sa=sin(vS.x);vec2 er=vec2(ca*e.x+sa*e.y,-sa*e.x+ca*e.y);vec3 yk=mix(yoke,INK,hatch(er*vec2(1.,-1.),32,uPitch,hw)*hf*.62);
   c=mix(PAPER,m,cov(w));c=mix(c,INK,ink*cov(w)*cov(hm-w));c=mix(c,yk,cov(w-hm));c=mix(c,INK,max(ln(w,1.1),ln(w-hm,1.1)));
  }
  float rim=max(max(clamp(1.2-abs(r-Ro+.5*px)/px,0.,1.)*mix(mix(.30,.62,smoothstep(4.,9.,Rpx/uDpr)),0.,far),ln(r-Ro+.4*px,${WEIGHT.cut.toFixed(2)})),ln(r-Rb-.4*px,${WEIGHT.outline.toFixed(2)}));c=mix(c,INK,rim);
  if(vS.z>.5){c=mix(c,PAPER,burnt?.10:.30);}
  float m=tc*bc;col=mix(col,c,m);al=mix(al,1.,m);}
 // from afar a motor is a stamp: the colour of its copper fills the bore, so heat reads as a map
 {float st=1.-smoothstep(4.5,10.,Rpx/uDpr);if(st>0.&&!dead){float m=clamp(.5+(Ro-length(P))/pp,0.,1.)*(1.-tc*bc)*st*.20;vec3 h=burnt?vec3(.17,.10,.09):heat(vS.y);col=mix(col,h,m);al=mix(al,1.,m);}if(st>0.&&tc*bc>0.&&!dead)col=mix(col,burnt?vec3(.17,.10,.09):heat(vS.y),st*.42*tc*bc);if(st>0.&&!dead)col=mix(col,INK,st*tc*bc*(.12+.12*(vHi-.55)));}
 al*=fade;o=vec4(col*al,al);}`;
// ruled paper: a millimetre net that steps by tens, and the drawing frame
const GV=HEAD+`layout(location=0) in vec2 aQ;uniform mat4 uVP;uniform vec4 uBox;uniform vec2 uOrg;out vec2 vW;void main(){vec2 p=mix(uBox.xy,uBox.zw,aQ);vW=p;gl_Position=uVP*vec4(p-uOrg,0.,1.);}`;
const GF=HEAD+`in vec2 vW;out vec4 o;uniform vec4 uBox;uniform float uDpr,uFade;const vec3 INK=${v3(INK)},FAINT=${v3(FAINT)};
float net(float s,float w){vec2 f=fwidth(vW)/s,g=abs(fract(vW/s+.5)-.5);vec2 l=clamp(w*uDpr*.5+.5-g/f,0.,1.);return max(l.x,l.y)*smoothstep(9.,34.,1./max(f.x,f.y)/uDpr);}
void main(){float a=max(max(net(10.,.7)*.5,net(100.,.8)*.8),net(1000.,1.)*1.);float m=length(fwidth(vW))*.707;vec2 b=min(vW-uBox.xy,uBox.zw-vW);float e=min(b.x,b.y);
 float in0=clamp(.5+(e-120.)/m,0.,1.);a*=in0*uFade;float f=max(clamp(1.1*uDpr+.5-abs(e-120.)/m,0.,1.),clamp(.5*uDpr+.5-abs(e-3.*m)/m,0.,1.)*.8);vec3 c=mix(FAINT,INK,f);a=max(a,f*uFade);o=vec4(c*a,a);}`;
const LV=HEAD+`layout(location=0) in vec2 aQ;layout(location=1) in vec4 a0;layout(location=2) in vec4 a1;layout(location=3) in vec4 a2;uniform mat4 uVP;uniform vec2 uRes,uOff,uK;uniform float uDpr;out vec4 vC;out float vS,vD;flat out float vW,vH;
void main(){float z=a2.y>0.?0.:a2.w;vec4 A=uVP*vec4(a0.xy-uOff,z,1.),B=uVP*vec4(a0.zw-uOff,z,1.);vec2 a=A.xy/A.w*uRes*.5,b=B.xy/B.w*uRes*.5,t=b-a;float l=length(t);t=l>1e-4?t/l:vec2(1.,0.);vec2 n=vec2(-t.y,t.x);float h=a2.x*uK.x*uDpr*.5+1.;vec2 p=mix(a-t*.5,b+t*.5,aQ.x)+n*(aQ.y*2.-1.)*h;vS=(aQ.y*2.-1.)*h;vW=a2.x*uK.x*uDpr*.5;vH=a2.y;vD=mix(a2.z,a2.w,aQ.x)/uDpr;vC=a1;vC.a*=uK.y;gl_Position=vec4(p/uRes*2.,0.,1.);}`;
const LF=HEAD+`in vec4 vC;in float vS,vD;flat in float vW,vH;out vec4 o;void main(){float a=clamp(vW+.5-abs(vS),0.,1.)*vC.a;if(vH>0.)a*=step(fract(vD/vH),.62);o=vec4(vC.rgb*a,a);}`;
// from afar a motor is one speck in its own place: inked where it is good, glowing where it runs hot, washed out under water
const SV=HEAD+`layout(location=0) in vec4 a0;layout(location=1) in vec4 a1;uniform mat4 uVP;uniform vec2 uOff,uRes;uniform vec4 uB[32];uniform int uNb;uniform float uDpr,uPxK,uFade;out vec4 vC;out float vR;
const vec3 INK=${v3(INK)},SEA=${v3(FLUX[2][1])},PAPER=${v3(PAPER)},HOT=${v3(HEAT[3])},EMB=vec3(.93,.38,.08);
void main(){gl_Position=uVP*vec4(a0.xy-uOff,0.,1.);float pp=uPxK/gl_Position.w,ring=76.*pp/uDpr,hot=a0.z,hi=a0.w;vec3 c=mix(INK,HOT,smoothstep(.62,.86,hot));c=mix(c,EMB,smoothstep(.95,1.25,hot));float al=mix(.36,.95,hi),d=mix(1.2,1.7,hi);al=mix(al,.92,smoothstep(.7,1.,hot));d=mix(d,1.9,smoothstep(.8,1.1,hot));
 if(a1.x>.5&&a1.x<1.5){c=mix(SEA,INK,.42);al=.85;d=1.35;}if(a1.x>1.5){c=INK;al=.22;d=1.2;}
 d=max(d,min(ring*.40,7.))*uDpr;vR=d*.5;vC=vec4(c,al*a1.y*uFade);gl_PointSize=d+1.5;vec2 sp=(gl_Position.xy/gl_Position.w*vec2(.5,-.5)+.5)*uRes/uDpr;for(int i=0;i<uNb;i++)if(sp.x>uB[i].x-1.&&sp.x<uB[i].z+1.&&sp.y>uB[i].y&&sp.y<uB[i].w)vC.a=0.;if(vC.a<.01)gl_Position=vec4(2.,2.,2.,1.);}`;
const SF=HEAD+`in vec4 vC;in float vR;out vec4 o;void main(){float r=length(gl_PointCoord-.5)*(vR*2.+1.5),a=clamp(vR+.5-r,0.,1.)*vC.a;o=vec4(vC.rgb*a,a);}`;
const TV=HEAD+`layout(location=0) in vec2 aQ;layout(location=1) in vec4 a0;layout(location=2) in vec4 a1;layout(location=3) in vec4 a2;uniform mat4 uVP;uniform vec2 uRes;out vec2 vU;out vec4 vC;
void main(){vec4 c=uVP*vec4(a0.xy,0.,1.);float k=floor(a2.z/4.+.001),co=a2.z-4.*k;vec2 s;if(k<.5)s=floor((c.xy/c.w*.5+.5)*uRes+a2.xy+.5)+mix(vec2(0.),floor(a0.zw+.5),aQ);else{float g=(k/1000.-.5)*6.2831853;vec2 q=a2.xy+a0.zw*aQ;s=(c.xy/c.w*.5+.5)*uRes+vec2(q.x*cos(g)-q.y*sin(g),q.x*sin(g)+q.y*cos(g));}vU=vec2(mix(a1.x,a1.z,aQ.x),mix(a1.w,a1.y,aQ.y));vC=vec4(co,co,co,a2.w);gl_Position=vec4(s/uRes*2.-1.,0.,1.);}`;
const TF=HEAD+`in vec2 vU;in vec4 vC;out vec4 o;uniform sampler2D uX;const vec3 PAPER=${v3(PAPER)},INK=${v3(INK)},RED=${v3(RED)},INK2=${v3(INK2)};void main(){vec4 t=texture(uX,vU);vec3 k=vC.r>1.5?INK2:vC.r>.5?RED:INK;float a=max(t.r,t.g*.92)*vC.a;o=vec4(mix(PAPER,k,t.r)*a,a);}`;

// the land, as an engraved survey: relief lit from the north-west, char and embers where motors run hot, water where their magnets fail.
// uX: distance to the waterline (m, plus on land), relief 0..1, crowd, heat 0..1. uPass 0 lies under the motors; 1 is the water film and the smoke over them
const WF=HEAD+`in vec2 vW;out vec4 o;uniform sampler2D uX;uniform vec4 uBox,uG,uIn;uniform float uDpr,uFade,uTime,uPass,uNear;uniform vec4 uClr[16];uniform vec2 uRes;uniform int uNc;const vec3 INK=${v3(INK)},INK2=${v3(INK2)},PAPER=${v3(PAPER)},SEA=${v3(FLUX[1][1])},DEEP=${v3(FLUX[2][1])},H1=${v3(HEAT[1])},H2=${v3(HEAT[2])},H4=${v3(HEAT[4])};
float h2(vec2 p){p=fract(p*vec2(123.34,456.21));p+=dot(p,p+45.32);return fract(p.x*p.y);}uniform sampler2D uN;float fb(vec2 p){return textureLod(uN,p/64.,0.).r;}float ns(vec2 p){return textureLod(uN,p/64.,0.).g;}
vec4 tx(vec2 w){vec2 s=uG.xy,p=(w-uG.zw)/(uBox.zw-uG.zw)*s-.5,i=floor(p),f=fract(p);f=f*f*(3.-2.*f);return texture(uX,(i+f+.5)/s);}
float burn(vec4 t,float n){return smoothstep(.72,1.10,t.a+.34*(n-.5))*smoothstep(.04,.30,t.b);}
// the bare ground: tone, heat, relief light, snow; no strokes
vec3 tone(vec4 t,float n,out float den,out float lit){  float e=170.;vec2 g=vec2(tx(vW+vec2(e,0.)).g-tx(vW-vec2(e,0.)).g,tx(vW+vec2(0.,e)).g-tx(vW-vec2(0.,e)).g);den=smoothstep(.10,.55,t.b);lit=dot(g,vec2(.62,-.78))*3.4*den;float snow=smoothstep(.62,.90,t.g+.07*(n-.5))*den;
  vec3 c=PAPER;c=mix(c,PAPER*vec3(.925,.912,.875),den*(1.-snow));
  c=mix(c,H1,.42*smoothstep(.45,.95,t.a+.12*(n-.5))*den*(1.-snow));c=mix(c,H2,.34*smoothstep(.74,1.10,t.a+.2*(n-.5))*den);
  c=mix(c,INK2,.50*clamp(-lit,0.,1.));c=mix(c,vec3(1.,.996,.975),clamp(.95*snow+.75*clamp(lit,0.,1.),0.,1.)*(1.-.75*clamp(-lit*1.6,0.,1.)));
  return c;}
void main(){float mm=length(fwidth(vW))*.707;vec2 bb=min(vW-uIn.xy,uIn.zw-vW);float in0=clamp(.5+min(bb.x,bb.y)/mm,0.,1.);
 vec4 t=tx(vW);float n=fb(vW/520.),d=t.r*1000.+(n-.5)*70.,land=clamp(.5+d/mm,0.,1.),dep=max(-d,0.);
 float u0=pow(dep/95.,.72),u=u0-.22*sin(uTime*.55+n*9.),fu=max(fwidth(u0),1e-4),wl=(1.-smoothstep(.45*uDpr,.45*uDpr+1.,abs(fract(u+.5)-.5)/fu))*smoothstep(.4,.9,u)*(1.-smoothstep(.22,.5,fu))*exp(-u/6.5);
 // slack ripples in open water
 if(dep>200.){vec2 q=vW/vec2(360.,96.);q.x+=uTime*.05+floor(q.y)*.37;float r=h2(floor(q)),x=fract(q.x)-.5,y=(fract(q.y)-.5-.10*sin(x*9.+uTime*.8+r*6.))*96.;float ap=(1.-smoothstep(.4*uDpr,.4*uDpr+1.,abs(y)/mm))*smoothstep(.40,.22,abs(x))*step(.80,r)*(1.-smoothstep(16.,30.,mm*uDpr));wl=max(wl,ap*.42*smoothstep(260.,700.,dep));}
 if(uPass<.5){
  float den,lit;vec3 c=tone(t,n,den,lit);
  float ch=burn(t,n),n2=fb(vW/130.);c=mix(c,H4*.62,ch*(.34+.44*smoothstep(.35,.7,n2)));
  // stipple: a dot to a cell, more of them the hotter the ground
  if(t.a>.6&&den>.05){float cell=exp2(round(log2(5.2*mm*uDpr)));vec2 q=vW/cell,i=floor(q);float r=h2(i),r2=h2(i+17.),want=smoothstep(.62,1.20,t.a)*den*.85;vec2 a=vec2(r2,h2(i+5.))*.5+.25;float dd=length(fract(q)-a)*cell/mm,rad=(.42+.5*r2)*uDpr;c=mix(c,H4*.45,(1.-smoothstep(rad-.5,rad+.6,dd))*step(r,want)*.80);}
  // embers breathe
  if(ch>.01){float m=fb(vW/210.+31.),k=smoothstep(.60,.80,m)*ch,br=.55+.45*sin(uTime*1.3+ns(vW/330.)*14.);c=mix(c,vec3(1.,.47,.12),k*(.35+.55*br));c=mix(c,vec3(1.,.83,.45),smoothstep(.72,.86,m)*ch*br*.8);}
  vec3 w=mix(mix(PAPER,SEA,.55),mix(SEA,DEEP,.28),1.-exp(-dep/1500.));w=mix(w,PAPER,.35*exp(-dep/110.));w=mix(w,INK2,.10*clamp(-lit,0.,1.));w=mix(w,INK,wl*.62);
  c=mix(w,c,land);float co=1.-smoothstep(.85*uDpr,.85*uDpr+1.,abs(d)/mm);c=mix(c,INK,co*.92);
  float a=mix(uFade,uFade*.55,uNear);o=vec4(c,1.)*in0*a;}
 else{vec3 w=mix(SEA,PAPER,.45);float a=(1.-land)*mix(.40,.10,uNear),l=(1.-land)*wl*mix(.55,.22,uNear);
  float sm=0.;vec2 wd=vec2(.86,.5);if(t.a>.3||t.b<.3)for(int i=1;i<4;i++){vec2 q=vW-wd*float(i)*330.;sm+=burn(tx(q),fb(q/520.))*(1.-.22*float(i));}sm*=.45;float pl=fb((vW-wd*uTime*46.)/vec2(700.,470.))*.6+fb((vW-wd*uTime*78.)/240.)*.4;float s=clamp(sm,0.,1.)*smoothstep(.36,.66,pl)*mix(.80,.16,uNear);vec3 sc=mix(INK2,PAPER,.30+.35*pl);
  // smoke lies over the water film, both premultiplied
  vec4 wf=vec4(w*a,a);wf=mix(wf,vec4(INK2,1.),l);o=(vec4(sc*s,s)+wf*(1.-s))*in0*uFade;
  vec2 sp=vec2(gl_FragCoord.x,uRes.y-gl_FragCoord.y)/uDpr;float cl=0.;if(uNc>0){for(int i=0;i<uNc;i++){vec4 b=uClr[i];vec2 m=(b.xy+b.zw)*.5,hs=(b.zw-b.xy)*.5,q=abs(sp-m)-hs+min(12.,hs.y);float e=length(max(q,0.))+min(max(q.x,q.y),0.)-min(12.,hs.y)+(fb(vW/(mm*uDpr*14.))-.5)*10.;float wide=smoothstep(280.,520.,b.z-b.x),F=mix(8.,clamp((b.z-b.x)*.25,12.,200.),wide);cl=max(cl,1.-smoothstep(-6.,F,e+(n-.5)*F*.5*wide));}}if(cl>.01){float dn,li;vec3 gr=mix(mix(mix(PAPER,SEA,.55),mix(SEA,DEEP,.28),1.-exp(-dep/1500.)),mix(tone(t,n,dn,li),PAPER,.25),land);o=mix(o,vec4(gr,1.),cl*.90);}}
}`;

export class SheetGL{
  constructor(canvas){const gl=this.gl=canvas.getContext('webgl2',{alpha:false,antialias:false,depth:false,stencil:false,powerPreference:'high-performance'});if(!gl)throw Error('no webgl2');
    const sh=(t,s)=>{const o=gl.createShader(t);gl.shaderSource(o,s);gl.compileShader(o);return o},prog=(v,f)=>{const p=gl.createProgram(),a=sh(gl.VERTEX_SHADER,v),b=sh(gl.FRAGMENT_SHADER,f);gl.attachShader(p,a);gl.attachShader(p,b);gl.linkProgram(p);if(!gl.getProgramParameter(p,gl.LINK_STATUS))throw Error('atlas shader: '+gl.getShaderInfoLog(a)+gl.getShaderInfoLog(b)+gl.getProgramInfoLog(p));
      const u={},n=gl.getProgramParameter(p,gl.ACTIVE_UNIFORMS);for(let i=0;i<n;i++){const k=gl.getActiveUniform(p,i).name;u[k]=gl.getUniformLocation(p,k)}return{p,u}};
    this.P={puck:prog(PV,PF),net:prog(GV,GF),line:prog(LV,LF),speck:prog(SV,SF),text:prog(TV,TF),wash:prog(GV,WF)};
    const q=gl.createBuffer();gl.bindBuffer(gl.ARRAY_BUFFER,q);gl.bufferData(gl.ARRAY_BUFFER,new Float32Array([0,0,1,0,0,1,1,1]),gl.STATIC_DRAW);
    const mk=()=>{const va=gl.createVertexArray(),b=gl.createBuffer();gl.bindVertexArray(va);gl.bindBuffer(gl.ARRAY_BUFFER,q);gl.enableVertexAttribArray(0);gl.vertexAttribPointer(0,2,gl.FLOAT,false,0,0);gl.bindBuffer(gl.ARRAY_BUFFER,b);for(let i=0;i<3;i++){gl.enableVertexAttribArray(i+1);gl.vertexAttribPointer(i+1,4,gl.FLOAT,false,48,i*16);gl.vertexAttribDivisor(i+1,1)}return{va,b,cap:0}};
    this.puck=mk();this.line=mk();this.ink=mk();{const va=gl.createVertexArray(),b=gl.createBuffer();gl.bindVertexArray(va);gl.bindBuffer(gl.ARRAY_BUFFER,b);for(const i of[0,1]){gl.enableVertexAttribArray(i);gl.vertexAttribPointer(i,4,gl.FLOAT,false,32,i*16)}this.dots={va,b,cap:0}}this.text=mk();gl.bindVertexArray(null);gl.disable(gl.DEPTH_TEST);gl.enable(gl.BLEND);gl.blendFunc(gl.ONE,gl.ONE_MINUS_SRC_ALPHA);this.canvas=canvas;this.grain();const pc=raw(PAPER);gl.clearColor(pc.r,pc.g,pc.b,1)}
  params(rows,n){const gl=this.gl,W=1280,H=Math.ceil(n*5/W)||1,a=new Float32Array(W*H*4);for(let i=0;i<n;i++)a.set(rows(i),i*20);this.tex=this.tex||gl.createTexture();gl.bindTexture(gl.TEXTURE_2D,this.tex);gl.texImage2D(gl.TEXTURE_2D,0,gl.RGBA32F,W,H,0,gl.RGBA,gl.FLOAT,a);for(const k of[gl.TEXTURE_MIN_FILTER,gl.TEXTURE_MAG_FILTER])gl.texParameteri(gl.TEXTURE_2D,k,gl.NEAREST)}
  letters(cv){const gl=this.gl;this.ltex=this.ltex||gl.createTexture();gl.bindTexture(gl.TEXTURE_2D,this.ltex);gl.pixelStorei(gl.UNPACK_PREMULTIPLY_ALPHA_WEBGL,false);gl.texImage2D(gl.TEXTURE_2D,0,gl.RGBA,gl.RGBA,gl.UNSIGNED_BYTE,cv);gl.generateMipmap(gl.TEXTURE_2D);gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MIN_FILTER,gl.LINEAR_MIPMAP_LINEAR)}
  size(w,h){if(this.canvas.width!=w||this.canvas.height!=h){this.canvas.width=w;this.canvas.height=h}this.gl.viewport(0,0,w,h)}
  begin(){this.gl.clear(this.gl.COLOR_BUFFER_BIT)}
  use(k,f){const gl=this.gl,o=this.P[k];gl.useProgram(o.p);gl.uniformMatrix4fv(o.u.uVP,false,f.vp);if(o.u.uDpr)gl.uniform1f(o.u.uDpr,f.dpr);if(o.u.uPxK)gl.uniform1f(o.u.uPxK,f.pxk);if(o.u.uRes)gl.uniform2f(o.u.uRes,f.w,f.h);return o.u}
  net(f,box,fade){const gl=this.gl,u=this.use('net',f);gl.uniform4f(u.uBox,...box);gl.uniform2f(u.uOrg,f.ox,f.oy);gl.uniform1f(u.uFade,fade);gl.bindVertexArray(this.puck.va);gl.drawArrays(gl.TRIANGLE_STRIP,0,4)}
  inst(o,data,n){const gl=this.gl;gl.bindVertexArray(o.va);gl.bindBuffer(gl.ARRAY_BUFFER,o.b);if(o.cap<n*48){o.cap=n*60;gl.bufferData(gl.ARRAY_BUFFER,o.cap,gl.DYNAMIC_DRAW)}gl.bufferSubData(gl.ARRAY_BUFFER,0,data,0,n*12);gl.drawArraysInstanced(gl.TRIANGLE_STRIP,0,4,n)}
  pucks(f,data,n,heatA){if(!n)return;const gl=this.gl,u=this.use('puck',f);gl.uniform3f(u.uEye,...f.eye);gl.uniform2f(u.uSh,.5,-.62);gl.uniform1f(u.uPitch,this.lite?.001:f.pitch);gl.uniform1f(u.uHeatA,heatA);gl.activeTexture(gl.TEXTURE0);gl.bindTexture(gl.TEXTURE_2D,this.tex);gl.uniform1i(u.uT,0);this.inst(this.puck,data,n)}
  ground(t){const gl=this.gl;this.gtex=this.gtex||gl.createTexture();gl.bindTexture(gl.TEXTURE_2D,this.gtex);gl.texImage2D(gl.TEXTURE_2D,0,gl.RGBA16F,t.w,t.h,0,gl.RGBA,gl.FLOAT,t.d);for(const k of[gl.TEXTURE_MIN_FILTER,gl.TEXTURE_MAG_FILTER])gl.texParameteri(gl.TEXTURE_2D,k,gl.LINEAR);for(const k of[gl.TEXTURE_WRAP_S,gl.TEXTURE_WRAP_T])gl.texParameteri(gl.TEXTURE_2D,k,gl.CLAMP_TO_EDGE);this.gt=t}
  land(f,box,pass,time,fade,near){if(!this.gt||fade<.01)return;const gl=this.gl,u=this.use('wash',f),t=this.gt;gl.uniform4f(u.uBox,t.x,t.y,t.x+t.w*t.c,t.y+t.h*t.c);gl.uniform4f(u.uG,t.w,t.h,t.x,t.y);gl.uniform4f(u.uIn,box[0]+120,box[1]+120,box[2]-120,box[3]-120);gl.uniform2f(u.uOrg,f.ox,f.oy);gl.uniform1f(u.uFade,fade);gl.uniform1f(u.uTime,time%1e4);gl.uniform1f(u.uPass,pass);gl.uniform1f(u.uNear,near);{const c=[...(this.free||[]),...(this.own||[])].slice(0,16);gl.uniform1i(u.uNc,c.length);if(c.length)gl.uniform4fv(u['uClr[0]'],c.flat())}gl.activeTexture(gl.TEXTURE0);gl.bindTexture(gl.TEXTURE_2D,this.gtex);gl.uniform1i(u.uX,0);gl.activeTexture(gl.TEXTURE1);gl.bindTexture(gl.TEXTURE_2D,this.ntex);gl.uniform1i(u.uN,1);gl.activeTexture(gl.TEXTURE0);gl.bindVertexArray(this.puck.va);gl.drawArrays(gl.TRIANGLE_STRIP,0,4)}
  /** paper-grain noise, baked once: r three octaves, g one, repeating every 64 units */
  grain(){const gl=this.gl,N=256,d=new Uint8Array(N*N*4),h=(i,j,k)=>{let x=Math.imul(i+k*131,374761393)+Math.imul(j,668265263);x=Math.imul(x^(x>>>13),1274126177);return((x^(x>>>16))>>>0)/4294967296},v=(x,y,m,k)=>{const i=Math.floor(x),j=Math.floor(y);let f=x-i,g=y-j;f=f*f*(3-2*f);g=g*g*(3-2*g);const a=i%m,b=(i+1)%m,c=j%m,e=(j+1)%m;return(h(a,c,k)*(1-f)+h(b,c,k)*f)*(1-g)+(h(a,e,k)*(1-f)+h(b,e,k)*f)*g};for(let j=0;j<N;j++)for(let i=0;i<N;i++){const x=i/4,y=j/4,o=(j*N+i)*4,a=v(x,y,64,1);d[o]=255*(a*.55+v(x*2,y*2,128,2)*.29+v(x*4,y*4,256,3)*.16);d[o+1]=255*a}
    this.ntex=gl.createTexture();gl.bindTexture(gl.TEXTURE_2D,this.ntex);gl.texImage2D(gl.TEXTURE_2D,0,gl.RGBA,N,N,0,gl.RGBA,gl.UNSIGNED_BYTE,d);for(const k of[gl.TEXTURE_MIN_FILTER,gl.TEXTURE_MAG_FILTER])gl.texParameteri(gl.TEXTURE_2D,k,gl.LINEAR)}
  lines(f,data,n){if(n){const u=this.use('line',f);this.gl.uniform2f(u.uOff,0,0);this.gl.uniform2f(u.uK,1,1);this.inst(this.line,data,n)}}
  /** strokes that stay where they are: sent once, drawn every frame */
  keep(data,n){const gl=this.gl,o=this.ink,V=new DataView(new ArrayBuffer(n*80)),I=new Uint32Array(n*6),c=(x)=>Math.max(-32768,Math.min(32767,Math.round(x)));o.n=n;let b=0; // one mesh, 20 bytes a corner: ends in mm, colour, width in 1/100 px, corner. One stroke to an instance was a thousand times slower
    for(let i=0;i<n;i++){const k=i*12;for(let q=0;q<4;q++){for(let e=0;e<4;e++){V.setInt16(b,c(data[k+e]),true);b+=2}for(let e=0;e<4;e++)V.setUint8(b++,Math.round(data[k+4+e]*255));V.setUint8(b++,Math.min(255,Math.round(data[k+8]*100)));V.setUint8(b++,0);V.setUint8(b++,0);V.setUint8(b++,0);V.setUint8(b++,q&1);V.setUint8(b++,q>>1);b+=2}I.set([0,1,2,2,1,3].map(v=>v+i*4),i*6)}
    if(!o.ib){o.ib=gl.createBuffer();o.va2=gl.createVertexArray();gl.bindVertexArray(o.va2);gl.bindBuffer(gl.ARRAY_BUFFER,o.b);gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER,o.ib);for(const[l,m,t,z,at]of[[0,2,gl.UNSIGNED_BYTE,false,16],[1,4,gl.SHORT,false,0],[2,4,gl.UNSIGNED_BYTE,true,8],[3,4,gl.UNSIGNED_BYTE,false,12]]){gl.enableVertexAttribArray(l);gl.vertexAttribPointer(l,m,t,z,20,at)}}
    gl.bindVertexArray(o.va2);gl.bindBuffer(gl.ARRAY_BUFFER,o.b);gl.bufferData(gl.ARRAY_BUFFER,V,gl.STATIC_DRAW);gl.bufferData(gl.ELEMENT_ARRAY_BUFFER,I,gl.STATIC_DRAW);gl.bindVertexArray(null)}
  kept(f,wide,alpha){const gl=this.gl,o=this.ink;if(!o.n||alpha<.02)return;const u=this.use('line',f);gl.uniform2f(u.uOff,f.ox,f.oy);gl.uniform2f(u.uK,wide/100,alpha);gl.bindVertexArray(o.va2);gl.drawElements(gl.TRIANGLES,o.n*6,gl.UNSIGNED_INT,0)}
  /** data: x,y, heat, height, state, alpha, 0, 0 for each motor; null draws what was sent last */
  specks(f,data,n,fade){if(!n||fade<.01)return;const gl=this.gl,o=this.dots,u=this.use('speck',f);gl.uniform2f(u.uOff,f.ox,f.oy);gl.uniform1f(u.uFade,fade);{const c=(this.num||[]).slice(0,32);gl.uniform1i(u.uNb,c.length);if(c.length)gl.uniform4fv(u['uB[0]'],c.flat())}gl.bindVertexArray(o.va);if(data){gl.bindBuffer(gl.ARRAY_BUFFER,o.b);if(o.cap<n){o.cap=n;gl.bufferData(gl.ARRAY_BUFFER,n*32,gl.DYNAMIC_DRAW)}gl.bufferSubData(gl.ARRAY_BUFFER,0,data,0,n*8)}gl.drawArrays(gl.POINTS,0,n)}
  texts(f,data,n){if(!n)return;const gl=this.gl,u=this.use('text',f);gl.activeTexture(gl.TEXTURE0);gl.bindTexture(gl.TEXTURE_2D,this.ltex);gl.uniform1i(u.uX,0);this.inst(this.text,data,n)}
}
