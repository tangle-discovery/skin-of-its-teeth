// Browser solver against analysis/em/em2d.py. First: python page/src/solve/reference.py ; then: node page/src/solve/test.mjs
// Writes validation/browser_solver.json and .md, every row, misses included. Exit code 1 if a limit is missed.
import fs from 'node:fs';import {fileURLToPath} from 'node:url';import {makeCore} from './core.js';
const V=fileURLToPath(new URL('../../../validation/',import.meta.url)),ref=JSON.parse(fs.readFileSync(V+'browser_solver_ref.json')),C=makeCore(),pc=(a,b)=>100*(a/b-1),LT=2,LF=1;
const cpu=()=>process.cpuUsage().user/1e3,worst=a=>a.reduce((m,x)=>Math.abs(x)>Math.abs(m)?x:m,0),rows=[];
for(const o of ref){const g=o.motor.g,Br=C.brAt(C.BR20[o.motor.mg],80),row={id:o.id,Q:g.Q,p:g.p,rotor:g.outrunner?'outside':'inside',magnets:g.mag,stator:o.motor.stat,rotor_iron:o.motor.rot,grade:o.motor.mg,sector:`1/${o.h['1.0'].t} ${o.h['1.0'].anti<0?'antiperiodic':'periodic'}`,same_mesh:{}};
  for(const h of['1.0','1.4']){const P=o.h[h],m=new C.Machine(g,{stat:o.motor.stat,rot:o.motor.rot,Br,h:+h,tol:1e-6}),lam=m.findD(),T=[];let A,conv=0;
    for(const NI of o.NI){const s=[0,1].map(k=>Math.round(k*m.Nb/(3*m.npo)/2)),r=s.map(x=>m.solve(x,m.currents(x,NI)));T.push((r[0].T+r[1].T)/2);A=r[0].A;conv=Math.max(conv,r[0].conv,r[1].conv)}
    let e=0;P.A.forEach((v,i)=>e=Math.max(e,Math.abs(v-A[7*i])));
    row.same_mesh[h]={nodes:m.nn,nodes_python:P.nn,triangles:m.ne,T_js:T,T_python:P.T,T_err_pct:T.map((x,i)=>pc(x,P.T[i])),lam_js:lam,lam_python:P.lam,lam_err_pct:pc(lam,P.lam),A_max_err_pct:100*e/P.Amax,newton_residual:conv}}
  if(o.stored)row.stored_run={T:o.stored.T,T_err_pct:o.stored.T.map((x,i)=>pc(row.same_mesh['1.0'].T_js[i],x)),lam_err_pct:pc(row.same_mesh['1.0'].lam_js,o.stored.lam)};
  // what a visitor gets: coarse mesh, loose tolerance, four positions solved and twenty by symmetry
  const opt={NIpk:o.NI[2],levels:[-.5,0,o.NI[0]/o.NI[2],o.NI[1]/o.NI[2],1],L:1},run=x=>{const t=cpu();let F,first,n=0;for(const u of C.job(o.motor,x)){if(u.type=='open'){F=u.F;first=cpu()-t}else if(u.type=='frames'){n+=u.newton;for(const q of u.frames){F.frames[u.l].A[q.k]=q.A;F.frames[u.l].torque_Nm[q.k]=q.torque_Nm;F.frames[u.l].direct[q.k]=q.direct;}}}return{F,first,all:cpu()-t,n}};
  const a=run(opt),b=run({...opt,direct:true,alike:true}),tm=f=>(f.torque_Nm[0]+f.torque_Nm[2])/2,L=a.F.frames.slice(-3).map(tm),pk=o.h['1.0'].T[2];let dT=0,dA=0;
  a.F.frames.forEach((f,l)=>f.A.forEach((q,k)=>{const d=b.F.frames[l];dT=Math.max(dT,Math.abs(f.torque_Nm[k]-d.torque_Nm[k]));let u=0,v=0;q.forEach((x,i)=>{u+=(x-d.A[k][i])**2;v+=x*x});dA=Math.max(dA,Math.sqrt(u/v))}));
  row.page_mode={h:1.4,tol:3e-4,T:L,T_err_pct_vs_python_h1:L.map((x,i)=>pc(x,o.h['1.0'].T[i])),symmetry_vs_direct:{T_max_pct_of_peak:100*dT/pk,A_rms_pct:100*dA},cpu_ms:{first:a.first,all_levels:a.all,all_levels_direct:b.all},newton_steps:a.n};
  row.pass=['1.0','1.4'].every(h=>{const s=row.same_mesh[h];return s.nodes==s.nodes_python&&s.T_err_pct.every(x=>Math.abs(x)<=LT)&&Math.abs(s.lam_err_pct)<=LF});rows.push(row);console.log(row.id,row.pass?'pass':'MISS',worst(row.same_mesh['1.0'].T_err_pct).toExponential(1),L.map((x,i)=>pc(x,o.h['1.0'].T[i]).toFixed(1)).join(' '),'sym',(100*dT/pk).toFixed(2),(100*dA).toFixed(2),'ms',a.first|0,a.all|0)}
const all=f=>worst(rows.flatMap(f)),sum={designs:rows.length,passed:rows.filter(r=>r.pass).length,limits_pct:{torque:LT,flux_linkage:LF},worst_same_mesh:{torque_pct:all(r=>['1.0','1.4'].flatMap(h=>r.same_mesh[h].T_err_pct)),flux_pct:all(r=>['1.0','1.4'].map(h=>r.same_mesh[h].lam_err_pct)),potential_pct:all(r=>['1.0','1.4'].map(h=>r.same_mesh[h].A_max_err_pct))},
  worst_vs_stored_runs:{torque_pct:all(r=>r.stored_run?.T_err_pct||[]),flux_pct:all(r=>r.stored_run?[r.stored_run.lam_err_pct]:[])},worst_page_mode_vs_python_h1:{torque_pct:all(r=>r.page_mode.T_err_pct_vs_python_h1)},worst_symmetry_vs_direct:{torque_pct_of_peak:all(r=>[r.page_mode.symmetry_vs_direct.T_max_pct_of_peak]),potential_rms_pct:all(r=>[r.page_mode.symmetry_vs_direct.A_rms_pct])}};
fs.writeFileSync(V+'browser_solver.json',JSON.stringify({src:{tag:'computed',from:'page/src/solve/test.mjs against page/src/solve/reference.py (analysis/em/em2d.py)'},summary:sum,rows},null,1));
const f=(x,n=2)=>n==4&&Math.abs(x)<1e-4?'<0.0001':(x<0?'':'+')+x.toFixed(n),W=sum,tab=(h,r)=>['| '+h.join(' | ')+' |','|'+h.map(()=>'---').join('|')+'|',...r.map(x=>'| '+x.join(' | ')+' |')].join('\n');
fs.writeFileSync(V+'browser_solver.md',`# The field solver in the browser, against the Python one

Computed by \`page/src/solve/test.mjs\`; reference values by \`page/src/solve/reference.py\`, which runs \`analysis/em/em2d.py\` on ${rows.length} motors (the current design.json and a seeded draw from every class in analysis/search/runs).
This compares two programs with the same method, mesh and material tables. It shows the port is faithful. It says nothing about whether the model matches a real motor; that is validation/errors.json.

**${W.passed} of ${W.designs} pass** (torque within ${LT}% at 12, 35 and 70 A/mm², flux linkage within ${LF}%, same mesh, h = 1 and 1.4).
Worst on the same mesh: torque ${f(W.worst_same_mesh.torque_pct,4)}%, flux linkage ${f(W.worst_same_mesh.flux_pct,4)}%, vector potential ${W.worst_same_mesh.potential_pct.toFixed(4)}% of its maximum at a sampled node.
Worst against the values stored by the search (its looser tolerance): torque ${f(W.worst_vs_stored_runs.torque_pct)}%, flux ${f(W.worst_vs_stored_runs.flux_pct)}%.

## Same mesh, same inputs
${tab(['motor','slots/poles','rotor','magnets','stator / rotor iron','sector','nodes h=1','torque error % at 3 currents, h=1','same, h=1.4','flux error %, h=1 / 1.4','result'],rows.map(r=>{const a=r.same_mesh['1.0'],b=r.same_mesh['1.4'];return[r.id,r.Q+'/'+2*r.p,r.rotor,r.magnets,r.stator+' / '+r.rotor_iron,r.sector,a.nodes,a.T_err_pct.map(x=>f(x,4)).join(' '),b.T_err_pct.map(x=>f(x,4)).join(' '),f(a.lam_err_pct,4)+' / '+f(b.lam_err_pct,4),r.pass?'pass':'**MISS**']}))}

## What a visitor's browser runs
Coarser mesh (h = 1.4), Newton residual 3e-4, triangle diagonals restarted at each pole and tooth so that every pole is meshed alike. Four rotor positions are solved at each current; the other twenty follow from the machine's 60 degree electrical symmetry. The torque column compares with Python at h = 1, at the same two rotor positions, so it contains the error of the coarser mesh, largest at low current; the page must not quote this torque as the motor's rating. Option h:1 uses the mesh size of the search at 1.7 to 3 times the time (four motors timed).
The symmetry columns compare those frames with solving all 24 directly: largest torque difference as a percentage of the torque at 70 A/mm², and RMS difference of the potential. Times are CPU milliseconds in Node on the build machine (shared and busy), not on a phone.
${tab(['motor','torque error % at 3 currents','symmetry: torque %','symmetry: potential %','first field ms','5 currents x 24 positions ms','all solved directly ms'],rows.map(r=>{const q=r.page_mode;return[r.id,q.T_err_pct_vs_python_h1.map(x=>f(x)).join(' '),q.symmetry_vs_direct.T_max_pct_of_peak.toFixed(2),q.symmetry_vs_direct.A_rms_pct.toFixed(2),Math.round(q.cpu_ms.first),Math.round(q.cpu_ms.all_levels),Math.round(q.cpu_ms.all_levels_direct)]}))}

Worst: torque ${f(W.worst_page_mode_vs_python_h1.torque_pct)}% against Python at h = 1; symmetry ${W.worst_symmetry_vs_direct.torque_pct_of_peak.toFixed(2)}% of peak torque, ${W.worst_symmetry_vs_direct.potential_rms_pct.toFixed(2)}% RMS in the potential.
`);
console.log(JSON.stringify(sum,null,1));process.exit(sum.passed==sum.designs?0:1);
