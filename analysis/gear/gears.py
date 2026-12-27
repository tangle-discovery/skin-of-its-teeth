"""gears.py - lightest feasible reducers for a robot knee, by enumeration.

    from gears import Req, search
    rows = search(Req(T_peak=140, T_eq=45), ratio=(6, 40))      # list of dicts, sorted by mass

Units: mm, N, N*mm inside; N*m, g, arcmin at the interface.  Spur gears, 20 deg.

STRESS METHOD
  ISO 6336-2/-3 method B for spur gears, written out from the published equations
  (30 deg tangent form factor YF, stress correction YS, zone factor ZH, contact ratio
  factor Zeps, single-pair factor ZB).  Internal teeth: 60 deg tangent on an explicit
  involute + fillet-arc tooth (our construction, not the ISO cutter equations).
  K factors:  KA = 1 (peaks are in the load spectrum), KV from AGMA A-factor curve,
  KHbeta = KFbeta = 1 + F_by*c/(2 w)  (ISO 6336-1 form; F_by = 4.7 um probable lead error + 4.0 um * T/T_peak carrier and bearing tilt (FE + roller model),
  c = 15 N/mm/um), KHalpha = KFalpha = 1.0 (grade 6, high line load).
  K_gamma planet load sharing: 3:1.10 4:1.25 5:1.35 6:1.44 (IEC 61400-4 / AGMA 6123 values).

MATERIAL (values as we know them from ISO 6336-5 quality MQ; standard is paywalled and was NOT opened, check before release)
  sun, planets: case carburised 18CrNiMo7-6 / 9310, sigma_Hlim 1500, sigma_Flim 500 MPa
  rings: nitrided 31CrMoV9, sigma_Hlim 1250, sigma_Flim 420 MPa
  static (<=1e5 / <=1e3 cycles) multipliers: carburised ZNT 1.6, YNT 2.5; nitrided 1.3, 1.6
  planet teeth see fully reversed bending: YM = 0.7

FATIGUE TORQUE.  The rms-CUBED torque is the right equivalent for rolling bearings only.
  Teeth follow a much steeper S-N slope, so the rare peaks weigh more.  Req.spectrum turns
  one assumed duty spectrum into the three equivalents (p = 10/3 -> uses 3 as briefed;
  p = 6.6 contact; p = 8.7 bending).  Set spectrum=None to use T_eq for everything.
"""
import math, dataclasses, os
import numpy as np
try:
    from numba import njit
except ImportError:                       # pure python fallback, ~100x slower
    def njit(*a, **k):
        return a[0] if a and callable(a[0]) else (lambda f: f)

# other pressure angles (validation only) need NUMBA_DISABLE_JIT=1
AL = math.radians(float(os.environ.get('GEAR_ALPHA', 20.0))); CA = math.cos(AL); SA = math.sin(AL); TA = math.tan(AL); INV = TA - AL
HFP, RFP, HAP = 1.25, 0.30, 1.0           # basic rack: dedendum, fillet, addendum (x module)
RIM = 3.2                                 # ring wall under the root / module (min 1.6 mm); 3.2 not 2.5 so that ring 2 survives the 290 N.m shock
YBR = 1.15*math.log(8.324/RIM)            # ISO 6336-3 rim factor of that ring, 1.10
ZE = 189.8                                # steel/steel, sqrt(MPa)
RHO = 7.85e-3                             # g/mm3 steel
RHO_C = 7.85e-3                           # carrier: steel (17-4PH / 42CrMo4)
MODULES = (0.5, 0.6, 0.7, 0.8, 1.0, 1.25)
KGAM = np.array([1, 1, 1, 1.10, 1.25, 1.35, 1.44])
MU_MESH = 0.10                            # effective mesh friction, set so that a 22:1 3K comes out at RAIPAL's measured 0.90 forward


@dataclasses.dataclass
class Req:
    T_peak: float = 145.0                 # N*m output
    R_carrier: float = 30.0               # mm, output bearing bore radius; the front carrier plate must enter it
    T_eq: float = 45.0                    # N*m output, rms-cubed (bearings)
    N_out: float = 1e7                    # output load cycles (strides)            ASSUMED
    rev_per_cycle: float = 0.43           # output travel per stride, rev (2x18+2x60 deg) ASSUMED
    n_in: float = 3000.0                  # rpm, input speed for KV
    R_env: float = 39.0                   # mm, max ring outer radius (housing skin outside)
    R_nest: float = 20.0                  # mm, radius free inside the rotor for a nested stage
    spectrum: tuple = ((0.003, 145.0), (0.03, 90.0))   # (share of travel, N*m) ASSUMED; rest fills to T_eq
    SH: float = 1.1; SF: float = 1.4      # required safety, fatigue (1.1 not 1.0: NASA 9310 pitting tests, validation/gear)
    SHs: float = 1.0; SFs: float = 1.4    # required safety, peak
    s0: float = 1.5                       # static bearing safety at peak
    T_shock: float = 290.0                # N*m, one-off (landing with the motor braking); static strength >= 1.0 on ISO allowables
    p_nasa: float = 4.2                   # torque exponent of the NASA 9310 pitting line (stress slope 8.4)
    duty: tuple = None                    # (torque array, output revolutions array): replaces spectrum and T_eq
    ZLVR: float = 0.92                    # lubricant*speed*roughness, ground flanks
    b_brg: float = 8.0                    # output bearing width overlapping the front carrier plate

    def eq(self, p):
        if self.duty is not None:
            T, r = self.duty; return float((np.sum(r*np.abs(T)**p)/np.sum(r))**(1/p))
        if not self.spectrum: return self.T_eq
        k = self.T_peak/self.spectrum[0][1]
        s3 = sum(f*(T*k)**3 for f, T in self.spectrum); f0 = 1 - sum(f for f, _ in self.spectrum)
        T0 = max(0.0, (self.T_eq**3 - s3)/f0)**(1/3)
        return (sum(f*(T*k)**p for f, T in self.spectrum) + f0*T0**p)**(1/p)


    def S(self): return (self.SH, self.SF, self.SHs, self.SFs, self.ZLVR, self.T_shock/self.T_peak, self.eq(self.p_nasa)/self.T_peak)

def make_req(torque=145.0, od=80.0, shock=2.0, bore=None, duty_scale=None, cycles=1e7, run_share=0.01):
    """Requirement for another machine: peak torque N*m, housing outside diameter mm, shock multiple, output bearing bore mm (default od - 20).
    The gait torques scale with peak torque unless duty_scale is given."""
    T, r = gait_duty(cycles, run_share); T = T*(torque/145.0 if duty_scale is None else duty_scale); assert np.abs(T).max() <= torque*1.001, "duty exceeds the peak torque"
    return Req(T_peak=torque, T_shock=shock*torque, R_env=od/2 - 1, R_carrier=(bore or od - 20)/2, duty=(T, r), N_out=cycles, T_eq=float((np.sum(r*np.abs(T)**3)/r.sum())**(1/3)), rev_per_cycle=float(r.sum()/cycles))

def gait_duty(cycles=1e7, run_share=0.01):
    """Half level-walk strides, half squats (analysis/thermal/gait.py), plus run_share of the total travel spent running."""
    import sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)) + "/../thermal"); import gait
    q = [(g["tq"], abs(g["w"])*g["T"]/len(g["t"])/2/math.pi) for g in (gait.walk(), gait.squat(), gait.walk(gait="run"))]
    q = [(T, r*cycles/2) for T, r in q[:2]] + [q[2]]; tot = sum(r.sum() for _, r in q[:2])
    q[2] = (q[2][0], q[2][1]*run_share/(1 - run_share)*tot/q[2][1].sum())
    return np.concatenate([T for T, _ in q]), np.concatenate([r for _, r in q])

# ------------------------------------------------------------------ tooth geometry
@njit(cache=True)
def inv(a): return math.tan(a) - a

@njit(cache=True)
def ainv(y):
    a = (3*y)**(1/3) if y < 1.5 else 1.2
    a = min(a, 1.3)
    for _ in range(12):
        t = math.tan(a); a -= (t - a - y)/(t*t + 1e-12)
        if a <= 0.01: a = 0.01
    return a

@njit(cache=True)
def yf_ext(z, x, ra, eps, hfp=HFP, rfp=RFP):
    """YF, YS of an external spur tooth, module 1 (ISO 6336-3 method B)."""
    E = math.pi/4 - hfp*TA - (1 - SA)*rfp/CA
    G = rfp - hfp + x
    H = 2/z*(math.pi/2 - E) - math.pi/3
    th = math.pi/6
    for _ in range(40): th = 2*G/z*math.tan(th) - H
    s = z*math.sin(math.pi/3 - th) + math.sqrt(3)*(G/math.cos(th) - rfp)
    rF = rfp + 2*G*G/(math.cos(th)*(z*math.cos(th)**2 - 2*G))
    rb = z*CA/2
    t = math.sqrt(max(ra*ra - rb*rb, 0.0)) - math.pi*CA*(max(eps, 1.0) - 1)
    re = math.sqrt(max(t, 0.0)**2 + rb*rb)
    ae = math.acos(rb/re)
    g = (0.5*math.pi + 2*x*TA)/z + INV - inv(ae)
    af = ae - g
    h = 0.5*((math.cos(g) - math.sin(g)*math.tan(af))*2*re - z*math.cos(math.pi/3 - th) - G/math.cos(th) + rfp)
    YF = 6*h*math.cos(af)/(s*s*CA)
    L = s/h; q = s/(2*rF)
    YS = (1.2 + 0.13*L)*q**(1/(1.21 + 2.3/L))
    return YF, YS

@njit(cache=True)
def root_land(z, x, rho=0.25):
    """internal tooth space at the root: circumferential land left between its two fillets, module 1 (negative: a rho fillet does not fit)"""
    r = z/2; rb = r*CA; rf = r + HFP + x; s0 = (math.pi/2 - 2*x*TA)/(2*r); lo, hi = max(rb*1.0001, r - 1.0), rf; xc = yc = 0.0
    for _ in range(40):
        q = 0.5*(lo + hi); aq = math.acos(rb/q); psi = s0 + inv(aq) - INV
        xc, yc = q*math.sin(psi) + rho*math.cos(aq + psi), q*math.cos(psi) - rho*math.sin(aq + psi)
        if math.hypot(xc, yc) < rf - rho: lo = q
        else: hi = q
    return 2*rf*(math.pi/z - math.atan2(xc, yc))

@njit(cache=True)
def yf_int(z, x, ra, eps, rho=0.25):
    """YF, YS of an internal spur tooth, module 1; explicit tooth, 60 deg tangent."""
    r = z/2; rb = r*CA; rf = r + HFP + x
    s0 = (math.pi/2 - 2*x*TA)/(2*r)       # half tooth angle at pitch circle
    lo, hi = max(rb*1.0001, r - 1.0), rf
    xc = yc = 0.0
    for _ in range(40):
        q = 0.5*(lo + hi); aq = math.acos(rb/q); psi = s0 + inv(aq) - INV
        # normal into the space: perpendicular-to-centreline rotated by (a + psi), pointing out and inward radially
        nx, ny = math.cos(aq + psi), -math.sin(aq + psi)
        xc, yc = q*math.sin(psi) + rho*nx, q*math.cos(psi) + rho*ny
        if math.hypot(xc, yc) < rf - rho: lo = q
        else: hi = q
    s = 2*(xc - 0.5*rho); yp = yc + rho*math.sqrt(3)/2
    t = math.sqrt(max(ra*ra - rb*rb, 0.0)) + math.pi*CA*(max(eps, 1.0) - 1)
    re = math.sqrt(t*t + rb*rb); ae = math.acos(rb/re)
    af = ae + s0 + inv(ae) - INV
    h = max(yp - rb/math.cos(af), 0.3)
    YF = 6*h*math.cos(af)/(s*s*CA)
    L = s/h; q = s/(2*rho)
    return YF, (1.2 + 0.13*L)*q**(1/(1.21 + 2.3/L))

@njit(cache=True)
def tip_thick(z, x, ra):
    rb = z*CA/2
    return 2*ra*((math.pi/2 + 2*x*TA)/z + INV - inv(math.acos(min(1.0, rb/ra))))

@njit(cache=True)
def ext_mesh(z1, z2, aw, x1):
    """module-1 external mesh at centre distance aw. Returns ok, x2, ra1, ra2, eps, Zcoef^2, YFS1, YFS2, loss"""
    bad = (False, 0., 0., 0., 0., 0., 0., 0., 0.)
    a0 = (z1 + z2)/2
    c = a0*CA/aw
    if c >= 0.98 or c < 0.86: return bad                 # working angle 11.5..30.7 deg
    w = math.acos(c)
    X = (inv(w) - INV)*(z1 + z2)/(2*TA); x2 = X - x1
    k = X - (aw - a0)                                     # tip shortening
    ra1 = z1/2 + HAP + x1 - k; ra2 = z2/2 + HAP + x2 - k
    # undercut limits (rack hfp - rfp(1-sin)) and tip thickness 0.25 m (carburised)
    hu = HFP - RFP*(1 - SA)
    if x1 < hu - z1*SA*SA/2 - 0.02 or x2 < hu - z2*SA*SA/2 - 0.02: return bad
    if tip_thick(z1, x1, ra1) < 0.25 or tip_thick(z2, x2, ra2) < 0.25: return bad
    rb1, rb2 = z1*CA/2, z2*CA/2; pb = math.pi*CA
    t1 = math.sqrt(ra1**2 - rb1**2); t2 = math.sqrt(ra2**2 - rb2**2); T = aw*math.sin(w)
    eps = (t1 + t2 - T)/pb
    if eps < 1.15: return bad
    if T - t2 < 0.0: return bad                           # interference below pinion base circle
    ZH2 = 2*math.cos(w)/(CA*CA*math.sin(w))
    ZB2 = max(1.0, (T*z1/(z1+z2))*(T*z2/(z1+z2))/max(1e-6, (t1 - (eps-1)*pb)*(T - t1 + (eps-1)*pb)))
    Zd2 = max(1.0, (T*z1/(z1+z2))*(T*z2/(z1+z2))/max(1e-6, (t2 - (eps-1)*pb)*(T - t2 + (eps-1)*pb)))
    u = z2/z1
    Z2 = ZH2*ZE*ZE*(4 - eps)/3*max(ZB2, Zd2)*(u + 1)/u/z1  # sigma_H^2 = Z2*F/(m b) with F at reference circle
    f1, s1 = yf_ext(z1, x1, ra1, eps); f2, s2 = yf_ext(z2, x2, ra2, eps)
    e1 = (t1 - T*z1/(z1+z2))/pb; e2 = eps - e1
    loss = math.pi*(1/z1 + 1/z2)*(1 - eps + e1*e1 + e2*e2)
    return True, x2, ra1, ra2, eps, Z2, f1*s1, f2*s2, loss

@njit(cache=True)
def int_mesh(zp, zr, aw, xp, rap):
    """module-1 internal mesh. Returns ok, xr, ra_r, eps, Z2, YFSp, YFSr, loss"""
    bad = (False, 0., 0., 0., 0., 0., 0., 0.)
    a0 = (zr - zp)/2
    c = a0*CA/aw
    if c >= 0.985 or c < 0.86: return bad
    w = math.acos(c)
    xr = xp + (inv(w) - INV)*(zr - zp)/(2*TA)
    ra = max(zr/2 - HAP + xr, zr/2*CA + 0.02)             # tip circle kept outside base circle
    rfp_ = zp/2 - HFP + xp
    ra = max(ra, aw + rfp_ + 0.2)                         # clearance to planet root
    if zr/2 + HFP + xr - (aw + rap) < 0.15: return bad    # clearance planet tip / ring root
    if zr/2 + HFP + xr - ra < 1.6: return bad
    if root_land(zr, xr) < 0.05: return bad               # the 0.25 m root fillets must fit in the space
    rb1, rb2 = zp*CA/2, zr*CA/2; pb = math.pi*CA
    t1 = math.sqrt(rap**2 - rb1**2); t2 = math.sqrt(ra**2 - rb2**2); T = aw*math.sin(w)
    eps = (t1 - t2 + T)/pb
    if eps < 1.15: return bad
    eps_l = eps; eps = min(eps, 2.0)                      # ISO factors below hold for eps <= 2; no credit above
    # tip (trochoid) interference, standard check
    ca1 = (ra*ra - rap*rap - aw*aw)/(2*aw*rap)
    ca2 = (ra*ra - rap*rap + aw*aw)/(2*aw*ra)
    if abs(ca1) < 1 and abs(ca2) < 1:
        d = zp*(math.acos(ca1) + inv(math.acos(rb1/rap))) - zr*(math.acos(ca2) + inv(math.acos(rb2/ra))) + (zr - zp)*inv(w)
        if d < 0: return bad
    ZH2 = 2*math.cos(w)/(CA*CA*math.sin(w)); u = zr/zp
    Z2 = ZH2*ZE*ZE*(4 - eps)/3*(u - 1)/u/zp
    f1, s1 = yf_ext(zp, xp, rap, eps); f2, s2 = yf_int(zr, xr, ra, eps); f2 *= YBR
    e1 = min(max((t1 - T*zp/(zr - zp))/pb, 0.0), eps_l); e2 = eps_l - e1
    loss = math.pi*(1/zp - 1/zr)*(1 - eps_l + e1*e1 + e2*e2)
    return True, xr, ra, eps_l, Z2, f1*s1, f2*s2, max(loss, 0.3*math.pi*(1/zp - 1/zr))

# ------------------------------------------------------------------ strength -> face width
@njit(cache=True)
def znt(N, st, Ns=1e5, Ne=5e7):
    if N <= Ns: return st
    if N <= Ne: return st**(math.log(Ne/N)/math.log(Ne/Ns))
    return max(0.85, 0.85**(math.log(N/Ne)/math.log(1e10/Ne)))
@njit(cache=True)
def ynt(N, st):
    if N <= 1e3: return st
    if N <= 3e6: return st**(math.log(3e6/N)/math.log(3e6/1e3))
    return max(0.85, 0.85**(math.log(N/3e6)/math.log(1e10/3e6)))
@njit(cache=True)
def kv_agma(v, Q=10.0):
    B = 0.25*(12 - Q)**(2/3); A = 50 + 56*(1 - B)
    return ((A + math.sqrt(200*v))/A)**B

F_LEAD = 4.7         # um across the face: root-sum-square of HALF the lead tolerances 4.7 (gear, grade 5), 7 (ring, grade 6), 4 (pin); full tolerance = 9.3
F_TILT = 4.0         # um at peak torque, proportional to load: the value every gear search used. It came from a STEEL stage-2 carrier; the real 7075 one gives 5.6, stage 1 gives 3.8 (winner.TILT, used in all checks). What that changes: NOTES.md
KC = 15/2.0          # c/2, N/mm/um
KB0 = F_LEAD*KC      # N/mm; K_Hbeta = 1 + (KB0 + KC*F_TILT*F/F_peak) b/F
PIN_ID = 0.7         # pin bore / pin diameter
CFILL = 0.93         # carrier plate area left after the lightening holes of carrier_fe.py
@njit(cache=True)
def widen(B0, F, KB=KB0):   # solve b = B0*(1 + KB*b/F)
    d = 1 - B0*KB/F
    if d >= 0.5: return B0/d                              # K = 1 + KB*b/F <= 2
    return B0*B0*4*KB/F                                   # ISO 6336-1 branch above 2: K = sqrt(4*KB*b/F)

@njit(cache=True)
def b_mesh(Z2, y1, y2, m, Fp, Fh, Fb, N1, N2, mat2, ym1, ym2, kv, S, km=1.0, ze=0.0):
    """Face width needed by one mesh. Fp/Fh/Fb: tangential force per mesh at peak / contact-eq / bending-eq.
    ze > 0: also hold the NASA 9310 pitting line, ze = Zeps^2.  Also holds S[5]*Fp once at static safety 1.
    mat2: 0 carburised, 1 nitrided partner.  S = (SH, SF, SHs, SFs, ZLVR).
    Returns b, and required widths (contact fat, bend fat, contact peak, bend peak)."""
    sh2, sf2, zs2, ys2 = (1500., 1000., 1.6, 2.5) if mat2 == 0 else (1250., 840., 1.3, 1.6)
    p1 = 1500*znt(N1, 1.6)*S[4]/S[0]; p2 = sh2*znt(N2, zs2)*S[4]/S[0]
    bcf = widen(Z2*Fh*kv/(m*min(p1, p2)**2), Fh, km*(KB0 + KC*F_TILT*Fh/Fp))
    q1 = 1000*ynt(N1, 2.5)*ym1/S[1]; q2 = sf2*ynt(N2, ys2)*ym2/S[1]
    bbf = widen(kv*Fb/m*max(y1/q1, y2/q2), Fb, km*(KB0 + KC*F_TILT*Fb/Fp))
    bcp = widen(Z2*Fp/(m*min(1500*1.6, sh2*zs2)**2)*S[2]**2, Fp, km*(KB0 + KC*F_TILT*Fp/Fp))
    bbp = widen(Fp/m*S[3]*max(y1/(2500*ym1), y2/(sf2*ys2*ym2)), Fp, km*(KB0 + KC*F_TILT*Fp/Fp))
    Fx = Fp*S[5]
    bx = max(widen(Z2*Fx/(m*min(1500*1.6, sh2*zs2)**2), Fx, km*(KB0 + KC*F_TILT*Fx/Fp)), widen(Fx/m*max(y1/(2500*ym1), y2/(sf2*ys2*ym2)), Fx, km*(KB0 + KC*F_TILT*Fx/Fp)))
    if ze > 0:
        Fn = Fp*S[6]; bx = max(bx, widen(Z2/ze*Fn/(m*(1531*(23.6e6/N1)**(1/8.4))**2), Fn, km*(KB0 + KC*F_TILT*Fn/Fp)))
    return max(bcf, bbf, bcp, bbp, bx), bcf, bbf, bcp, bbp

FCX = np.array([0.01,.02,.03,.04,.05,.06,.07,.08,.09,.10,.12,.14,.16,.18,.20,.22,.24,.26,.28,.30])
FCY = np.array([52.1,60.8,66.5,70.7,74.1,76.9,79.2,81.2,82.8,84.2,86.4,87.7,88.5,88.8,88.7,88.2,87.5,86.4,85.2,83.8])
@njit(cache=True)
def needle(d, Dw, L, fill):
    """C, C0 [N] of a radial needle row on pin d (ISO 281 / ISO 76). fill: 0.55 caged (calibrated on K8x11x10), 0.96 full complement."""
    Dpw = d + Dw; Z = math.floor(math.pi*Dpw/Dw*fill)
    fc = np.interp(Dw/Dpw, FCX, FCY)
    return fc*max(L, .1)**(7/9)*Z**0.75*Dw**(29/27), 44*(1 - Dw/Dpw)*Z*max(L, .1)*Dw

@njit(cache=True)
def pick_bearing(Dmax, b, P, Pe, Nrev, s0, gap):
    """largest pin first. returns ok, d, Dw, full?, s0, L10/Nrev, pin stress at peak"""
    for full in (0, 1):
        for Dw in (2.0, 1.5, 1.0):
            d = math.floor((Dmax - 2*Dw)*2)/2
            if d < 3: continue
            d = min(d, 20.0)
            C, C0 = needle(d, Dw, b - 1.4 if full else b - 2.3, 0.96 if full else 0.55)
            life = (C/Pe)**(10/3)*1e6/Nrev
            span = b + 2*gap
            sb = P*(span/4 - b/8 + 1.0)/(math.pi*d**3/32*(1 - PIN_ID**4))   # hollow pin on two plates, load spread over b, +1 mm into plate
            if C0/P >= s0 and life >= 1 and sb <= 900:
                return True, d, Dw, float(full), C0/P, life, sb
    return False, 0., 0., 0., 0., 0., 0.

# ------------------------------------------------------------------ simple stage
NC = 34
TP2 = 2.5            # stage-2 carrier plate, mm (carrier_fe.py)
@njit(cache=True)
def pillar(a, n, ra_sun, ra_pl, ra_ring):
    """(diameter, pitch radius) of the largest round pillar that fits between two planets, 0.4 mm running clearance all round"""
    best = 0.0; bq = 0.0; c = math.cos(math.pi/n)
    for k in range(41):
        q = a*(0.7 + 0.02*k)
        r = min(math.sqrt(a*a + q*q - 2*a*q*c) - ra_pl, q - ra_sun, ra_ring - q) - 0.4
        if r > best: best = r; bq = q
    return 2*best, bq

@njit(cache=True)
def carrier_mass(a, d, n, ra_sun, ra_pl, ra_ring, b, tpl):
    """two plates less pin holes, plus pillars of 3*tpl+1.5 mm (or what fits) and their bosses. CFILL set on the FE carrier, carrier_fe.py: 11.35 cm3 at 2.5 mm"""
    Rc = a + d/2 + 2.0; ri = max(0.0, ra_sun - 1.0); dp = min(pillar(a, n, ra_sun, ra_pl, ra_ring)[0], 3*tpl + 1.5)
    # bosses round the pillars where they stick out past the plate rim: circle r at q, minus its overlap with the disc Rc
    q = pillar(a, n, ra_sun, ra_pl, ra_ring)[1]; r = dp/2 + 0.7; ear = 0.0
    if q + r > Rc:
        ov = 0.0
        if q - r < Rc:
            c1 = (q*q + r*r - Rc*Rc)/(2*q*r); c2 = (q*q + Rc*Rc - r*r)/(2*q*Rc)
            ov = r*r*math.acos(c1) + Rc*Rc*math.acos(c2) - 0.5*math.sqrt((-q + r + Rc)*(q + r - Rc)*(q - r + Rc)*(q + r + Rc))
        ear = math.pi*r*r - ov
    return RHO_C*((math.pi*(Rc*Rc - ri*ri)*CFILL + n*ear - n*math.pi/4*d*d)*2*tpl + n*math.pi/4*dp*dp*(b + 1))

@njit(cache=True)
def _stage(Tp, Th, Tb, Te, Nrev, nin, Rmax, i_lo, i_hi, mods, S, s0, tpl, rows, kgam, bmin, di, wax, Rcmax):
    """rows[bin of ratio, width di] keeps the design with the lowest mass + wax*b."""
    n_ = 0; best = np.full(rows.shape[0], 1e18)
    for im in range(len(mods)):
        m = mods[im]
        for zs in range(10, 60):
            for zp in range(12, 90):
                if m*(zs/2 + zp + 1.25) + 2.0 > Rmax: break
                for dz in range(-1, 2):
                    zr = zs + 2*zp + dz; i = 1 + zr/zs
                    if i < i_lo or i > i_hi: continue
                    for n in range(3, 7):
                        if (zs + zr) % n: continue
                        ass, asr = (zs+zp)/2, (zr-zp)/2
                        for ky in range(0, 3):
                            aw = min(ass, asr) + 0.4*ky
                            if aw > max(ass, asr) + 0.8: break
                            if 2*aw*math.sin(math.pi/n) < zp + 2.0: continue
                            for kx in range(0, 3):
                                x1 = 0.25*kx
                                e = ext_mesh(zs, zp, aw, x1)
                                if not e[0]: continue
                                if 2*m*aw*math.sin(math.pi/n) < 2*m*e[3] + 0.6: continue
                                g = int_mesh(zp, zr, aw, e[1], e[3])
                                if not g[0]: continue
                                if pillar(m*aw, n, m*e[2], m*e[3], m*g[2])[0] < 1.6*tpl: continue      # carrier needs pillars
                                rfr = m*(zr/2 + HFP + g[1]); Ro = rfr + max(1.6, RIM*m)
                                if Ro > Rmax: continue
                                kg = kgam[n]
                                if m*aw + 1.5 + 2.0 > Rcmax: continue
                                f = kg/(n*m*zs/2)/i*1000     # force at sun reference circle per N*m output
                                kv = kv_agma(nin*(1 - 1/i)*math.pi/30*m*zs/2000)
                                N1 = Nrev*(i - 1)*n; N2 = Nrev*(i-1)*zs/zp; N3 = max(Nrev*n, 4*Nrev/0.43)
                                r1 = b_mesh(e[5], e[6], e[7], m, Tp*f, Th*f, Tb*f, N1, N2, 0, 1.0, 0.7, kv, S, 1.0, (4 - e[4])/3)
                                r2 = b_mesh(g[4], g[5], g[6], m, Tp*f, Th*f, Tb*f, N2, N3, 1, 0.7, 1.0, kv, S)
                                b = max(r1[0], r2[0], bmin)
                                if b > 1.6*m*zs or b > 30: continue
                                # bearing in planet; rim 1.2*2.25 m under the tooth (YB = 1)
                                Dmax = 2*(m*(zp/2 - HFP + e[1]) - 1.2*2.25*m)
                                P = kg*Tp*1000/(n*m*aw)
                                Pe = P/Tp*Te
                                ok = False; q = (False, 0., 0., 0., 0., 0., 0.)
                                Np = N2
                                for _ in range(40):
                                    q = pick_bearing(Dmax, b, P, Pe, Np, s0, 0.5)
                                    if q[0]: ok = True; break
                                    b += 0.5
                                    if b > 1.6*m*zs or b > 30: break
                                if not ok: continue
                                b = math.ceil(b*2)/2
                                d, Dw = q[1], q[2]
                                a = m*aw
                                # masses
                                rs = m*zs/2; bore = max(0.0, 2*(m*(zs/2 - HFP + x1) - 1.2*2.25*m))
                                Js_out = RHO*math.pi/2*b*(rs**4 - (bore/2)**4)
                                ms = RHO*math.pi*(rs**2 - bore**2/4)*(b + 0.5)
                                rp = m*(zp/2 + (e[3] - zp/2 - 1)/2); D = d + 2*Dw
                                mp = RHO*math.pi*(rp**2 - D*D/4)*b
                                mb = RHO*math.pi*(D*D - d*d)/4*b*0.5              # needles 0.38 + cage 0.12 of the annulus
                                mpin = RHO*math.pi*d*d/4*(b + 1 + 2*tpl)*(1 - PIN_ID**2)
                                rring = 0.5*(m*g[2] + rfr)
                                mr = RHO*math.pi*(Ro**2 - rring**2)*b
                                Rc = a + d/2 + 2.0; rin = max(0.0, m*e[2] - 1.0)
                                mc = carrier_mass(a, d, n, m*e[2], m*e[3], m*g[2], b, tpl)
                                mass = ms + n*(mp + mb + mpin) + mr + mc
                                # efficiency
                                eta0 = 1 - (e[8] + g[7])*MU_MESH
                                ip = i - 1
                                lossb = 0.004*(d/2)/a*2*(zs/zp)*(1)           # needle friction, carrier frame share
                                ef = (1 + ip*eta0)/i*(1 - lossb); eb = i/(1 + ip/eta0)*(1 - lossb)
                                # inertia at sun, g mm2
                                wp = zs/zp*(1 - 1/i); Jp = 0.5*mp*(rp**2 + D*D/4)
                                J = Js_out + n*(Jp*wp**2 + (mp + mb + mpin)*(a/i)**2) + 0.5*mc*Rc**2/i**2
                                n_ += 1; qq = int((i - i_lo)/di)
                                if mass + wax*b >= best[qq] or a + d/2 + 2 > Rcmax: continue
                                best[qq] = mass + wax*b; row = rows[qq]
                                sHf = S[0]*math.sqrt(b/max(r1[1], r2[1])); sFf = S[1]*b/max(r1[2], r2[2])
                                sHs = S[2]*math.sqrt(b/max(r1[3], r2[3])); sFs = S[3]*b/max(r1[4], r2[4])
                                vals = (i, mass, b, float(n), m, float(zs), float(zp), float(zr), 0.0, a, 2*Ro, ef, eb, J, sHf, sFf, sHs, sFs, q[4], q[5],
                                        d, Dw, float(q[3]), x1, e[1], g[1], b + 1 + 2*tpl, q[6], e[4], g[3], ms, n*mp, mr, mc + n*mpin + n*mb)
                                for k in range(NC): row[k] = vals[k]
    return n_

CN = "ratio mass b n m zs zp zr dummy a OD eff_f eff_b J SHf SFf SHs SFs s0 life pin_d Dw full xs xp xr axial pin_MPa eps1 eps2 m_sun m_planets m_ring m_carrier".split()
JMESH = (0.024, 0.042, 0.060)   # min / mean / max circumferential backlash per mesh, mm (see NOTES)

def simple_stage(rq, Tscale, ratio, Rmax, Nrev, nin, tpl, mods=MODULES, bmin=4.0, di=0.05, wax=0.0, Rcmax=1e9):
    """Best single planetary stage in every ratio bin of width di; output torque = Tscale * requirement."""
    rows = np.zeros((int((ratio[1] - ratio[0])/di) + 2, NC))
    S = rq.S()
    simple_stage.count = _stage(rq.T_peak*Tscale, rq.eq(6.6)*Tscale, rq.eq(8.7)*Tscale, rq.T_eq*Tscale, Nrev, nin, Rmax,
        ratio[0], ratio[1], np.array(mods, float), S, rq.s0, tpl, rows, KGAM, bmin, di, wax, Rcmax)
    return rows[rows[:, 0] > 0]

def pareto(M, x, y, dx=None):
    """indices: minimum y in each bin of x"""
    o = {}
    for k, (a, b) in enumerate(zip(M[:, x], M[:, y])):
        q = round(a/dx) if dx else a
        if q not in o or M[o[q], y] > b: o[q] = k
    return sorted(o.values())

# ------------------------------------------------------------------ stepped planet and Wolfrom (3K)
@njit(cache=True)
def _rt(bb, need, sf, sq): return sf*(math.sqrt(bb/need) if sq else bb/need)

@njit(cache=True)
def _compound(kind, Tp, Th, Tb, Te, Nrev, nin, Rmax, R2max, i_lo, i_hi, di, m1s, m2s, S, s0, tpl, wax, kgam, rows, best):
    """kind 0: stepped planet, ring 4 fixed, carrier output.  kind 1: Wolfrom, ring 1 fixed, ring 2 output.
    rows[bin] keeps the lowest (mass + wax*axial)."""
    cnt = 0
    for m1 in m1s:
        for zs in range(10, 60):
            for zp in range(14, 90):
                a0 = m1*(zs + zp)/2
                if a0 + m1*(zp/2 + (1.0 if kind == 0 else 1.25)) + (0.5 if kind == 0 else 1.5) > Rmax: break
                for n in range(3, 7):
                    if 2*a0*math.sin(math.pi/n) < m1*(zp + 2) + 0.3: break
                    for ky in range(0, 3):
                        aw1 = (zs + zp)/2 + 0.3*ky
                        a = aw1*m1
                        for x1 in (0.15, 0.45):
                            e = ext_mesh(zs, zp, aw1, x1)
                            if not e[0]: continue
                            if 2*a*math.sin(math.pi/n) < 2*m1*e[3] + 0.6: continue
                            if kind == 0:
                                if a + m1*e[3] + 0.5 > Rmax: continue
                                zl, zh = 0, 0
                            else:
                                zc = int(round(2*aw1)) + zp; zl, zh = zc - 2, zc
                            for zr1 in range(zl, zh + 1):
                                g1 = (True, 0., 0., 0., 0., 0., 0., 0.); Ro1 = 0.0
                                if kind == 1:
                                    if (zs + zr1) % n: continue
                                    g1 = int_mesh(zp, zr1, aw1, e[1], e[3])
                                    if not g1[0]: continue
                                    Ro1 = m1*(zr1/2 + HFP + g1[1]) + max(1.6, RIM*m1)
                                    if Ro1 > Rmax: continue
                                for m2 in m2s:
                                    for z3 in range(12, 80):
                                        if kind == 0 and m2*z3 > m1*zp: break
                                        gc = math.gcd(zp, z3)
                                        zc2 = int(round(2*a/m2)) + z3
                                        for z4 in (zc2 - 1, zc2):
                                            if kind == 0:
                                                i = 1 + zp*z4/(zs*z3)
                                                if ((zs*z3 + zp*z4) % (n*gc)): continue
                                            else:
                                                den = 1 - zr1*z3/(zp*z4)
                                                if abs(den) < 1e-6: continue
                                                i = (1 + zr1/zs)/den
                                                if ((z3*zr1 - zp*z4) % (n*gc)): continue
                                            ia = abs(i)
                                            if ia < i_lo or ia >= i_hi: continue
                                            for x3 in (0.0, 0.3, 0.6):
                                                hu = HFP - RFP*(1 - SA)
                                                if x3 < hu - z3*SA*SA/2: continue
                                                ra3 = z3/2 + HAP + x3
                                                if tip_thick(z3, x3, ra3) < 0.25: continue
                                                if 2*a*math.sin(math.pi/n) < 2*m2*ra3 + 0.6: continue
                                                g2 = int_mesh(z3, z4, a/m2, x3, ra3)
                                                if not g2[0]: continue
                                                Ro2 = m2*(z4/2 + HFP + g2[1]) + max(1.6, RIM*m2)
                                                if Ro2 > (Rmax if kind == 0 else R2max): continue
                                                kg = 1.10*kgam[n]*1000/n        # +10%: phase error between the two rims of a planet
                                                rs, rp, r3, r4 = m1*zs/2, m1*zp/2, m2*z3/2, m2*z4/2
                                                if kind == 0:
                                                    F1 = kg/(ia*rs); F2 = F1*rp/r3; Fr1 = 0.0
                                                    wsc = ia - 1; wrc = 1.0; wpc = wsc*zs/zp
                                                    kv = kv_agma(nin*(1 - 1/ia)*math.pi/30*rs/1000)
                                                else:
                                                    F2 = kg/r4; Fr1 = F2*(1 + r3/rp)/2; F1 = abs(F2*(1 - r3/rp)/2)
                                                    ic = 1 + zr1/zs; wsc = ia*(1 - 1/ic); wpc = wsc*zs/zp; wrc = abs(1 - i/ic)
                                                    kv = kv_agma(nin*(1 - 1/ic)*math.pi/30*rs/1000)
                                                Ns, Np, Nr = Nrev*wsc*n, Nrev*wpc, max(Nrev*wrc*n, 4*Nrev/0.43)
                                                A = b_mesh(e[5], e[6], e[7], m1, Tp*F1, Th*F1, Tb*F1, Ns, Np, 0, 1.0, 0.7, kv, S, 1.5)
                                                B = b_mesh(g2[4], g2[5], g2[6], m2, Tp*F2, Th*F2, Tb*F2, Np, Nr, 1, 0.7, 1.0, kv, S, 1.5)
                                                b1 = A[0]; C = (0., 1e-9, 1e-9, 1e-9, 1e-9)
                                                if kind == 1:
                                                    C = b_mesh(g1[4], g1[5], g1[6], m1, Tp*Fr1, Th*Fr1, Tb*Fr1, Np, Nr, 1, 0.7, 1.0, kv, S, 1.5)
                                                    b1 = max(b1, C[0])
                                                b1 = math.ceil(max(b1, 4.0)*2)/2; b2 = math.ceil(max(B[0], 4.0)*2)/2
                                                if b1 > 25 or b2 > 30 or b2 > 1.8*2*r3: continue
                                                gap = 1.5
                                                Lg = b1 + b2 + gap
                                                # planet bearings: needles in the bore (A) or journals in the plates (B)
                                                if kind == 0: Pp = (F1 + F2)*Tp; s = (F2*Tp*(b2/2) + F1*Tp*(b2 + gap + b1/2))/Pp/Lg; Pr = Pp*max(s, 1 - s)
                                                else: Pr = F2*Tp*(b1 + b2 + 2*gap)/2/(Lg - 4)            # couple of the offset ring forces
                                                Dm = min(2*(r3 + m2*(x3 - HFP)) - 1.2*2.25*2*m2, 2*(rp + m1*(e[1] - HFP)) - 1.2*2.25*2*m1)
                                                ok = False; tp = tpl; d = Dw = sst = life = 0.0; opt = 0.0
                                                for Dw_ in (2.0, 1.5):
                                                    d_ = min(20.0, math.floor((Dm - 2*Dw_)*2)/2)
                                                    if d_ < 3: continue
                                                    L = Lg/2 - 2.3
                                                    c, c0 = needle(d_, Dw_, L, 0.55)
                                                    lf = (c/(Pr*Te/Tp))**(10/3)*1e6/(Nrev*wpc)
                                                    sb = 2*Pr*(Lg + 1)/8/(math.pi*d_**3/32*(1 - PIN_ID**4))
                                                    if c0/Pr >= s0 and lf >= 1 and sb < 900:
                                                        ok = True; d, Dw, sst, life = d_, Dw_, c0/Pr, lf; break
                                                if not ok:
                                                    d_ = math.floor((2*(r3 + m2*(x3 - HFP)) - 0.6)*2)/2; Dw_ = 2.0; d_ = min(d_, 14.0)
                                                    if d_ >= 4 and d_ + 2*Dw_ + 3 < 2*a*math.sin(math.pi/n):
                                                        for L in (5.0, 7.0, 9.0, 11.0):
                                                            c, c0 = needle(d_, Dw_, L, 0.96)
                                                            lf = (c/(Pr*Te/Tp))**(10/3)*1e6/(Nrev*wpc)
                                                            sb = Pr*(L/2 + .5)/(math.pi*d_**3/32)
                                                            if c0/Pr >= s0 and lf >= 1 and sb < 900:
                                                                ok = True; d, Dw, sst, life, tp, opt = d_, Dw_, c0/Pr, lf, L + 1.4, 1.0; break
                                                if not ok: continue
                                                # masses
                                                bore = max(0.0, 2*(rs + m1*(x1 - HFP)) - 5.4*m1)
                                                ms = RHO*math.pi*(rs**2 - bore**2/4)*b1; Js = RHO*math.pi/2*b1*(rs**4 - (bore/2)**4)
                                                D = d + 2*Dw if opt == 0 else 0.5*d
                                                mg1 = RHO*math.pi*((rp + m1*e[1]*.5)**2 - D*D/4)*b1; mg2 = RHO*math.pi*((r3 + m2*x3*.5)**2 - D*D/4)*(b2 + gap)
                                                if opt == 0:
                                                    mpin = RHO*math.pi/4*d*d*(1 - PIN_ID**2)*(Lg + 1 + 2*tp) + RHO*math.pi/4*((d + 2*Dw)**2 - d*d)*Lg*.7
                                                else: mpin = RHO*math.pi/4*d*d*.75*2*tp + RHO*math.pi/4*((d + 7)**2 - d*d)*2*tp*0.8
                                                web = 0.6 if rp > 9 and D < rp else 1.0     # webbed big gear when large
                                                mg1 *= web
                                                mr = RHO*math.pi*(Ro2**2 - (r4 + m2*(g2[1] + .12))**2)*b2
                                                if kind == 1: mr += RHO*math.pi*(Ro1**2 - (m1*(zr1/2 + g1[1] + .12))**2)*b1
                                                Rc = min(a + d/2 + 2.0, Rmax - 1); rin = max(0.0, m1*e[2] - 1.0)
                                                tq = tp if kind == 0 else (1.5 if opt == 0 else tp)       # Wolfrom carrier only locates
                                                rc = RHO_C if (kind == 0) else 2.8e-3
                                                area = math.pi*(Rc**2 - rin**2)*(0.65 if tq < 5 else 0.5) - n*math.pi/4*d*d*.5
                                                mc = rc*area*2*tq
                                                if kind == 0:
                                                    gA = max(0.0, math.pi*((a + 3)**2 - (m1*e[2] + .7)**2) - n*math.pi*(m1*e[3] + .5)**2)
                                                    gB = max(0.0, math.pi*(min(a + 3, r4 - 3*m2)**2 - 16) - n*math.pi*(m2*ra3 + .5)**2)
                                                    mc += RHO_C*(0.5*gA*b1 + 0.35*gB*b2)
                                                else:
                                                    mr += RHO*math.pi*(Ro2**2)*2.5*0.65                  # output disc on ring 2
                                                mass = ms + n*(mg1 + mg2 + mpin) + mr + mc
                                                axial = Lg + 1 + 2*tq + (0.0 if kind == 0 else 3.0)
                                                score = mass + wax*axial
                                                cnt += 1
                                                q = int((ia - i_lo)/di)
                                                if score >= best[q]: continue
                                                best[q] = score
                                                lsp, lp1, l2 = MU_MESH*e[8], MU_MESH*g1[7], MU_MESH*g2[7]
                                                if kind == 0:
                                                    ip = i - 1; eta0 = 1 - lsp - l2
                                                    lb = 0.004*(d/2)/a*(1 + zs/zp*(ia - 1))
                                                    ef = (1 + ip*eta0)/i*(1 - lb); eb = i/(1 + ip/eta0)*(1 - lb)
                                                    wp = zs/zp*(1 - 1/i); wcar = 1/i
                                                else:
                                                    i1 = zr1/zs; k = zr1*z3/(zp*z4); ea = 1 - lsp - lp1; eb_ = 1 - lp1 - l2
                                                    if k < 1: ef = (1 + i1*ea)/(1 - k*eb_)/i; eb = (1 - k/eb_)/(1 + i1/ea)*i
                                                    else: ef = (1 + i1*ea)/(k/eb_ - 1)/ia; eb = (k*eb_ - 1)/(1 + i1/ea)*ia
                                                    eb = max(eb, 0.0); wcar = 1/(1 + i1); wp = zs/zp*(1 - wcar)
                                                Jp = 0.5*(mg1*(rp**2 + D*D/4) + mg2*(r3**2 + D*D/4))
                                                J = Js + n*(Jp*wp**2 + (mg1 + mg2 + mpin)*(a*wcar)**2) + 0.5*mc*Rc**2*wcar**2
                                                jj = 0.042
                                                if kind == 0: bl = jj*(1 + r3/rp)/(a*(1 + r3/rp))*1.0
                                                else: bl = (jj + jj*r3/rp)/r4 + jj*abs(1 - r3/rp)/r4
                                                sHf = min(_rt(b1, max(A[1], C[1]), S[0], True), _rt(b2, B[1], S[0], True))
                                                sFf = min(_rt(b1, max(A[2], C[2]), S[1], False), _rt(b2, B[2], S[1], False))
                                                sHs = min(_rt(b1, max(A[3], C[3]), S[2], True), _rt(b2, B[3], S[2], True))
                                                sFs = min(_rt(b1, max(A[4], C[4]), S[3], False), _rt(b2, B[4], S[3], False))
                                                v = (i, mass, b1, b2, float(n), m1, m2, float(zs), float(zp), float(z3), float(zr1), float(z4), a, 2*max(Ro1, Ro2),
                                                     ef, eb, J, sHf, sFf, sHs, sFs, sst, life, d, Dw, opt, x1, e[1], x3, axial, bl*3437.75, 2*Ro2)
                                                for kk in range(32): rows[q, kk] = v[kk]
    return cnt

CN2 = "ratio mass b1 b2 n m1 m2 zs zp1 zp2 zr1 zr2 a OD eff_f eff_b J SHf SFf SHs SFs s0 life pin_d Dw journal xs xp1 xp2 axial backlash OD2".split()

def compound(rq, kind, ratio, di=1.0, wax=0.0, m1s=(0.5, 0.6, 0.8), m2s=(0.6, 0.8, 1.0), R2max=30.0, Rmax=None):
    nb = int(math.ceil((ratio[1] - ratio[0])/di)) + 1
    rows = np.zeros((nb, 32)); best = np.full(nb, 1e9)
    S = rq.S()
    _compound(kind, rq.T_peak, rq.eq(6.6), rq.eq(8.7), rq.T_eq, rq.N_out*rq.rev_per_cycle, rq.n_in, Rmax or rq.R_env, R2max,
              ratio[0], ratio[1], di, np.array(m1s), np.array(m2s), S, rq.s0, 3.0, wax, KGAM, rows, best)
    return [dict(zip(CN2, map(float, rows[q]))) for q in range(nb) if best[q] < 1e9]

# ------------------------------------------------------------------ two stages in series
def two_stage(rq, ratio, di=1.0, wax=0.0, nests=(None,), SH1=1.1, i2s=np.arange(3.0, 7.51, 0.5), mods=(0.6, 0.8), mods1=(0.5, 0.6), log=None):
    """Stage 1 drives stage 2 (output carrier).  nests: ring-1 outer radius limits, mm (None = full envelope, in line)."""
    Nrev = rq.N_out*rq.rev_per_cycle; out = []; r1 = dataclasses.replace(rq, SH=max(rq.SH, SH1))
    M2 = simple_stage(rq, 1.0, (i2s[0] - .25, i2s[-1] + .25), rq.R_env, Nrev, rq.n_in/3.5, TP2, mods, wax=wax, Rcmax=rq.R_carrier)   # front carrier plate must enter the 60 mm bearing bore
    if log: log("stage 2 table done")
    for R in nests:
        best = {}
        for i2 in i2s:
            A = M2[abs(M2[:, 0] - i2) <= .25]
            if not len(A): continue
            s2 = A[np.argmin(A[:, 1] + wax*A[:, 2])]; i2x = s2[0]
            M1 = simple_stage(r1, 1/i2x/s2[11], (2.8, 9.0), R or rq.R_env, Nrev*i2x, rq.n_in, 2.0, mods1, 4.0, 0.1)
            for s1 in M1:
                i = s1[0]*i2x; q = int((i - ratio[0])/di)
                if not (ratio[0] <= i < ratio[1]): continue
                mass = s1[1] + s2[1]; sc = mass + wax*s2[26] + 0.5*wax*s1[2]
                if q in best and best[q][0] <= sc: continue
                best[q] = (sc, dict(ratio=i, mass=mass, nest=R or 0, s1=dict(zip(CN, map(float, s1))), s2=dict(zip(CN, map(float, s2))),
                                    axial_serial=s1[26] + s2[26] + 1.0, axial_outside=s2[26] + 1.0, eff_f=s1[11]*s2[11], eff_b=s1[12]*s2[12],
                                    J=s1[13] + s2[13]/s1[0]**2, backlash=3437.75*(JMESH[1]/s2[9] + JMESH[1]/s1[9]/i2x)))
        out += [best[q][1] for q in sorted(best)]
        if log: log(f"nest radius {R}: {len(best)} designs")
    return out

# ------------------------------------------------------------------ cycloidal, 2 discs, ring pins fixed, output pins
def cycloid(rq, i, Rmax=None):
    """Lightest 2-disc cycloid drive of ratio i. Pin load F_max = 4 T/(K1 zp Rp)*(1.3 clearance factor); Hertz line contact."""
    Rmax = Rmax or rq.R_env; zc, zp = i, i + 1; Nrev = rq.N_out*rq.rev_per_cycle; best = None
    ph = np.linspace(0.01, math.pi - .01, 200)
    for Rp in np.arange(24, Rmax - 3.5, 1.0):
        for K1 in (0.5, 0.6, 0.7, 0.8):
            e = K1*Rp/zp
            for rp in (1.0, 1.5, 2.0, 2.5, 3.0):
                if 2*Rp*math.sin(math.pi/zp) < 2*rp + 0.8: continue
                den = K1*(1 + zp)*np.cos(ph) - (1 + zp*K1**2)
                rho0 = Rp*(1 + K1**2 - 2*K1*np.cos(ph))**1.5/den
                rho = rho0 + rp
                if np.any((rho0 > 0) & (0 > rho)) or np.any((rho0 < 0) & (rho >= 0)): continue        # undercut
                l = np.sin(ph)/np.sqrt(1 + K1**2 - 2*K1*np.cos(ph))
                for b in np.arange(4, 14.1, .5):
                    Td = rq.T_peak*1000*0.55; Fm = 1.3*4*Td/(K1*zp*Rp)*K1
                    req = np.abs(rho*rp/(rho0))                    # |rho_c| rp/(|rho_c| +/- rp)
                    sH = float(np.max(0.418*np.sqrt(206e3*Fm*l/(b*req))))
                    sHf = sH*math.sqrt(rq.eq(6.6)/rq.T_peak)
                    if sH > 1500*1.6/rq.SHs or sHf > 1500*rq.ZLVR*znt(Nrev*(i + 1), 1.6)/rq.SH: continue
                    # eccentric needle bearing: tangential T/(i e), radial from pins ~ 1.0 x; total 1.4
                    P = 1.4*Td/(i*e); ok = False
                    for d in np.arange(10, 34, 2):
                        c, c0 = needle(float(d), 2.5, b - 1.5, 0.55)
                        if c0/P >= rq.s0 and (c/(P*rq.T_eq/rq.T_peak))**(10/3)*1e6/(Nrev*(i + 1)) >= 1: ok = True; break
                    if not ok: continue
                    Rd = Rp - rp; Rb = d/2 + 2.5; nw = 8; Rw = (Rd - e + Rb)/2
                    if Rw - Rb < 5.5: continue
                    dw = 5.0; hole = dw/2 + 1.5 + e
                    if 2*Rw*math.sin(math.pi/nw) < 2*hole + 2: nw = 6
                    if 2*Rw*math.sin(math.pi/nw) < 2*hole + 1.5: continue
                    Fw = 4*Td/(nw*Rw)/2*1.0; sbw = Fw*(b*1.5 + 2)/2/(math.pi*dw**3/32)
                    if sbw > 900: continue
                    m = 2*RHO*b*math.pi*(Rd**2 - Rb**2 - nw*hole**2)*0.95
                    m += zp*RHO*math.pi*rp**2*(2*b + 1) + RHO*math.pi*((Rp + rp + 1.5)**2 - (Rp)**2)*(2*b + 1)*.8
                    m += nw*RHO*math.pi*(dw/2 + 1)**2*(2*b + 7) + 2*RHO_C*math.pi*((Rw + 5)**2 - 10**2)*3*0.65
                    m += RHO*math.pi*(Rb**2 - (d/2 - 4)**2)*(2*b + 1)*.8
                    if Rp + rp + 1.5 > Rmax: continue
                    if best is None or m < best["mass"]:
                        Jd = 0.5*RHO*math.pi*(d/2)**4*2*b
                        best = dict(ratio=float(i), mass=float(m), Rp=float(Rp), rp=rp, e=float(e), b=float(b), n=zp, axial=2*b + 1 + 1 + 6.0, OD=2*(Rp + rp + 1.5),
                                    SHs=1500*1.6/sH, SHf=1500*rq.ZLVR*znt(Nrev*(i + 1), 1.6)/sHf, ecc_d=float(d), s0=c0/P, J=float(Jd),
                                    backlash=3437.75*2*0.02/(K1*Rp))
                    break                                          # wider only gets heavier
    return best
