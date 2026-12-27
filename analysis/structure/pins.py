"""Planet pins and needles, both stages, at peak and shock torque.   -> pins.json     python analysis/structure/pins.py
Hollow pin held in two plates, load from a needle cage in the middle. Shear and beam bending: textbook. Ovalling: ring theory, the needle load spread as a cosine over +-45 (worse) and +-60 degrees, carried to the plates by shear in the pin wall.
Needle contact: Hertz line contact, heaviest needle 5F/Z (cage with play), Z needles assumed at 55 % of the circle; ends relieved. No supplier value of C0 is used."""
import os, sys, json, math, numpy as np; H = os.path.dirname(os.path.abspath(__file__)); R = H + '/../..'; sys.path.insert(0, R + '/cad'); PI = math.pi
SHARE = {1: 1., 2: 1.05, 3: 1.10, 4: 1.25, 5: 1.35, 6: 1.44}                     # planet load sharing, same table as load_path.py
YIELD = dict(pin=1700., hertz=4000.)                                              # 100Cr6 at 60 HRC (assumed); 4000 MPa = ISO 76 static limit for roller contact (from memory)
def one(F, K, b, ax, tp, E_plate=71.7e3, y_plate=386.):
    do, D, Bk = K; di = .7*do; Rm = (do + di)/4; t = (do - di)/2; I = PI/64*(do**4 - di**4); A = PI/4*(do**2 - di**2); span = b + 2*ax + .8*tp
    M1 = lambda a: ((PI - a)*np.sin(a) - 1 - np.cos(a)/2)/(2*PI); th = np.linspace(0, 2*PI, 1441)[:-1]
    def oval(half): ph = np.linspace(-half, half, 81); w = np.cos(ph*PI/2/half); w /= (w*np.cos(ph)).sum(); m = sum(wi*M1((th - p) % (2*PI)) for wi, p in zip(w, ph)); return float(abs(m).max()*F/Bk*Rm*(t/2)/(t**3/12)*(1 + .7*t/(2*Rm)))
    dw = (D - do)/2; Z = int(PI*(do + dw)/dw*.55); le = Bk - 1.6; q = 5*F/Z/le; hz = lambda s: math.sqrt(q*(205e3/(2*(1 - .09)))/(PI/(s/(do/2) + 2/dw)))
    o = dict(load_N=F, shear_MPa=2*F/2/A, bending_MPa=F*(span/4 - Bk/8)*do/2/I, ovalling_MPa=[oval(PI/3), oval(PI/4)], needle_contact_MPa=hz(1), needles_assumed=Z, plate_bearing_MPa=F/2/(do*(tp - .5))); s = o['ovalling_MPa'][1] + o['bending_MPa']
    return dict(o, safety=dict(pin_wall=YIELD['pin']/math.hypot(s, math.sqrt(3)*o['shear_MPa']), needle_contact=(YIELD['hertz']/o['needle_contact_MPa'])**2, plate=1.5*y_plate/o['plate_bearing_MPa']))
def pins(L):
    A, C = L.G; o = {}
    for i, (q, n, T_, Ep, yp, tp) in enumerate(((A, L.n[0], lambda T: T/(1 + C['zr']/C['zs']), 206e3, 900., L.tp1), (C, L.n[1], lambda T: T, *((113.8e3, 828.) if L.c2k == 'ti' else (71.7e3, 386.)), L.tp2)), 1):
        o[f'stage{i}'] = dict(part=f'stage{i}.pin', E_GPa=208, pins=n, pin_mm=[L.K[i-1][0], round(.7*L.K[i-1][0], 2)], cage_mm=list(L.K[i-1]), cases={f'{T:.0f} Nm': one(SHARE[n]*T_(T)*1e3/(n*q['a']), L.K[i-1], L.b[i-1], L.ax, tp, Ep, yp) for T in (L.T, L.Tshock)})
    return dict(design=L.d.get('version'), **o, src='computed by hand formulas; planet sharing, needle count, load spread and strengths assumed')
if __name__ == '__main__':
    from actuator import Layout; o = pins(Layout(json.load(open(os.environ.get('KNEE_DESIGN') or R + '/design.json')))); json.dump(o, open((os.environ.get('KNEE_OUT') or H) + '/pins.json', 'w'), indent=1); print(json.dumps(o, indent=1))
