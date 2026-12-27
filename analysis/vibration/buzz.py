#!/usr/bin/env python
"""A slow squat: the motor's torque ripple sweeps through the notes of rotor, gear and leg.  How hard does the knee buzz, for how long, and what does a hand feel?
python buzz.py -> buzz.json, buzz_trace.json (one squat, for the page)
Time steps through a whole squat of analysis/thermal/gait.py.  The large motion is given; the buzz on top of it is solved:
  leg     all bending modes of the plane frame in leg.py (assumed leg), foot on a rubber sole, own damping
  gear    torque against twist from driveline.py: soft at low torque, stiff at high, 3.7 mrad of play (analysis/gear/NOTES.md, 12.6 arcmin), so the teeth may let go
  motor   six ripples per electrical turn from the field solver (forces.json), growing with current; 36 and 72 per rotor turn from uneven magnets (tolerances/fe.json), for a stated spread"""
import os, sys, json, math; os.environ.setdefault('OMP_NUM_THREADS', '1')
import numpy as np
from numba import njit
H = os.path.dirname(os.path.abspath(__file__)); R0 = H + '/../..'; sys.path[:0] = [H, R0 + '/analysis/thermal']; PI = math.pi
import leg, gait
I = 22.6705; P_ = 17; PLAY = 12.6/3437.75; ZL = .02       # leg damping ratio (assumed)
DL = json.load(open(H + '/driveline.json')); FJ = json.load(open(H + '/forces.json'))['cases']
def ripple6():
    x, y = [0.], [0.]
    for k in ('walking, 40 % of peak current', 'peak current'): r = FJ[k]['meshes'][-1]; x.append(r['torque_mean_Nm']); y.append(r['torque_orders_mNm']['6']*1e-3)
    return np.array(x), np.array(y)
X6, Y6 = ripple6(); one = np.array(json.load(open(R0 + '/tolerances/fe.json'))['one_pole_1pct']); A1 = 2*np.abs(np.fft.fft(one))[1:4]/len(one)
_z = np.random.default_rng(0).normal(size=(20000, 34)); MAG = {h: np.abs(_z@np.exp(-2j*PI*h*np.arange(34)*36/34))*A1[h - 1] for h in (1, 2)}     # amplitude, N·m at the motor, per 1 % spread
def magnets(pct, q=.5): return float(np.quantile(MAG[1], q))*pct, float(np.quantile(MAG[2], q))*pct
def gear_curve(f_target=None):
    """twist (rad) and torque (N·m); stretched in twist so that the rotor on a rigid leg at 40 N·m rings at f_target"""
    T = np.r_[0, [c['T_Nm'] for c in DL['curve']], 400.]; K = np.array([DL['curve'][0]['K_median']*.6] + [c['K_median'] for c in DL['curve']] + [DL['curve'][-1]['K_median']], float); s = 1.
    if f_target: s = (2*PI*f_target)**2*DL['J_knee_kg_m2']/float(np.interp(40., T, K))
    tt = np.concatenate([np.linspace(a, b, 40, endpoint=False) for a, b in zip(T[:-1], T[1:])] + [[400.]]); kk = np.interp(tt, T, K)*s; tw = np.r_[0, np.cumsum(np.diff(tt)*2/(kk[1:] + kk[:-1]))]; return tw, tt, float(np.interp(40., T, K)*s)
@njit(cache=True)
def interp(x, X, Y):
    lo, hi = 0, len(X) - 1
    if x <= X[0]: return Y[0]
    if x >= X[hi]: return Y[hi] + (x - X[hi])*(Y[hi] - Y[hi - 1])/(X[hi] - X[hi - 1])
    while hi - lo > 1:
        m = (lo + hi)//2
        if X[m] <= x: lo = m
        else: hi = m
    return Y[lo] + (x - X[lo])*(Y[hi] - Y[lo])/(X[hi] - X[lo])
@njit(cache=True)
def run(w, z, pb, pq, dt, n, th, T0, tw, tt, play, cg, am, wl, td, kd, rec, phi, nrec):
    """modal steps, exact for each mode with the force held over the step, force extrapolated to mid-step.  am: ripple amplitudes (order, amp per step row)"""
    m = len(w); x = np.zeros(m); v = np.zeros(m); E = np.zeros((m, 5))
    for i in range(m):
        if w[i] < 1.: E[i, 0], E[i, 1], E[i, 2], E[i, 3], E[i, 4] = dt, 1., dt*dt/2, dt, 1.
        else:
            wd = w[i]*math.sqrt(1 - z[i]**2); e = math.exp(-z[i]*w[i]*dt); c, s = math.cos(wd*dt), math.sin(wd*dt); E[i, 0] = e*s/wd; E[i, 1] = e*(c - z[i]*w[i]/wd*s); E[i, 4] = e*(c + z[i]*w[i]/wd*s); E[i, 2] = (1 - E[i, 4])/w[i]**2; E[i, 3] = E[i, 0]
    out = np.zeros((nrec, 1 + rec.shape[0])); every = n//nrec; fo = 0.; go = 0.; lag = 0.; lag2 = 0.; k = 0
    for j in range(n):
        q = 0.; qd = 0.; rv = 0.
        for i in range(m): q += pb[i]*x[i]; qd += pb[i]*v[i]; rv += pq[i]*v[i]
        a = interp(T0[j], tt, tw); d = a + q
        if d > 0: T = interp(d, tw, tt)
        elif d < -play: T = -interp(-d - play, tw, tt)
        else: T = 0.
        T += cg*qd if T != 0. else 0.
        lag += dt*wl*(kd*rv - lag); lag2 += dt/max(td, dt)*(lag - lag2); r = am[j] - lag2; f = -(T - T0[j]); g = r
        fm, gm = 1.5*f - .5*fo, 1.5*g - .5*go; fo, go = f, g
        if j % every == 0 and k < nrec:
            out[k, 0] = T - T0[j]
            for u in range(rec.shape[0]):
                s_ = 0.
                for i in range(m): s_ += rec[u, i]*(-w[i]*w[i]*x[i] - 2*z[i]*w[i]*v[i] + pb[i]*f + pq[i]*g) if phi[u] == 0 else rec[u, i]*x[i]
                out[k, 1 + u] = s_
            k += 1
        for i in range(m):
            F = pb[i]*fm + pq[i]*gm; xn = E[i, 4]*x[i] + E[i, 0]*v[i] + E[i, 2]*F
            if w[i] < 1.: v[i] = v[i] + dt*F
            else: v[i] = E[i, 1]*v[i] - w[i]*w[i]*E[i, 0]*x[i] + E[i, 3]*F
            x[i] = xn
    return out
def comp(f, amp_err, ph_deg, loop_Hz, delay_us, lead):
    """what the cure delivers of what was asked: amplitude and phase error, current loop of first order plus delay; lead = the drive turns its table forward by the lag it knows"""
    h = np.exp(-2j*PI*f*delay_us*1e-6)/(1 + 1j*f/loop_Hz); h = np.abs(h)*0 + 1. if lead == 'full' else h; return (1 + amp_err)*np.exp(1j*math.radians(ph_deg))*h
LEGS = dict(slim=1., sturdy=8., rigid=200.)       # factor on the bending stiffness of a 40 x 2 mm shank and 50 x 2.5 mm thigh tube; 8 = a 70 x 3 mm shell
def case(f_gear=None, zeta=.04, legk='sturdy', period=3., pct=1., q=.5, cure=None, kd=0., loop=1000., delay=75., dt=4e-6, traces=False, six=1., mag=1., gaitf=None, flex=54.):
    g = gaitf or gait.squat(T=period, n=2000); T_ = g['T']; n = int(T_/dt); t = np.arange(n)*dt; ph = np.interp(t, np.r_[g['t'], T_], np.unwrap(np.r_[g['ang'], g['ang'][0]])); om = np.interp(t, np.r_[g['t'], T_], np.r_[g['w'], g['w'][0]]); T0 = np.abs(np.interp(t, np.r_[g['t'], T_], np.r_[g['tq'], g['tq'][0]])); tw, tt, K40 = gear_curve(f_gear)
    P = dict(leg.LEG, stiffer=LEGS[legk])
    F = leg.frame(flex, True, True, P=P); f0, V = leg.modes(F, 0.); w = 2*PI*f0; z = np.where(f0 < 1, 0, ZL); pb, pq = F['b']@V, V[F['q'], :]
    Tm = T0/I/.96; a6 = np.interp(Tm, X6, Y6)*six; m36, m72 = (x*mag for x in magnets(pct, q)); rot = I*ph; am = np.zeros(n); fm = np.abs(om)*I/2/PI
    for order, amp, sh in ((6*P_, a6, .7), (36, m36, .2), (72, m72, 1.1)):
        ex = np.exp(1j*(order*rot + sh)); sg = np.sign(om); y = amp*np.ones(n)*ex
        if cure and (order == 102 and cure.get('six') or order != 102 and cure.get('map')):
            c = comp(fm*order, cure.get('amp', .1), cure.get('deg', 5.), loop, delay, cure.get('lead')); y = y*(1 - np.where(sg >= 0, c, np.conj(c)))
        am += y.real*I
    Kt = K40; cg = 2*zeta*math.sqrt(Kt*DL['J_knee_kg_m2']); rec = [F['hip'][0]@V, F['hip'][1]@V, F['shank']@V, F['thigh']@V, F['ankle'][0]@V, F['ankle'][1]@V]; flag = np.array([0, 0, 0, 0, 1, 1]); every = max(1, int(5e-5/dt)); nr = n//every
    o = run(w, z, pb, pq, dt, n, ph, T0, tw, tt, PLAY, cg, am, 2*PI*loop, delay*1e-6, kd*I*I, np.array(rec), flag, nr); tr = np.arange(nr)*dt*every
    # drop the start-up, high-pass by removing a 25 ms running mean
    hp = lambda y: y - np.convolve(y, np.ones(501)/501, 'same'); Y = np.stack([hp(o[:, k]) for k in range(o.shape[1])], 1); Y[tr < .03] = 0; Y[tr > T_ - .03] = 0; ks = P['sole_N_m']; ft = np.hypot(Y[:, 5]*ks[0], Y[:, 6]*ks[1]); hip = np.hypot(Y[:, 1], Y[:, 2])
    def envelope(y, nn=101): return np.sqrt(np.convolve(y*y, np.ones(nn)/nn, 'same')*2)
    eT = envelope(Y[:, 0]); k = int(np.argmax(eT)); above = eT > .5*eT[k]; a = k
    while a > 0 and above[a - 1]: a -= 1
    b = k
    while b < nr - 1 and above[b + 1]: b += 1
    sp = np.abs(np.fft.rfft(Y[max(0, k - 400):k + 400, 0]*np.hanning(min(800, len(Y[max(0, k - 400):k + 400, 0]))))); fr = np.fft.rfftfreq(min(800, len(Y[max(0, k - 400):k + 400, 0])), tr[1])
    r = dict(gear_Hz=f_gear or round(math.sqrt(K40/DL['J_knee_kg_m2'])/2/PI), damping=zeta, leg=legk, squat_s=period, magnet_spread_pct=pct, torque_ripple_peak_Nm=round(float(eT[k]), 2), at_s=round(float(tr[k]), 2), knee_rad_s=round(float(abs(np.interp(tr[k], t, om))), 2), knee_torque_Nm=round(float(np.interp(tr[k], t, T0)), 1), note_Hz=round(float(fr[int(np.argmax(sp))])), lasts_ms=round(float((b - a)*tr[1]*1e3)), rms_whole_squat_Nm=round(float(np.sqrt((Y[:, 0]**2).mean())), 3), hip_m_s2=round(float(envelope(hip).max()/math.sqrt(1)), 2), shank_m_s2=round(float(envelope(Y[:, 3]).max()), 1), shank_um=round(float(envelope(Y[:, 3]).max()/(2*PI*max(fr[int(np.argmax(sp))], 1.))**2*1e6), 2), thigh_m_s2=round(float(envelope(Y[:, 4]).max()), 1), foot_N=round(float(envelope(ft).max()), 2), teeth_let_go=bool((np.abs(o[:, 0]) > np.interp(tr, t, T0)).any()))
    return (r, dict(t=tr, T=Y[:, 0], env=eT, shank=Y[:, 3], w=np.interp(tr, t, om), T0=np.interp(tr, t, T0))) if traces else r
FULL = dict(six=True, map=True, lead='full')          # both tables, turned forward by the lag the drive knows; left over: 10 % amplitude, 5 degrees
CURES = dict(none={}, sixth_only=dict(cure=dict(six=True, lead='full')), map_only=dict(cure=dict(map=True, lead='full')), both=dict(cure=FULL), both_lag_ignored_1kHz_loop=dict(cure=dict(six=True, map=True), loop=1000.), both_lag_ignored_300Hz_loop=dict(cure=dict(six=True, map=True), loop=300., delay=100.),
             rate_damping_only=dict(kd=.045, loop=1000.), both_and_rate_damping=dict(cure=FULL, kd=.045, loop=1000.))
def study(part, k=0, n=1):
    J = []
    if part == 'spread':  J = [dict(f_gear=f, legk=l, zeta=z) for f in (120., 200., None) for l in LEGS for z in (.02, .05, .10)]
    if part == 'speed':   J = [dict(f_gear=f, legk=l, zeta=.05, period=p) for p in (1.5, 2., 5., 8.) for f, l in ((120., 'rigid'), (200., 'rigid'), (None, 'rigid'), (None, 'sturdy'))]
    if part == 'cure':    J = [dict(f_gear=f, legk=l, zeta=.05, name=c) for f, l in ((120., 'rigid'), (200., 'rigid'), (None, 'rigid'), (None, 'sturdy')) for c in CURES]
    if part == 'magnets': J = [dict(f_gear=f, legk='rigid', zeta=.05, pct=p, six=s, q=q) for f in (120., 200., None) for p, s, q in ((1., 0., .5), (1., 0., .95), (.3, 1., .5), (0., 1., .5), (2., 1., .5), (3., 1., .5))]
    if part == 'gaits':   J = [dict(f_gear=f, legk='rigid', zeta=.05, gaitf=g, name=c) for g in ('walk', 'run') for f in (120., 200., None) for c in ('none', 'both')]
    out = []
    for j in J[k::n]:
        c = j.pop('name', None); gn = j.pop('gaitf', None); kw = dict(gaitf=gait.walk(n=2000, gait=gn), flex=30. if gn == 'walk' else 45.) if gn else {}; r = case(**j, **kw, **(CURES[c] if c else {}))
        if gn: r['gait'] = gn
        r['x'] = 0; del r['x']; r.update({a: b for a, b in j.items() if a in ('six', 'q')})
        if c: r['cure'] = c
        out.append(r); print(json.dumps(r), flush=True)
    return out
if __name__ == '__main__':
    if sys.argv[1] == 'study': study(sys.argv[2], int(sys.argv[3]), int(sys.argv[4]))
    if sys.argv[1] == 'check':
        for dt in (4e-6, 2e-6): print(dt, case(None, .05, 'rigid', dt=dt))
    if sys.argv[1] == 'collect':
        import glob; R = []
        for p in sorted(glob.glob(R0 + '/scratch/vib/bz_*.log')): part = p.split('bz_')[1].split('_')[0]; R += [dict(json.loads(l), study=part) for l in open(p) if l.startswith('{')]
        for r in R:
            if r.get('gait'): r['one_stride_s'] = 1.1 if r['gait'] == 'walk' else .74; r.pop('squat_s'); r['rms_whole_stride_Nm'] = r.pop('rms_whole_squat_Nm')
        rng = lambda q, k: [min(r[k] for r in q), max(r[k] for r in q)]; sp = [r for r in R if r['study'] == 'spread']; cu = [r for r in R if r['study'] == 'cure']; S = {}
        ks = ('torque_ripple_peak_Nm', 'lasts_ms', 'note_Hz', 'hip_m_s2', 'shank_m_s2', 'shank_um', 'foot_N'); S['squat_3s_no_cure_all_cases'] = {k: rng(sp, k) for k in ks}
        S['by_cure'] = {c: {k: rng([r for r in cu if r['cure'] == c], k) for k in ks} for c in CURES}
        md = lambda h, q: float(np.quantile(MAG[h], q))*1e3; mg = [r for r in R if r['study'] == 'magnets' and r.get('six') == 0.]
        S['magnets_per_percent_spread'] = dict(motor_ripple_mNm_36_per_turn=dict(half_of_motors_below=round(md(1, .5), 1), nineteen_of_twenty_below=round(md(1, .95), 1)), motor_ripple_mNm_72_per_turn=dict(half_of_motors_below=round(md(2, .5), 1), nineteen_of_twenty_below=round(md(2, .95), 1)), knee_buzz_Nm_magnets_alone={str(r['gear_Hz']) + (' Hz, typical motor' if r['q'] == .5 else ' Hz, one in twenty'): r['torque_ripple_peak_Nm'] for r in mg}, how='multiply by the spread in per cent (one sigma of pole strength)')
        S['with_perfect_magnets_Nm'] = {str(r['gear_Hz']): r['torque_ripple_peak_Nm'] for r in R if r['study'] == 'magnets' and r['magnet_spread_pct'] == 0.}
        S['gaits'] = {f"{r['gait']}, {r['cure']}, {r['gear_Hz']:g} Hz": r['torque_ripple_peak_Nm'] for r in R if r['study'] == 'gaits'}
        json.dump(dict(design='v3', src='computed (buzz.py); leg, damping, magnet spread, errors of the cure assumed', leg=leg.LEG, legs=LEGS, play_rad=PLAY, leg_damping_ratio=ZL, sixth_ripple_mNm=dict(motor_Nm=X6.tolist(), mNm=(Y6*1e3).tolist()), summary=S, rows=R), open(H + '/buzz.json', 'w'), indent=1); print(json.dumps(S, indent=1))
    if sys.argv[1] == 'trace':
        NP = 300; o = dict(what='one slow squat, 3 s, simulated. ripple = height of the buzz above and below the torque asked for: the largest value in each hundredth of a second. cured = the drive knows its sixth harmonic and its magnets, with 10 % and 5 degrees of error left', src='computed (buzz.py); leg, damping 5 % and 1 % magnet spread assumed; gear note 343 Hz, stiff leg')
        for c, key in (('none', 'ripple_Nm'), ('both', 'ripple_cured_Nm')):
            r, tr = case(None, .05, 'rigid', traces=True, **CURES[c]); e = np.asarray(tr['env']); m = len(e)//NP; bn = lambda x: np.asarray(x)[:m*NP].reshape(NP, m)
            o['t_s'] = bn(tr['t']).mean(1).round(3).tolist(); o['torque_asked_Nm'] = bn(tr['T0']).mean(1).round(1).tolist(); o['knee_rad_s'] = bn(tr['w']).mean(1).round(2).tolist(); o[key] = bn(e).max(1).round(2).tolist()
        json.dump(o, open(H + '/buzz_trace.json', 'w')); print(len(o['t_s']), max(o['ripple_Nm']), max(o['ripple_cured_Nm']), os.path.getsize(H + '/buzz_trace.json'))
