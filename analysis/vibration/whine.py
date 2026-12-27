#!/usr/bin/env python
"""The two-lobed pull of the motor: how far does the can move, and how loud is it at one metre?   python whine.py -> whine.json
Force: forces.json, radial and tangential together (both push the ring oval).  Body: shell.py, six ways of holding it and four potting stiffnesses.
Sound: ring sources inside the can, fitted to the speed of its skin (n lobes), then the pressure at 1 m in free air.  No thigh, no leg: those can radiate more."""
import os, sys, json, math; os.environ.setdefault('OMP_NUM_THREADS', '1')
import numpy as np
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H); import shell as S; PI = math.pi
HZ = 2*17*22.6705/2/PI                              # Hz of the two-lobed pull per rad/s of knee speed
AW = lambda f: 20*math.log10(12194**2*f**4/((f**2 + 20.6**2)*math.sqrt((f**2 + 107.7**2)*(f**2 + 737.9**2))*(f**2 + 12194**2))) + 2.0
def radiate(b, U, f, n, c=343., rho=1.2, zmax=55.2):
    """U: complex displacement mm (cos n0 pattern).  returns peak pressure over directions at 1 m, Pa (amplitude), and power W for a turning pattern"""
    w = 2*PI*f; k = w/c; zs = np.linspace(.6, zmax - .6, 34); R = b.r.max(); pts, vn, nn = [], [], []
    for z in zs:
        m = np.nonzero(abs(b.z - z) < .9)[0]
        if not len(m): pts.append((39.4, z)); vn.append(0); nn.append((1, 0)); continue
        j = m[np.argmax(b.r[m] - abs(b.z[m] - z)*.5)]; pts.append((max(b.r[j], 36.5), z)); vn.append(U[3*j]); nn.append((1, 0))
    for r in np.linspace(4., 37., 12):
        m = b.at(lambda q, z: (z < .01) & (abs(q - r) < 1.0)); vn.append(-U[3*m[0] + 2] if len(m) else 0); pts.append((r, 0.)); nn.append((0, -1)); pts.append((r, zmax)); vn.append(0); nn.append((0, 1))
    P = np.array(pts)*1e-3; N = np.array(nn, float); v = np.array(vn, complex)*1e-3*1j*w; sz = np.linspace(6., zmax - 6., 18)*1e-3; src = np.array([(r, z) for z in sz for r in (.015, .026, .033)]); ph = (np.arange(72) + .5)*2*PI/72; cn = np.cos(n*ph)/72
    def field(P, N=None):
        dx = P[:, None, None, 0] - src[None, :, None, 0]*np.cos(ph); dy = -src[None, :, None, 0]*np.sin(ph); dz = P[:, None, None, 1] - src[None, :, None, 1]; R_ = np.sqrt(dx**2 + dy**2 + dz**2); g = np.exp(-1j*k*R_)/(4*PI*R_)
        if N is None: return (g*cn).sum(2)
        dg = -(1j*k + 1/R_)*g/R_; return ((dg*(dx*N[:, None, None, 0] + dz*N[:, None, None, 1]))*cn).sum(2)
    A = field(P, N)/(-1j*w*rho); wt = np.sqrt([2*PI*.0394*.0016 if n_[0] else 2*PI*p_[0]*.003 for p_, n_ in zip(P, N)]); q = np.linalg.lstsq(A*wt[:, None], v*wt, rcond=1e-4)[0]; err = np.linalg.norm((A@q - v)*wt)/max(np.linalg.norm(v*wt), 1e-30); th = np.linspace(.02, PI - .02, 60); far = np.c_[np.sin(th), np.cos(th) + .0276]; p = abs(field(far)@q); W = float((p**2/2/rho/c*np.sin(th)).sum()*(th[1] - th[0])*2*PI); return float(p.max()), W, float(err)
def respond(b, f, R, T, eta, n=2):
    F = b.line(S.Ri, S.zs0, S.zs1, 0)*R*1e-6 - b.line(S.Ri, S.zs0, S.zs1, 1)*T*1e-6; return b.give(F + 0j, 2*PI*f, eta)
def body(Es, held, h=1.2, n=2, **kw):
    b = S.Body(S.machine(Es, cover=True, **kw), h, n)
    if held: S.pads(b, kw.get('wall', 1.2))
    return b
def dB(p): return 20*math.log10(max(p, 1e-12)/math.sqrt(2)/2e-5)
LOAD = dict(none=(57480, 62139), part=(72872, 75386), full=(112185, 114886))
CASES = (('squat', 1.68, 'part'), ('walk, swing', 7.13, 'none'), ('run, fastest', 9.5, 'part'), ('no-load top speed', 13.7, 'none'))
if __name__ == '__main__':
    out = []
    for Es in ([float(sys.argv[1])] if len(sys.argv) > 1 else (100., 1000., 5000., 12000.)):
        for held in (False, True):
            b = body(Es, held); f0 = b.modes(3)[0]; ow = b.at(lambda r, z: (r > S.Ro + 1.19) & (z < 25.))
            for nm, w, ld in CASES:
                for eta in (.02, .06) if nm == 'no-load top speed' else (.03,):
                    f = w*HZ; U = respond(b, f, *LOAD[ld], eta); p, W, e = radiate(b, U, f, 2); r = dict(coil_modulus_MPa=Es, thigh='rigid' if held else 'none', case=nm, knee_rad_s=w, Hz=round(f), loss_factor=eta, first_modes_Hz=f0[:2].round().tolist(), wall_um=round(float(abs(U[3*ow]).max()*1e3), 2), wall_mm_s=round(float(abs(U[3*ow]).max()*2*PI*f), 2), dB_1m=round(dB(p), 1), dBA_1m=round(dB(p) + AW(f), 1), Lw_dB=round(10*math.log10(W/1e-12), 1), fit_error=round(e, 2)); out.append(r); print(r, flush=True)
    json.dump(dict(src='computed; damping assumed', Hz_per_knee_rad_s=HZ, rows=out), open(H + ('/whine.json' if len(sys.argv) < 2 else '/../../scratch/vib/whine_%g.json' % Es), 'w'), indent=1)
