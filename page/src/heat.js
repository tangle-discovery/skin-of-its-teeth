// The heat network of analysis/thermal/network.py, five lumps: winding, stator iron, housing, rotor with magnets, gears. Run forward in time while the motor holds a torque and stands still.
// net = {R:{ws,sh,rs,rh,gh,ha}, C:[5], Rk, acu, NI:[], T:[], ratio, eff, factor, Tamb, start:{walk:[5],...}}
const ip=(x,xs,ys)=>{if(x<=xs[0])return ys[0];for(let i=1;i<xs.length;i++)if(x<=xs[i])return ys[i-1]+(ys[i]-ys[i-1])*(x-xs[i-1])/(xs[i]-xs[i-1]);return ys[ys.length-1]};
export class Heat{
  constructor(net){this.n=net;this.x=net.start.walk?.slice()||Array(5).fill(net.Tamb)}
  reset(k){this.x=(this.n.start[k]||this.n.start.walk||Array(5).fill(this.n.Tamb)).slice()}
  /** ampere-turns that give torque q at the joint, if the motor is weaker than computed by the factor of our worst error */
  amps(q){const n=this.n;return ip(Math.abs(q)/n.ratio/n.eff/n.factor,[0,...n.T],[0,...n.NI])}
  step(dt,q){const{R,C,Rk,acu,Tamb}=this.n,x=this.x,P=Rk*this.amps(q)**2;for(let t=dt;t>1e-9;){const d=Math.min(.02,t);t-=d;const f=(i,j,r)=>(x[j]-x[i])/r,ws=f(0,1,R.ws),sh=f(1,2,R.sh),rs=f(1,3,R.rs),rh=f(3,2,R.rh),gh=f(4,2,R.gh);
    const y=[P*(1+acu*(x[0]-20))+ws,-ws+sh+rs,-sh-rh-gh+(Tamb-x[2])/R.ha,-rs+rh,gh];for(let i=0;i<5;i++)x[i]+=d*y[i]/C[i]}return x[0]}
  /** seconds until the winding reaches C, from here; null if it never does within max */
  until(q,c,max=3600){const k=this.x.slice();let t=0;while(this.x[0]<c&&t<max){this.step(.1,q);t+=.1}this.x=k;return t<max?t:null}
}
/** from duty.json, design.json and breaks.json; null when something is missing */
export function network(duty,des,br){const k=duty?.peak_hold?.[0],c=duty?.cases;if(!k||!c||!duty.Tm_curve||!duty.R||!br?.hold)return null;const eff=des.gear?.pareto_row?.eff_fwd,ratio=des.gear?.ratio,acu=.00393,tc=duty.Tm_curve;if(!eff||!ratio)return null;
  const n={R:duty.R,C:duty.C,acu,NI:tc.NI,T:tc.T,ratio,eff,Tamb:25,start:Object.fromEntries(Object.entries(c).map(([k,v])=>[k,['winding','stator','housing','magnet','gear'].map(q=>v.steady_C[q])])),factor:duty.knockdown,Rk:1};
  const NI=new Heat(n).amps(k.T_out);n.Rk=k.copper_W/(NI*NI*(1+acu*80));n.factor=br.hold.torque_factor;return n}
