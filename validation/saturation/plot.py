"""error_vs_depth.png: torque error against how full the iron is, cars and ILM motors on one axis."""
import json,os; import numpy as np; import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt; from matplotlib.lines import Line2D
from ipm import *; H=os.path.dirname(os.path.abspath(__file__)); C=json.load(open(H+'/comparison.json')); IL=json.load(open(H+'/ilm.json'))
b2,nu,_=nu_table('M270',1.); f=lambda b: np.interp(np.square(b),b2,nu)*np.array(b)/1e3
ink,soft,grid='#191919','#666666','#e4e4e4'; col=dict(prius='#257de0',camry='#f47230',ilm='#00b894'); plt.rcParams.update({'font.size':11,'font.family':'DejaVu Sans'})
fig,ax=plt.subplots(figsize=(9.2,6.0),dpi=150); own=C['prius']['score']['own_depth_A_per_m']/1e3
ax.axhspan(-5,5,color='#f2f2f2',zorder=0); ax.axhline(0,color=soft,lw=1); ax.axvline(own,color=ink,lw=1.4,ls=(0,(5,3)))
for r in IL:
    if 'blind' in r['widths']: ax.plot(f(np.array(r['B_tooth'])),r['error_pct'],color=col['ilm'],lw=1.6,marker='s',ms=5,mec='white',mew=.8,zorder=3)
for c,m in (('camry','D'),('prius','o')):
    b=C[c]['B']; x=np.array(b['H_tooth'])/1e3; y=np.array(b['error_pct']); k=np.array(b['blind'])
    ax.plot(x,y,color=col[c],lw=2,zorder=4); ax.plot(x[k],y[k],color=col[c],marker=m,ms=8,ls='',mec='white',mew=1.2,zorder=5); ax.plot(x[~k],y[~k],color=col[c],marker=m,ms=8,ls='',mfc='white',mew=1.8,zorder=5)
ax.set_xscale('log'); ax.set_xlim(1,90); ax.set_ylim(-6,26); ax.set_xticks([1,2,5,10,20,50]); ax.set_xticklabels(['1','2','5','10','20','50']); ax.minorticks_off(); ax.set_yticks(range(-5,26,5)); ax.set_yticklabels([f'{v:+d}%' if v else '0' for v in range(-5,26,5)])
ax.grid(color=grid,lw=.8); ax.set_axisbelow(True); [s.set_visible(False) for s in ax.spines.values()]; ax.tick_params(length=0,colors=soft)
ax.set_xlabel('How full the iron is: magnetic field in the fullest tooth, kA/m (from our model)',color=soft); ax.set_ylabel('Model torque above measured torque',color=soft)
ax.text(own*.97,25.2,'our motor at its peak',ha='right',va='top',color=ink); ax.text(1.04,-4.6,'grey band: within 5%',color=soft,fontsize=10)
ax.text(C['camry']['B']['H_tooth'][-1]/1e3*.95,22.6,'Camry, 440 A',ha='right',color=ink); ax.text(27,3.4,'Prius, 250 A',color=ink)
L=[Line2D([],[],color=col['prius'],marker='o',ms=8,mec='white',lw=2,label='Prius 2004, blind'),Line2D([],[],color=col['camry'],marker='D',ms=8,mec='white',lw=2,label='Camry 2007, blind'),Line2D([],[],color=col['camry'],marker='D',ms=8,mfc='white',mew=1.8,lw=2,label='Camry, solved after the data were opened'),Line2D([],[],color=col['ilm'],marker='s',ms=5,mec='white',lw=1.6,label='eight ILM motors, iron widths guessed')]
ax.legend(handles=L,loc='lower left',ncol=2,frameon=False,labelcolor=ink,bbox_to_anchor=(-.02,1.0)); fig.tight_layout(); fig.savefig(H+'/error_vs_depth.png'); print('ok',own)
