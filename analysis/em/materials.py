"""Magnetic materials. B-H points: H [A/m] at B [T], room temperature, DC/50 Hz typical curves.
kind = 'assumed-typical': transcribed from memory of typical maker curves (Cogent/VAC/Carpenter class
data), to be checked in NOTES against the maker sheets; the sensitivity to them is computed in check scripts."""
import numpy as np
from scipy.interpolate import PchipInterpolator
MU0 = 4e-7*np.pi
BH = {
 # 0.2 mm non-oriented SiFe, NO20 class
 'NO20': dict(B=[0,.2,.5,.8,1.0,1.1,1.2,1.3,1.4,1.47,1.58,1.70,1.85,1.97],
              H=[0,26,42,62,88,112,165,330,1050,2500,5000,10000,20000,33000], rho=7650., res=52e-8),
 # 0.35 mm M270-35A class
 'M270': dict(B=[0,.2,.5,.8,1.0,1.2,1.3,1.4,1.54,1.65,1.76,1.90,2.0],
              H=[0,30,48,68,95,160,270,680,2500,5000,10000,20000,32000], rho=7650., res=52e-8),
 # 49% CoFe, magnetically annealed strip (Vacoflux 50 / Hiperco 50A class)
 'CoFe': dict(B=[0,.2,.5,1.0,1.5,1.8,2.0,2.1,2.2,2.26,2.31,2.36],
              H=[0,25,40,60,100,200,430,800,2000,4000,8000,20000], rho=8120., res=42e-8),
 # 49% CoFe from a published table: FEMM library, 'Vanadium Permedur' (spelled so there), 12 of its points,
 # https://raw.githubusercontent.com/crobarcro/xfemm/master/cfemm/femmcli/release/matlib.dat (opened 2026-12-24).
 # 'CoFe' above is from memory and too high above 5 kA/m (2.31 T at 8 kA/m against about 2.28, 2.36 T at 20 kA/m against about 2.31).
 # It stays, because every solved motor used it; our peak torque is 0.8% lower with this table. Density and resistivity are copied from 'CoFe'.
 'CoFe_table': dict(B=[0,.6,1.0,1.6,1.8,2.0,2.1,2.2,2.26,2.30,2.34,2.39],
              H=[0,71.4,119,175,268,493,804,1910,4775,15120,42971,79577], rho=8120., res=42e-8),
 # low carbon steel ring
 '1018': dict(B=[0,.2,.5,.8,1.0,1.2,1.4,1.55,1.67,1.78,1.95,2.08],
              H=[0,150,250,370,530,850,1700,3300,6000,10000,20000,35000], rho=7870., res=16e-8),
}
def nu_table(name, kf=1.0, n=3000, b2max=9.0):
    """nu and dnu/dB2 on a uniform grid of B^2 (average B including stacking factor kf)."""
    d = BH[name]; B=np.array(d['B'],float); H=np.array(d['H'],float)
    f = PchipInterpolator(B,H)
    def h(b):
        b=np.asarray(b,float); hi=b>B[-1]
        return np.where(hi, H[-1]+(b-B[-1])/MU0, f(np.minimum(b,B[-1])))
    b2=np.linspace(0,b2max,n); b=np.sqrt(b2); b[0]=1e-4
    nu=h(b/kf)/b
    # air fraction in parallel limits nu to 1/(mu0)
    nu=np.minimum(nu,1/MU0)
    nu[0]=nu[1]
    return b2,nu,np.gradient(nu,b2)
