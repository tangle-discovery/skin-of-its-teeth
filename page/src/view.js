// The one camera. The sheet lies at z=0, in millimetres at true scale; view.h is how many of them fit between top and bottom of the screen.
import * as THREE from 'three';
const {sin,cos,tan,PI,min,max,exp}=Math,FOV=20;
export class View{
  constructor(){this.x=0;this.y=0;this.z=0;this.h=900;this.yaw=0;this.tilt=0;this.W=1;this.H=1;this.dpr=1;this.mode='sheet';this.cam=new THREE.PerspectiveCamera(FOV,1,1,1e5);this.off=[0,0];this.fl=null;this.calm=false}
  size(W,H,dpr){this.W=W;this.H=H;this.dpr=dpr;this.sync()}
  get pxPerMm(){return this.H/this.h}
  /** camera from state; off = screen offset in px of the point we look at (keeps the subject clear of notes) */
  sync(){const c=this.cam,D=this.h/2/tan(FOV*PI/360),t=this.tilt,y=this.yaw,s=sin(t),k=cos(t);this.D=D;
    c.position.set(this.x+D*s*sin(y),this.y-D*s*cos(y),this.z+D*k);c.up.set(-k*sin(y),k*cos(y),s);c.lookAt(this.x,this.y,this.z);
    c.aspect=this.W/this.H;c.near=max(.5,D*.05);c.far=D*(t>.05?30:3)+500;c.setViewOffset(this.W,this.H,-this.off[0],-this.off[1],this.W,this.H);c.updateProjectionMatrix();c.updateMatrixWorld()}
  ray(px,py,z=0){const v=new THREE.Vector3(px/this.W*2-1,1-py/this.H*2,.5).unproject(this.cam),o=this.cam.position,k=(z-o.z)/(v.z-o.z);return{x:o.x+(v.x-o.x)*k,y:o.y+(v.y-o.y)*k,ok:k>0}}
  project(x,y,z=0){const v=new THREE.Vector3(x,y,z).project(this.cam);return[(v.x+1)/2*this.W,(1-v.y)/2*this.H,v.z]}
  /** fly; zooms in log space, and rises first when the way is long, so you see where you are going */
  to(goal,sec=1.2){if(this.calm)sec=0;const a={x:this.x,y:this.y,z:this.z,h:this.h,yaw:this.yaw,tilt:this.tilt,ox:this.off[0],oy:this.off[1]},b={...a,...goal};if(goal.off){b.ox=goal.off[0];b.oy=goal.off[1]}
    if(!sec){this.stop();this.put(a,b,1,0);return Promise.resolve()}const d=Math.hypot(b.x-a.x,b.y-a.y),top=max(a.h,b.h),hump=max(0,Math.log(max(1,d*.9/top)));return new Promise(r=>{this.fl?.r();this.fl={a,b,t:0,sec:sec*(1+hump*.35),hump,r}})}
  put(a,b,u,hump){const l=(p,q)=>p+(q-p)*u;this.h=exp(l(Math.log(a.h),Math.log(b.h))+hump*4*u*(1-u));
    // move across the paper in step with the zoom, so the target does not slide off the screen
    const same=Math.abs(a.h/b.h-1)<.02,g=u>=1?1:same||hump?u:(a.h-this.h)/(a.h-b.h);this.x=a.x+(b.x-a.x)*g;this.y=a.y+(b.y-a.y)*g;this.z=l(a.z,b.z);this.yaw=l(a.yaw,b.yaw);this.tilt=l(a.tilt,b.tilt);this.off=[l(a.ox,b.ox),l(a.oy,b.oy)];this.sync()}
  step(dt){const f=this.fl;if(!f)return false;f.t=min(1,f.t+dt/f.sec);const u=f.t<.5?4*f.t**3:1-(-2*f.t+2)**3/2;this.put(f.a,f.b,u,f.hump);if(f.t>=1){this.fl=null;f.r()}return true}
  stop(){this.fl?.r();this.fl=null}
}
