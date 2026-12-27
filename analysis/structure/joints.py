"""Every torque joint under torque + side load + tilt together, with no help from friction.   -> joints.json     python analysis/structure/joints.py
Loads for the target: 350 N.m, 3000 N, tilt 90 N.m at the output bearing (60 x 3000/2000), no friction. Goal: 1.3. Other sizes scale: 1.207 x shock torque, 1.5 x radial load and tilt.
The same file sizes the joints: Layout in cad/actuator.py calls run() with the numbers it draws.
Each pin or shoulder is a short steel beam in the two parts it joins; each part is a row of springs (stiffness = its Young's modulus per mm of depth). That gives the edge pressure, which is what crushes aluminium.
Sharing: the parts are taken as rigid rings; the load on the worst pin is then raised by 1/0.7 because fits are never equal (assumed)."""
import os, sys, json, math, numpy as np; H = os.path.dirname(os.path.abspath(__file__)); R = H + '/../..'; PI = math.pi
AL_Y = 386.                                                                     # 7075-T7351 yield, MPa: minimum up to 4 in, Alcoa table seen as a search excerpt
SHOULDER = {3.: (4., 3.), 4.: (5., 3.5), 5.: (6., 4.5), 6.: (8., 5.)}              # thread: shoulder diameter, shoulder depth in the tapped part
PRE = {2.5: 2.6e3, 3.: 3.9e3, 4.: 6.8e3, 5.: 11.1e3, 6.: 15.7e3}                # same table as actuator.SCREW
# the leg's own shoulder screws, greased: tightening torque N m, thread length mm, preload N at friction 0.12 and 0.08.  Chosen so that the short thread does not strip: pi d L x 0.625 x shear yield (0.577 x 386 or 828) is 3.9 kN for M3 in 3 mm of 7075, 16 kN for M5 in 3.5 mm of titanium; torque = preload x (pitch/2pi + friction x (thread radius/cos 30 + head radius)).  By hand, friction assumed
TIGHT = dict(thigh=(1.2, 3.0, 2050., 2900.), shank=(6.0, 3.5, 6500., 9200.))
E = dict(al=71.7e3, steel=205e3, ti=113.8e3); BRG = dict(al=585., steel=1600., ti=1240.)          # bearing yield, MPa: 7075-T73 and Ti-6Al-4V (828 minimum, from memory) about 1.5 x yield, hardened steel; all assumed
TAU_Y = dict(pin=600., s129=635.)                                            # shear yield, MPa: hardened dowel (assumed), 12.9 screw 0.577 x 1100
def lap(d, parts, F, n=60):
    """Pin of diameter d through parts [(length, material, side)], side 0 or 1 pushed apart by F. -> peak pressure in each part, peak shear, peak bending stress."""
    Ltot = sum(p[0] for p in parts); N = int(n); x = np.linspace(0, Ltot, N + 1); h = x[1]; EI = 205e3*PI*d**4/64; GA = 79e3*.9*PI*d**2/4; nd = 2*(N + 1); K = np.zeros((nd + 1, nd + 1)); ph = 12*EI/(GA*h*h); c = EI/h**3/(1 + ph)
    ke = c*np.array([[12, 6*h, -12, 6*h], [6*h, (4+ph)*h*h, -6*h, (2-ph)*h*h], [-12, -6*h, 12, -6*h], [6*h, (2-ph)*h*h, -6*h, (4+ph)*h*h]])
    for i in range(N): K[2*i:2*i+4, 2*i:2*i+4] += ke
    k = np.zeros(N + 1); side = np.zeros(N + 1, int); mat = np.empty(N + 1, object); e = np.cumsum([0] + [p[0] for p in parts])
    for i in range(N + 1): j = min(int(np.searchsorted(e, x[i] + 1e-9, 'right') - 1), len(parts) - 1); k[i] = (E[parts[j][1]] if parts[j][1] else 0.)*h*(.5 if i in (0, N) else 1); side[i] = parts[j][2]; mat[i] = j
    for i in range(N + 1): K[2*i, 2*i] += k[i]; s = side[i]; K[2*i, nd] -= k[i]*s; K[nd, 2*i] -= k[i]*s; K[nd, nd] += k[i]*s
    f = np.zeros(nd + 1); f[nd] = F; u = np.linalg.solve(K, f); q = k*(u[nd]*side - u[0:nd:2]); w = h*np.where((np.arange(N+1) == 0) | (np.arange(N+1) == N), .5, 1); p = abs(q)/(d*w); V = np.cumsum(q); Mb = np.cumsum(V)*h
    return dict(slip_um=float(u[nd]*1e3), pressure_MPa=[float(p[mat == j].max()) for j in range(len(parts))], shear_MPa=float(abs(V).max()/(PI*d*d/4)*4/3), bending_MPa=float(abs(Mb).max()/(PI*d**3/32)))
def joint(name, what, n, r, d, parts, T, F, M, radial, pin, note, share=.7):
    """Worst fastener load. Radial pins: side load only through the tangential part (2F/n), tilt along the axis (2M/nr). Axial pins: F/n everywhere, tilt by the clamped face."""
    th = np.linspace(0, 2*PI, 721); t = T*1e3/(n*r); q = np.hypot(t + 2*F/n*np.sin(th), 2*M*1e3/(n*r)*np.cos(th)).max() if radial else t + F/n
    s = lap(d, parts, q/share); sf = {f'bearing in {m}, part {j+1}': BRG[m]/p for j, ((_, m, _), p) in enumerate(zip(parts, s['pressure_MPa'])) if m}; sf['shear'] = TAU_Y[pin]/s['shear_MPa']; sf['bending'] = TAU_Y[pin]*math.sqrt(3)/max(1e-9, s['bending_MPa'])
    return dict(name=name, what=what, n=n, d_mm=d, circle_mm=2*r, equal_share_N=float(q), design_load_N=float(q/share), **s, safety=sf, lowest=float(min(sf.values())), note=note)
def slip(n, r, T, F, pre, mu, radial): return mu*pre*n/(T*1e3/r + (2 if radial else 1)*F)
def run(g, T=350., F=3000., M0=90., design=None):
    """g: the numbers the CAD draws. Depths e* are in the aluminium side, f* in the steel flange."""
    z1, z2 = g['ratio2']; ring2 = T*z2/(z1 + z2); sun2 = T - ring2; a1, a2 = g['ratio1']; ring1 = sun2*a2/(a1 + a2); M = M0 + F*g['arm']/1e3; o = []
    if g.get('dT'): o.append(joint('thigh', 'shoulder screws through the link into the bulkhead rim', g['nT'], g['OD'], g['dT'], [(g['eT'], 'al', 0), (g['link'], 'al', 1)], T, F, M, True, 's129', f"shoulder {g['dT']:g} mm, {g['eT']:g} mm deep in the rim, link at least {g['link']:g} mm of 7075. The {2*g['OD']:g} mm bore of the link also bears; not counted"))
    if g.get('dO'): o.append(joint('shank', 'shoulder screws through the shank plate and output flange into carrier 2', g['nO'], g['rO'], g['dO'], [(g['eO'], g.get('cm', 'al'), 0), (g['out'], None, 0), (g['shank'], 'al', 1)], T, F, 0, False, 's129', f"shoulder {g['dO']:g} mm, {g['eO']:g} mm deep in the carrier, shank plate at least {g['shank']:g} mm of 7075; the flange between them is taken as idle; tilt goes through the flange face"))
    if g.get('n2'): o.append(joint('ring 2', 'dowels between ring 2 and bulkhead', g['n2'], g['r2'], g['d2'], [(g['e2'], 'al', 0), (g['f2'], 'steel', 1)], ring2, 0, 0, False, 'pin', 'ring 2 torque, %.0f N.m; its screws not counted' % ring2))
    o.append(joint('ring 1', 'countersunk screws in shear', g['ns1'], g['rs1'], g['ds1']*.86, [(g['e2'], 'al', 0), (g['f1'], 'steel', 1)], ring1, 0, 0, False, 's129', 'ring 1 torque, %.0f N.m; the countersinks leave the screws no play; core diameter used' % ring1))
    hot = None
    if g.get('cm') == 'ti' and g.get('nO'):                                      # aluminium shank plate on the titanium carrier, 90 C: the plate grows more and pushes every shoulder outward
        P_ = [(g['eO'], 'ti', 0), (g['out'], None, 0), (g['shank'], 'al', 1)]; gr = g['rO']*(23.4 - 8.6)*1e-3*70; Fr = gr/lap(g['dO'], P_, 1e3)['slip_um']*1e3; Q = next(j for j in o if j['name'] == 'shank')['design_load_N']; Qs = (T*1e3/(g['nO']*g['rO']) + 2*F/g['nO'])/.7
        low = lambda f: (lambda s: min(BRG['ti']/s['pressure_MPa'][0], BRG['al']/s['pressure_MPa'][2], TAU_Y['s129']/s['shear_MPa'], TAU_Y['s129']*math.sqrt(3)/s['bending_MPa']))(lap(g['dO'], P_, f))
        hot = dict(plate_grows_more_um_on_radius=gr, radial_load_per_screw_N=Fr, lowest_round_holes=low(math.hypot(Q, Fr)), lowest_radial_slots=low(Qs), note='90 C against 20 C, no play in the holes. Slots along the radius would take this load away, but then only the screws beside the side load carry it. So the plate keeps round holes; the output flange gets 0.2 mm of play')
    web = T*1e3/(2*PI*g['rw']**2*g['tw']); fr = dict(ring1=slip(g['ns1'], g['rs1'], ring1, 0, PRE[g['ds1']], .10, False), ring2=slip(g['ns2'], g['rs2'], ring2, 0, TIGHT['thigh'][2] if g.get('cm') == 'ti' else PRE[g['ds2']], .10, False))
    if g.get('nT'): fr['thigh'] = slip(g['nT'], g['OD'], T, F, TIGHT['thigh'][2] if g.get('cm') == 'ti' else PRE[g['mT']], .10, True)
    if g.get('nO'): fr['shank'] = slip(g['nO'], g['rO'], T, F, TIGHT['shank'][2] if g.get('cm') == 'ti' else PRE[g['mO']], .10, False)
    return dict(design=design, loads=dict(torque_Nm=T, side_N=F, tilt_at_bearing_Nm=M0, tilt_at_thigh_Nm=M, ring2_Nm=ring2, ring1_Nm=ring1), joints=o, bulkhead_web=dict(radius_mm=g['rw'], thickness_mm=g['tw'], shear_MPa=web, safety=.577*AL_Y/web, note='whole torque through the web between the ring 2 and thigh joints; holes ignored'), friction_alone_at_0p10=fr, **(dict(shank_at_90C=hot) if hot else {}), lowest=min(j['lowest'] for j in o), allowables_MPa=dict(bearing_7075_T73=BRG['al'], bearing_steel=BRG['steel'], shear_dowel=TAU_Y['pin'], shear_12p9=TAU_Y['s129']), src='computed; allowables, load sharing 0.7 and spring stiffness assumed; friction not counted')
if __name__ == '__main__':
    sys.path.insert(0, R + '/cad'); from actuator import Layout; f = os.environ.get('KNEE_DESIGN') or R + '/design.json'; L = Layout(json.load(open(f))); o = L.J; o['design'] = L.d.get('version'); json.dump(o, open((os.environ.get('KNEE_OUT') or H) + '/joints.json', 'w'), indent=1)
    for j in o['joints']: print(f"{j['name']:7s} {j['n']:2d} x {j['d_mm']:g} on {j['circle_mm']:.1f}   {j['design_load_N']:.0f} N each   lowest {j['lowest']:.2f}  ", {k: round(v, 2) for k, v in j['safety'].items()})
    print('friction alone at 0.10', {k: round(v, 2) for k, v in o['friction_alone_at_0p10'].items()}, ' web', round(o['bulkhead_web']['safety'], 1), ' warnings', L.warn)
