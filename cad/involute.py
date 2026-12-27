"""Real involute tooth outlines. mm. Tooth 0 is centred on +x.
External: involute + trochoid root cut by a 20 deg rack with a 0.3 m tip radius (same basic rack as analysis/gear/gears.py).
Internal: involute space + 0.25 m root fillet arc.  Working geometry (shifts, tip shortening) follows gears.py ext_mesh / int_mesh."""
import math
import numpy as np
AL = math.radians(20); CA, SA, TA = math.cos(AL), math.sin(AL), math.tan(AL); INV = TA - AL
HFP, RFP, HAP = 1.25, .30, 1.0
inv = lambda a: math.tan(a) - a

def stage_geometry(m, zs, zp, zr, a=None, xs=.5):
    """Centre distance a (mm) and sun shift in; planet and ring shifts and all diameters out."""
    lo, hi = sorted(((zs + zp)/2, (zr - zp)/2))
    aw = a/m if a else (lo + hi)/2 + .15
    w = math.acos((zs + zp)/2*CA/aw)
    X = (inv(w) - INV)*(zs + zp)/(2*TA); xp = X - xs; k = X - (aw - (zs + zp)/2)
    ras, rap = zs/2 + HAP + xs - k, zp/2 + HAP + xp - k
    wi = math.acos((zr - zp)/2*CA/aw); xr = xp + (inv(wi) - INV)*(zr - zp)/(2*TA)
    rar = max(zr/2 - HAP + xr, zr/2*CA + .02, aw + zp/2 - HFP + xp + .2)
    return dict(m=m, zs=zs, zp=zp, zr=zr, a=aw*m, xs=xs, xp=xp, xr=xr, ras=ras*m, rap=rap*m, rar=rar*m,
                rfs=m*(zs/2 - HFP + xs), rfp=m*(zp/2 - HFP + xp), rfr=m*(zr/2 + HFP + xr))

def external(z, m, x, ra, thin=0., n=8):
    """One tooth as edges in polar order: list of (kind, [(r, angle)...]) from space centre to space centre."""
    r = m*z/2; rb = r*CA; rho = RFP*m
    cy = -(HFP - RFP - x)*m                                              # fillet centre below the pitch line (towards the axis)
    cx = math.pi*m/4 + thin/2 + (cy - x*m)*TA - rho/CA                   # ... and from the space centreline
    tro = []
    for f in np.linspace(math.pi/2, AL, n):                              # f: direction of the contact normal on the cutter tip
        u = -cx - cy*math.cos(f)/math.sin(f)
        X, Y = cx + u + rho*math.cos(f), cy - rho*math.sin(f) + r
        t = math.atan2(X, Y) - u/r; tro.append((math.hypot(X, Y), t))     # angle from the space centreline
    s0 = (math.pi/2 + 2*x*TA)*m - thin; half = lambda q: s0/2/r + INV - inv(math.acos(min(1., rb/q)))
    rs = tro[-1][0]; g = math.pi/z
    flank = [(q, half(q)) for q in np.linspace(max(rs, rb*1.0001), ra, n)]  # half angle from the tooth centreline
    tro = [(q, g - t) for q, t in tro]; tro[-1] = flank[0]
    return tro, flank, g

def internal(z, m, x, ra, thin=0., n=8):
    """Ring tooth: half angles measured from the centre of the tooth SPACE."""
    r = m*z/2; rb = r*CA; rf = m*(z/2 + HFP + x); rho = .25*m
    e0 = (math.pi/2 + 2*x*TA)*m + thin; sp = lambda q: e0/2/r + INV - inv(math.acos(min(1., rb/q)))
    lo, hi = max(rb*1.0001, ra), rf
    for _ in range(50):
        q = (lo + hi)/2; aq = math.acos(rb/q); ps = sp(q)
        nx, ny = -math.cos(aq + ps), math.sin(aq + ps)                   # into the space, from the flank
        # flank point at (q sin ps, q cos ps); normal of an involute makes the pressure angle with the tangent
        c = (q*math.sin(ps) - rho*math.cos(aq - ps)*1.0, q*math.cos(ps) - rho*math.sin(aq - ps)*1.0)
        if math.hypot(*c) < rf - rho: lo = q
        else: hi = q
    ang = math.atan2(c[0], c[1]); end = (rf, max(ang, .02*m/r))
    a0 = math.atan2(q*math.cos(ps) - c[1], q*math.sin(ps) - c[0]); a1 = math.atan2(c[1], c[0])
    fil = [(math.hypot(c[0] + rho*math.cos(t), c[1] + rho*math.sin(t)), math.atan2(c[0] + rho*math.cos(t), c[1] + rho*math.sin(t))) for t in np.linspace(a1, a0, 5)]
    flank = [(p, sp(p)) for p in np.linspace(q, max(ra, rb*1.0001), n)]
    fil[-1] = flank[0]
    return fil, flank, math.pi/z

def loop(z, m, x, ra, internal_=False, thin=0., n=8, rot=0.):
    """Closed polyline of the whole gear, for 2D checks."""
    f = internal if internal_ else external
    A, B, g = f(z, m, x, ra, thin, n); H = A + B[1:]; P = []
    for k in range(z):
        c = 2*g*(k + (.5 if internal_ else 0)) + rot; T = [(q, -h) for q, h in H] if not internal_ else [(q, h) for q, h in H]
        S = [(q, -h) for q, h in T[::-1]]
        P += [(q*math.cos(c + h), q*math.sin(c + h)) for q, h in (T + S if not internal_ else S + T)]
    return np.array(P)
