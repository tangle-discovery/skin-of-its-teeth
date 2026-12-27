"""Dimensioned drawings, A3, one PDF plus one SVG per sheet, from the same meshes and Layout as the CAD.
Called by actuator.py:  sheets(L, P, M, masses, out)  ->  out/drawings/*.svg, out/drawings/knee_actuator.pdf
Tolerances and fits are the designer's choice (assumed shop capability), not a supplier's quote.
Sheets: 1 arrangement, 2 housing, 3 ring 2, 4 carrier 2, 5 ring 1, 6 stator stack with its shrink fit, 7 planet pins, 8 sun shafts and carrier 1, 9 rotor."""
import os, sys, json, math, numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '../analysis/structure'))
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
# lead taper of the stage-2 planets, um over the face: the pins of this carrier lean 8 to 11 um under load (gear engineer). Known for v3.1 and v3.2 only; another design must bring its own number
taper2 = lambda d: d.get('gear', {}).get('planet2_taper_um', 10 if d.get('version') in ('v3.1', 'v3.2') else 0)
from matplotlib.path import Path; from matplotlib.patches import PathPatch; from matplotlib.backends.backend_pdf import PdfPages
matplotlib.rcParams.update({'font.family': 'DejaVu Sans', 'font.size': 6.5, 'hatch.linewidth': .3, 'svg.fonttype': 'none'})
MM = 1/25.4; INK = '#16202a'; HATCH = ['////', '\\\\\\\\', '//////', '\\\\\\\\\\\\', '///', '\\\\\\']
def cutlines(mesh, origin, normal, ax):
    import trimesh
    x, n, t = mesh; m = trimesh.Trimesh(x, t, process=True, merge_norm=True, merge_tex=True); s = m.section(plane_origin=origin, plane_normal=normal); return [] if s is None else [ax(e) for e in s.discrete]
class Sheet:
    def __init__(s, no, of, title, scale, note, L, mass):
        s.f = plt.figure(figsize=(420*MM, 297*MM)); s.a = s.f.add_axes([0, 0, 1, 1]); s.a.set_xlim(0, 420); s.a.set_ylim(0, 297); s.a.axis('off'); s.k = scale; s.no = no; a = s.a
        for r, w in ((8, 1.2), (6, .4)): a.add_patch(plt.Rectangle((r, r), 420 - 2*r, 297 - 2*r, fill=False, ec=INK, lw=w))
        x, y = 262, 8; a.add_patch(plt.Rectangle((x, y), 150, 34, fill=False, ec=INK, lw=1))
        a.plot([x, x + 150], [y + 20]*2, c=INK, lw=.5); a.plot([x + 100]*2, [y, y + 20], c=INK, lw=.5)
        a.text(x + 3, y + 26, title, size=12, weight='bold', va='center'); a.text(x + 3, y + 14, f'Knee actuator, design {L.d.get("version", "?")}   {mass}', size=7.5, va='center')
        a.text(x + 3, y + 5, 'Dimensions in mm. Unless stated: turned and milled \u00b10.05, edges broken 0.2, Ra 1.6.', size=6, va='center'); a.text(x + 103, y + 14, f'Scale {scale:g}:1  on A3', size=8, va='center'); a.text(x + 103, y + 5, f'Sheet {no} of {of}', size=8, va='center')
        a.text(14, 14, note, size=6.8, va='bottom', linespacing=1.55)
    def table(s, x, y, cols, rows, dy=5.2, size=6.8, title=None):
        if title: s.a.text(x, y + 6.5, title, size=8, weight='bold')
        for j, row in enumerate(rows):
            for t, c in zip(row, cols): s.a.text(x + c, y - dy*j, t, size=size, weight='bold' if j == 0 else 'normal', va='center')
            s.a.plot([x - 2, x + cols[-1]], [y - dy*(j + .5)]*2, c=INK, lw=.25)
    clip = None
    def view(s, x, y, label=None): s.o = (x, y); s.a.text(x, y, '') ; label and s.a.text(x, label[1], label[0], size=8.5, weight='bold', ha='center')
    def P(s, u, v): return s.o[0] + s.k*np.asarray(u), s.o[1] + s.k*np.asarray(v)
    def cut(s, mesh, origin, normal, ax, hatch='////', fc='white', lw=.7, ec=INK):
        from shapely.geometry import Polygon; from shapely.ops import unary_union
        reg = []
        for m in (mesh if isinstance(mesh, list) else [mesh]):
            g = Polygon()
            for e in cutlines(m, origin, normal, ax):
                if len(e) > 3: g = g.symmetric_difference(Polygon(e).buffer(0))          # a loop inside a loop is a hole
            reg.append(g)
        g = unary_union([q.buffer(.004, join_style=2) for q in reg]).buffer(-.004, join_style=2) if len(reg) > 1 else reg[0]
        vs, cs = [], []
        for q in getattr(g, 'geoms', [g]):
            if q.is_empty or q.geom_type != 'Polygon': continue
            q = __import__('shapely').geometry.polygon.orient(q)
            for e in (q.exterior, *q.interiors):
                e = np.array(e.coords); u, v = s.P(e[:, 0], e[:, 1]); vs += list(np.c_[u, v]); cs += [Path.MOVETO] + [Path.LINETO]*(len(u) - 2) + [Path.CLOSEPOLY]
        if vs:
            q = s.a.add_patch(PathPatch(Path(vs, cs), fc=fc, ec=ec, lw=lw, hatch=hatch))
            if s.clip: q.set_clip_path(plt.Rectangle((s.clip[0], s.clip[1]), s.clip[2] - s.clip[0], s.clip[3] - s.clip[1], transform=s.a.transData))
    def axis(s, u0, u1, v=0): x, y = s.P([u0, u1], [v, v]); s.a.plot(x, y, c='#a33', lw=.5, dashes=(12, 3, 2, 3))
    def cross(s, r):
        for q in (([-r, r], [0, 0]), ([0, 0], [-r, r])): x, y = s.P(*q); s.a.plot(x, y, c='#a33', lw=.4, dashes=(12, 3, 2, 3))
    def arrow(s, p, q): s.a.annotate('', q, p, arrowprops=dict(arrowstyle='<|-|>,head_length=.28,head_width=.09', lw=.5, color=INK, shrinkA=0, shrinkB=0))
    def dia(s, u, r, at, text):
        """Diameter: extension lines from (u, +-r) to paper x = at."""
        x, y = s.P([u, u], [r, -r])
        for yy in y: s.a.plot([x[0], at + (1.5 if at > x[0] else -1.5)], [yy, yy], c=INK, lw=.3)
        s.arrow((at, y[0]), (at, y[1])); s.a.text(at - .8, s.o[1] + 3, text, rotation=90, ha='right', va='bottom', size=6.6, bbox=dict(fc='white', ec='none', pad=.6))
    def length(s, u0, u1, v, at, text):
        """Length between axial positions; extension lines from height v to paper y = at."""
        x, y = s.P([u0, u1], [v, v])
        for xx in x: s.a.plot([xx, xx], [y[0], at + (1.5 if at > y[0] else -1.5)], c=INK, lw=.3)
        s.arrow((x[0], at), (x[1], at)); s.a.text(x.mean(), at + .8, text, ha='center', va='bottom', size=6.6, bbox=dict(fc='white', ec='none', pad=.4))
    def lead(s, u, v, tx, ty, text, ha='left'):
        x, y = s.P(u, v); s.a.annotate(text, (float(x), float(y)), (tx, ty), size=6.6, ha=ha, va='center', arrowprops=dict(arrowstyle='-|>,head_length=.28,head_width=.09', lw=.5, color=INK, shrinkA=1, shrinkB=0))
AX = lambda e: np.c_[e[:, 2], e[:, 0]]; EN = lambda e: np.c_[e[:, 0], e[:, 1]]; YP = ((0, 0, 0), (0, 1, 1e-5))
def fitdata(L):
    """The contact FE of the shrink fit, only if it was run for this geometry and fit."""
    f = (os.environ.get('KNEE_OUT') or os.path.join(os.path.dirname(os.path.abspath(__file__)), '../analysis/structure')) + '/stator_fit_fe.json'
    try: q = json.load(open(f))
    except OSError: return None
    return q if abs(q['diameter_mm'] - 2*L.Rso) < 1e-3 and 'bore' in q and max(abs(a/1e3 - b) for a, b in zip(q['fit_um_on_diameter'], L.fit)) < 1e-4 else None
def more(L, M, mj, S, N, m_, turned, ht):
    """Sheets 5 to 9."""
    A, C = L.G; bk = L.bk; g1 = L.g1; BS = '\\'*8; mz = L.mz
    tooth = lambda q, z, x, ra, rf: f'{q[z]} teeth, module {q["m"]:g}, 20 deg, spur, x = {q[x]:+.4f}, tip \u00d8{2*q[ra]:.3f}, root \u00d8{2*q[rf]:.3f}, ISO 1328 grade 7'
    # 5 ring gear 1
    z0, z1 = g1[0], bk[0] + .8; rfl = L.rs1 + 2.4; s = Sheet(5, N, 'Ring gear 1', 3, f'''31CrMoV9, quenched and tempered, gas nitrided: case 0.10 to 0.15 on the teeth (deeper would harden the thin tips right through), 700 HV min, white layer 0.008 max.
Nitriding depth measured to core hardness + 50 HV (NHD, ISO 18203). Teeth: edges broken 0.03 to 0.06 before nitriding.
The 0.2 of the title block does not apply to teeth.
Teeth: {tooth(A, "zr", "xr", "rar", "rfr")}.
Skived, not ground after the furnace; space widened {L.backlash/2:.3f}. Wall outside the tooth roots {L.Ro1 - A["rfr"]:.1f}. Skive with 0.003 of opposite taper over the face
(the free end stands proud), corrected from the first ring.   Before the furnace: seat +0.30 on diameter, mounting face +0.15, both masked with stop-off paint.
After the furnace: a toothed mandrel in the tooth spaces holds the pitch circle round (datum B). In that chucking finish seat and
mounting face, runout 0.01 to B. Then drill and countersink the flange.
Gate, ring screwed to a flat round master seat: lead slope 0.007 max over the face, both flanks, 8 teeth evenly spaced;
out of round 0.015 max at the pitch circle (highest minus lowest radius). One coupon per furnace load, cut for case depth.
Seat in the bulkhead: {ht("stage1.ring")}. No press: it would bend the teeth.
Flange \u00d8{2*rfl:.2f} passes the stator bore \u00d8{2*L.Rs:.2f}. Room to the rotor {L.Rrb - L.Ro1:.2f} on radius.   Stock, limits and process are assumed shop values.''', L, m_('stage1.ring')); s.o = (95 - s.k*z0, 182); s.a.text(118, 276, 'Section A-A', size=8.5, weight='bold', ha='center'); s.cut(M['stage1.ring'], *YP, AX); s.axis(z0 - 4, z1 + 4); s.dia(z0, L.Ro1, 74, f'\u00d8{2*L.Ro1:.2f} body'); s.dia(z0, A['rar'], 82, f'\u00d8{2*A["rar"]:.2f} tips'); s.dia(z1, L.Ro1, 160, f'\u00d8{2*L.Ro1:.2f} h6 seat'); s.dia(bk[0], rfl, 168, f'\u00d8{2*rfl:.2f} flange')
    for i, (u0, u1, t) in enumerate(((z0, z1, f'{z1 - z0:.2f}'), (z0, bk[0], f'{bk[0] - z0:.2f} to the mounting face'), (z0, g1[1], f'{g1[1] - g1[0]:.2f} teeth'), (bk[0] - 1.8, bk[0], '1.8'))): s.length(u0, u1, -rfl, 72 + 5.5*i, t)
    s.view(300, 178, (f'Flange, cut at z = {bk[0] - .9:.1f}', 275)); s.cut(M['stage1.ring'], (0, 0, bk[0] - .9), (1e-5, 0, 1), EN); s.cross(rfl + 4); s.lead(L.rs1, 0, 400, 205, f'{L.n1s} x \u00d82.6\ncsk 90 for M2.5\non \u00d8{2*L.rs1:.2f}', 'center'); S.append(s)
    # 6 stator stack
    q = fitdata(L); so = L.stop; sh = [v/1e3 for v in q['bore']['shrinks_on_diameter_um']] if q else None; cut_d = 2*L.Rs + (sum(sh)/2 if q else 0); hot = q['drop_in']['housing_C_for_100um_clearance_at_tightest'] if q else 20 + (L.fit[1] + .1)/(2*L.Rso*23.4e-6)
    s = Sheet(6, N, 'Stator stack and its shrink fit', 1.6, f'''49 % cobalt-iron sheet, 0.2 thick. Cut blanks oversize, anneal, bond, then wire-cut bore, slots and outside in ONE setting; light etch.
Never grind the bore, the teeth or the slot bottoms: grinding smears the sheet edges into one conducting skin and adds loss.
Outside \u00d8{2*L.Rso:.3f} \u00b10.010; measure it, then bore the housing {L.fit[0]:.3f} to {L.fit[1]:.3f} smaller at 20 C.
Bore: cut \u00d8{cut_d:.3f} \u00b10.010, round and true to the outside within 0.010{"; the press closes it by %.3f to %.3f, to \u00d8%.3f" % (*sh, 2*L.Rs) if q else ""}.
First {round(so["long"]/.2)} sheets at the front end: three notches {so["w"] + .06:g} wide x {so["deep"] + .05:g} deep behind tooth centres, for the stop teeth of the housing.
Order: wind and test on the bench, heat the housing to {hot:.0f} C, drop the stack on its stop (0.10 clearance), cool, pot against a steel plug.
Slots and rear end turns filled with resin WITHOUT voids (vacuum): they stiffen the can against its oval note.
Cure the potting at 120 C at most: hotter and the loosest fit lets go. Retaining compound only fills the gap; it is not counted.
Stop teeth carry the motor torque if the fit is ever lost: {so["torque_Nm"]:.0f} N\u00b7m, {so["bearing_MPa"]:.0f} MPa bearing, {3*so["bearing_MPa"]:.0f} if one carries all. Cover tabs hold the stack from behind.''', L, m_('stator'))
    s.o = (56 - s.k*mz[0], 186); s.a.text(67, 268, 'Section', size=8.5, weight='bold', ha='center'); s.cut(turned(L, type('p', (), {'id': 'stator'}), M['stator']), *YP, AX, BS); s.axis(mz[0] - 4, mz[1] + 4); s.dia(mz[0], L.Rso, 34, f'\u00d8{2*L.Rso:.3f}'); s.dia(mz[0], L.Rs, 43, f'\u00d8{cut_d:.3f} as cut'); s.length(*mz, -L.Rso, 113, f'{L.L:.2f}')
    s.view(155, 186, ('Front face, first sheets', 268)); s.cut(M['stator'], (0, 0, mz[1] - so['long']/2), (1e-5, 0, 1), EN, None, '#dfe5e8', .5); s.cross(L.Rso + 4); a = so['ang'][1]; s.lead((L.Rso - .3)*math.cos(a), (L.Rso - .3)*math.sin(a), 112, 258, 'notch, 3 at\n' + ', '.join(f'{math.degrees(v):.0f}' for v in so['ang']) + ' deg', 'center')
    x = 240
    if q:
        rows = [('Case', 'housing C', 'stator C', 'fit left, mm', 'wall hoop, MPa', 'pressure, MPa', '')]; f_ = lambda w: f"{w['left_um']/1e3:+.3f}"
        for k, v in q['cases'].items(): lo, hi = v['loosest'], v['tightest']; rows.append((k, f"{v['housing_C']:g}", f"{v['stator_C']:g}", f'{f_(lo)} to {f_(hi)}', f"{lo['wall_hoop_MPa']:.0f} to {hi['wall_hoop_MPa']:.0f}", f"{lo['pressure_MPa']:.1f} to {hi['pressure_MPa']:.1f}"))
        s.table(x, 262, (0, 40, 58, 76, 108, 134, 158), rows, title=f'Interference {L.fit[0]:.3f} to {L.fit[1]:.3f} mm on diameter at 20 C: what is left of it'); b = q['bore']['out_of_round_on_radius_um']; y = 262 - 5.2*len(rows) - 2; lo = q['contact_lost_above_C_uniform']
        s.a.text(x - 2, y, f'''Minus = a gap. Housing and stator equally warm: the loosest fit lets go at {lo["loosest"]:.0f} C, the tightest at {lo["tightest"]:.0f} C.
Computed with contact finite elements (analysis/structure/stator_fit_fe.py), linear elastic; temperatures from
analysis/thermal/duty.json. Expansion 23.4 (7075) and 9.7 (cobalt-iron) per million per K, not measured.
Contact covers {100*q["A"]["per_100um"]["contact_share"]:.0f} % of the length; the middle lifts by microns.

Bore after pressing, on radius: taper \u00b1{q["bore"]["taper_on_radius_um"]/2:.0f} \u00b5m along the length; out of round (highest to lowest) {b["channel"]:.1f} \u00b5m from the wire-channel ribs,
about {b["stop_teeth_scaled_by_length"]:.1f} \u00b5m from the stop teeth (scaled by their length from a plane model, not solved in 3D).

Why there are no long key pins on the joint line, which most people would draw: a pin hole cuts the thin yoke,
the ring bends there, and the bore goes out of round by {b["rejected_long_pins"]:.0f} \u00b5m on radius, highest to lowest, in a {1e3*(L.Rs - L.Rm):.0f} \u00b5m air gap.
A wire groove inside the housing does the same: {b["rejected_inside_groove"]:.0f} \u00b5m.''', size=6.8, va='top', linespacing=1.5)
    else: s.a.text(x, 262, 'Shrink-fit finite elements not run for this geometry:\nrun analysis/structure/stator_fit_fe.py', size=7)
    S.append(s)
    # 7 pins
    from pins import pins as pinf; pn = pinf(L); t2 = taper2(L.d); ln2, sub0 = ('cooled in liquid nitrogen, carrier at 90 C, slid in with retaining compound, never pressed dry', 'cooled to -196 C and tempered BEFORE the last grinding (or the cooling at assembly makes them grow for good),\n') if L.c2k == 'ti' else ('Loctite 648', ''); tap2 = f'Stage 2: both flanks {t2:g} \u00b5m thicker at the REAR end (motor side) than at the front, straight along the {L.b[1]:g} mm face, on top of the crown.\nMark the rear face with a laser dot. Solids are drawn without crown and taper. Measure on every planet.\n' if t2 else ''; s = Sheet(7, N, 'Planet pins, needles and planets', 5, f'''Pins: 100Cr6, through hardened 60 HRC, {sub0}ground, hollow, ends chamfered 0.3 x 45. Round 0.002, Ra 0.2.
Stage 1: {L.n[0]} pins \u00d8{L.K[0][0]:g} / \u00d8{.7*L.K[0][0]:.1f}, pressed 0.004 to 0.012 into steel carrier 1.
Stage 2: {L.n[1]} pins \u00d8{L.K[1][0]:g} / \u00d8{.7*L.K[1][0]:.1f} in {"titanium" if L.c2k == "ti" else "7075"} carrier 2, in two size groups, {ln2}:
{ht("stage2.pin")}.
Planets: 18CrNiMo7-6, case hardened 60 HRC, ground, flanks crowned 0.005 (both stages), measured on EVERY planet.
{tap2}Stage 1: {A["zp"]} teeth, module {A["m"]:g}, x = {A["xp"]:+.4f}, tip \u00d8{2*A["rap"]:.3f}, root \u00d8{2*A["rfp"]:.3f}.
Stage 2: {C["zp"]} teeth, module {C["m"]:g}, x = {C["xp"]:+.4f}, tip \u00d8{2*C["rap"]:.3f}, root \u00d8{2*C["rfp"]:.3f}.
20 deg, spur, ISO 1328 grade 7, tooth thinned {L.backlash/2:.3f}.
Planet bore = outer raceway: \u00d8{L.K[0][1]:g} and \u00d8{L.K[1][1]:g}, G6, Ra 0.2, runout to the teeth 0.008.''', L, m_('stage1.pin', 'stage2.pin') + ' of pins')
    for i, (a_, K, x0, y0, gz, zz) in enumerate(((A, L.K[0], 88, 198, L.g1, (L.c1r[0], L.c1f[1])), (C, L.K[1], 285, 198, L.g2, (L.c2r[0], L.c2f[1]))), 1):
        zc = sum(zz)/2; s.o = (x0 - 5*zc, y0 - 5*a_['a']); rp = a_['rap']; s.clip = (x0 - 60, y0 - 5*rp - 9, x0 + 60, y0 + 5*rp + 9); s.a.text(x0, 278, f'Stage {i}: section through planet 1 and its pin', size=8.5, weight='bold', ha='center')
        for id, h, fc in ((f'stage{i}.carrier', '////', 'white'), (f'stage{i}.ring', BS, 'white'), (f'stage{i}.sun', BS, 'white'), (f'stage{i}.planet.0', 'xxxx', 'white'), (f'stage{i}.washer.0', None, '#d8c9a8'), (f'stage{i}.needles.0', None, '#c5ccd1'), (f'stage{i}.pin', BS + BS[:4], '#eef6ff')): s.cut(M[id], *YP, AX, h, fc, 1.1 if id.endswith('pin') else .5)
        s.clip = None; s.axis(zz[0] - 2, zz[1] + 2, a_['a']); lx = x0 + 66; ra = K[0]/2; put = lambda u, v, dy, t: s.lead(u, a_['a'] + v, lx, y0 + dy, t)
        put(zz[1] - 1.2, .85*ra, 40, f'PLANET PIN \u00d8{K[0]:g}\nhollow, does not turn'); put(gz[1] - 1.6, ra + .3*(K[1] - K[0]), 20, f'needle cage\nK{K[0]:g}x{K[1]:g}x{K[2]:g}'); put(gz[1] + .25, K[1]/2 + .7, 2, 'thrust washer 0.3'); put(gz[1] - 3, -(K[1]/2 + a_['rfp'])/2, -20, f'planet, face {gz[1] - gz[0]:g}'); put(zz[1] - 1, -(ra + 1.0), -40, 'carrier plate')
    rows = [('', 'load, N', 'shear', 'beam bending', 'wall ovalling', 'needle contact', 'plate bearing', 'lowest safety', '')]
    for i in (1, 2):
        for k, v in pn[f'stage{i}']['cases'].items(): lo = min(v['safety'], key=v['safety'].get); rows.append((f'Stage {i}, {k.replace(" Nm", "")} N\u00b7m', f"{v['load_N']:.0f}", f"{v['shear_MPa']:.0f}", f"{v['bending_MPa']:.0f}", f"{v['ovalling_MPa'][0]:.0f} to {v['ovalling_MPa'][1]:.0f}", f"{v['needle_contact_MPa']:.0f}", f"{v['plate_bearing_MPa']:.0f}", f"{v['safety'][lo]:.1f} ({lo.replace('_', ' ')})"))
    s.table(190, 92, (0, 30, 48, 62, 86, 112, 140, 166, 214), rows, title='Stress in the pins, MPa, by hand formulas (analysis/structure/pins.py)')
    s.a.text(188, 62, 'Assumed: planet sharing 1.10 (3) and 1.35 (5), needles fill 55 % of the circle, pin yield 1700, roller contact limit 4000. Nothing was measured.', size=6.3, va='top'); S.append(s)
    # 8 sun shafts and carrier 1
    rr, fb, mb = L.rear, L.front, L.mid_b; s = Sheet(8, N, 'Sun shaft 1, carrier 1 with sun 2', 2.5, f'''Both: 18CrNiMo7-6, teeth and bearing seats case hardened 60 HRC, 0.3 to 0.4 deep, core left tough, ground after hardening. Masses {m_("stage1.sun")} and {m_("stage1.carrier", "stage2.sun")}.
Sun 1: {tooth(A, "zs", "xs", "ras", "rfs")}.
Sun 2: {tooth(C, "zs", "xs", "ras", "rfs")}. Both ground STRAIGHT, no crown; tooth thinned {L.backlash/2:.3f}.
Shaft 1: datum = the two bearing seats; teeth and web seat run out 0.008 to them. Hollow \u00d8{2*L.sbore:.1f} for the output-angle tube.
Three \u00d82 H7 dowel holes on the joint line of web and shaft, \u00d8{2*L.rh:.2f}, drilled after the web is on.
Carrier 1: datum = bearing seat \u00d8{mb.d:g} k5. Pin holes {L.n[0]} x \u00d8{L.K[0][0]:g} on \u00d8{2*A["a"]:.2f}, reamed through both plates in one pass, position 0.012.
Sun 2 runs out 0.010; front rotor-bearing bore \u00d8{fb.D:g} H6. Pin holes are blind at the front, so the pins cannot walk.''', L, m_('stage1.sun', 'stage1.carrier', 'stage2.sun')); z0, z1 = rr.z0, fb.z1 - .2; s.o = (62 - s.k*z0, 185); s.a.text(92, 262, 'Sun shaft 1', size=8.5, weight='bold', ha='center'); s.cut(M['stage1.sun'], *YP, AX); s.axis(z0 - 3, z1 + 3); s.dia(z0, rr.ri, 52, f'\u00d8{rr.d:g} k5'); s.dia(L.hub[1], L.rh, 42, f'\u00d8{2*L.rh:.2f} web seat'); s.dia(z1, L.jr, 136, f'\u00d8{fb.d:g} k5'); s.dia(g1[1], A['ras'], 146, f'\u00d8{2*A["ras"]:.2f} tips')
    for i, (u0, u1, t) in enumerate(((z0, z1, f'{z1 - z0:.2f}'), (z0, g1[0], f'{g1[0] - z0:.2f}'), (g1[0], g1[1], f'{g1[1] - g1[0]:g} face'))): s.length(u0, u1, -L.rh, 128 + 6.5*i, t)
    z0, z1 = L.c1r[0], L.g2[1] + .1; s.o = (225 - s.k*z0, 185); s.a.text(268, 262, 'Carrier 1 with sun 2', size=8.5, weight='bold', ha='center'); s.cut([M['stage1.carrier'], M['stage2.sun']], *YP, AX); s.axis(z0 - 3, z1 + 3); s.dia(z0, L.Rc[0], 212, f'\u00d8{2*L.Rc[0]:.2f}'); s.dia(mb.z1, mb.ri, 330, f'\u00d8{mb.d:g} k5'); s.dia(z1, C['ras'], 340, f'\u00d8{2*C["ras"]:.2f} tips'); s.dia(L.c1f[0], fb.ro, 202, f'\u00d8{fb.D:g} H6')
    for i, (u0, u1, t) in enumerate(((z0, z1, f'{z1 - z0:.2f}'), (z0, L.c1f[0], f'{L.c1f[0] - z0:.2f}'), (z0, L.c1r[1], f'{L.tp1:g}'), (L.g2[0] - .3, z1, f'{z1 - L.g2[0] + .3:.2f} sun 2'))): s.length(u0, u1, -L.Rc[0], 106 + 6.5*i, t)
    S.append(s)
    # 9 rotor
    ids = [k for k in ('magN', 'magS', 'magX') if k in M]; nm = 'Halbach order: the side magnets push outward until the glue has cured.' if 'magX' in M else 'Poles alternate.'; s = Sheet(9, N, 'Rotor', 2.5, f'''Ring: {"49 % cobalt-iron bar, annealed" if L.d["motor"].get("rot") == "CoFe" else "low-carbon steel"}, wall {L.Rmb - L.Rrb:.2f}. Web: 7075-T7351.
Web on the steel shaft: {ht("shaft")}.
Heat the web to 130 C and drop it on, drill and fit three \u00d82 dowels on the joint line, bond the ring,
then turn the ring true on its own bearing seats: runout 0.010.
{2*L.p*(2 if "magX" in M else 1)} magnets in a pitch jig, 3M DP490 with 0.05 glass beads under them, clamped until cured. {nm}
Cure at 80 C, not at room temperature: warm magnets shrink across, and glue that set cold is torn in the slits (computed).
Fill the 0.04 slits between magnets with epoxy, no voids; without beads, which do not fit in. Then the tap test: hang the finished rotor
(shaft and magnets on, no bearings) on a thread through the shaft. Tap the rim lightly, on the radius, at several places, with something small and not magnetic. Record it and look at the spectrum.
PASS: no note below 2,000 Hz (the web\u2019s own notes near 2,230 and 2,300 Hz are always there). FAIL: any note below 2,000 Hz; empty slits ring near 1,250 Hz. Computed: analysis/vibration/tap_rotor.py.
Then heat the rotor once to 100 C, let it cool and tap it again. The notes must be the same.
Grind the magnet face to \u00d8{2*L.Rm:.2f} \u00b10.03 after bonding, runout 0.010 to the bearing seats. Air gap {L.Rs - L.Rm:.3f} nominal, before the coat.
Then seal it: grinding takes the nickel off. One thin coat of epoxy, 0.01 to 0.02, cured at 80 C.
Balance with drilled spots in the web rim, G2.5 at the highest speed.''', L, m_('rotor', 'shaft', *ids)); z0 = L.hub[0]; s.o = (90 - s.k*z0, 180); s.a.text(108, 268, 'Section A-A', size=8.5, weight='bold', ha='center')
    for id, h in (('shaft', '////'), ('stage1.sun', None), ('rotor', BS), *((k, 'xxxx') for k in ids)): s.cut(M[id], *YP, AX, h, 'white', .6)
    s.axis(z0 - 6, mz[1] + 10); s.dia(mz[1], L.Rm, 160, f'\u00d8{2*L.Rm:.2f}'); s.dia(mz[1], L.Rmb, 169, f'\u00d8{2*L.Rmb:.2f}'); s.dia(mz[1], L.Rrb, 178, f'\u00d8{2*L.Rrb:.2f}'); s.length(*mz, -L.Rm, 92, f'{L.L:.2f} magnets'); s.length(L.web[0], mz[1] + .1, -L.Rm, 85, f'{mz[1] + .1 - L.web[0]:.2f}')
    s.view(302, 180, ('Magnets, cut at mid length', 268))
    for id, fc in (('rotor', '#dfe5e8'), ('magN', '#c86a5a'), ('magS', '#5a86c8'), ('magX', '#e6e0d0')):
        if id in M: s.cut(M[id], (0, 0, sum(mz)/2), (1e-5, 0, 1), EN, None, fc, .4)
    s.cross(L.Rm + 4); s.a.text(300, 94, 'red: north to the gap    blue: south to the gap    pale: sideways', size=6.8, ha='center'); S.append(s)
def sheets(L, P, M, mj, out):
    import sys; turned = (sys.modules.get('actuator') or sys.modules['__main__']).turned
    d = out + '/drawings'; os.makedirs(d, exist_ok=True); by = {p['id']: p for p in mj['parts']}; S = []; N = 9; m_ = lambda *i: f"{sum(by[q]['mass_g'] for q in i):.1f} g"
    A, C = L.G; xr, bk, OD = L.xr, L.bk, L.OD; nT, nO = L.ST[1], L.SO[1]; zth = L.zth; J = {j['name']: j for j in L.J['joints']}; TS, OS = L.TS, L.OS; fr = L.J['friction_alone_at_0p10']; from hot_fits import fits; HF = fits(L); bp = HF['output_bearing_play']; HF = HF['fits']; hf = {q['id']: q for q in HF}; b3 = lambda v: f'{v[0]/1e3:+.3f} to {v[1]/1e3:+.3f}'.replace('-0.000', '0.000').replace('+0.000', '0.000'); ht = lambda i: f"press {b3(hf[i]['press_um_20C'])} at 20 C, {b3(hf[i]['press_um_hot'])} at 90 C, {b3(hf[i]['press_um_cold'])} at -20 C"
    # 1 general arrangement
    s = Sheet(1, N, 'General arrangement', 2, f'''Mass {mj["total_g"]:.0f} g with cables and grease; no motor drive inside.
Gear ratio {L.d["gear"]["ratio"]:.3f}. Stage 1: {A["zs"]}/{A["zp"]}/{A["zr"]}, module {A["m"]:g}, {L.n[0]} planets. Stage 2: {C["zs"]}/{C["zp"]}/{C["zr"]}, module {C["m"]:g}, {L.n[1]} planets.
Loads: {L.T:g} N\u00b7m peak, {L.Tshock:g} N\u00b7m shock, {L.Fr:g} N radial with {L.Mt:g} N\u00b7m tilt. Output bearing {xr.name}, static safety {L.xr_s0:.1f}.
Thigh: slide the link over the \u00d8{2*OD:g} rim. {nT} radial shoulder screws, shoulder \u00d8{TS["d"]:g}, thread M{L.ST[0]:g}.   Shank: {nO} shoulder screws, shoulder \u00d8{OS["d"]:g}, thread M{L.SO[0]:g}.
The rear cover is structure, not a lid: keep its close spigot and all six screws. They keep the can round (vibration check: first oval note 1,726 Hz without, 3,680 with, worst case).''', L, f'{mj["total_g"]:.0f} g')
    s.view(62, 170, ('Section A-A through planet 1', 268)); k = 0
    for p in P:
        fc = 'white' if p.group not in ('fasteners', 'electronics') else '#d9dee2'; s.cut(turned(L, p, M[p.id]), *YP, AX, None if p.group in ('fasteners', 'electronics') or p.id.endswith(('balls', 'in')) and 'brg' in p.id or 'needles' in p.id else 'xxxx' if p.id.startswith('coil') else HATCH[k % 6], fc, .5); k += 1
    s.axis(-4, L.len + 4); s.length(0, L.len, -OD, 76, f'{L.len:.1f}'); s.length(0, zth, -OD, 82, f'{zth:.2f} thigh screws'); s.dia(0, OD, 40, f'\u00d8{2*OD:g} h7'); s.dia(0, L.Rso, 48, f'\u00d8{2*L.Rso:.2f} stator'); s.dia(L.len, xr.ri + 1.9, 184, f'\u00d8{2*xr.ri + 3.8:g} flange'); 
    xm = float(s.P(L.len, 0)[0]) + 22
    for i, (t, u, v) in enumerate(((f'air gap {L.Rs - L.Rm:.2f}', sum(L.mz)/2, (L.Rs + L.Rm)/2), (f'sensing neck {L.neck_t:g} thick', (L.f2[1] + L.g2[0])/2, L.rn[0] + .4), (f'{xr.name}', xr.z0 + 4, xr.ro - 1), ('lock ring, M%gx0.75' % (2*L.Rlock), L.out[0] + 1, L.Rlock - 1), ('ring gear 2', sum(L.g2)/2, L.Ro2 - 1), ('output flange', L.out[0] + 1, xr.ri))): s.lead(u, v, xm + 8, 262 - 8*i, t)
    s.view(300, 185, (f'From the output side, cut at z = {L.out[0] + .6:.1f}', 278)); k = 0
    for p in P: s.cut(M[p.id], (0, 0, L.out[0] + .6), (1e-5, 0, 1), EN, HATCH[k % 6] if p.id in ('output', 'housing', 'lock') else None, 'white', .5); k += 1
    s.cross(OD + 4); s.lead(L.rbo*math.cos(PI5(L)), L.rbo*math.sin(PI5(L)), 385, 262, f'{nO} x \u00d8{OS["d"]:g} / M{L.SO[0]:g}\non \u00d8{2*L.rbo:g}')
    S.append(s)
    t2 = taper2(L.d)
    rows = [('Gear', 'teeth', 'module', 'shift x', 'tip \u00d8', 'root \u00d8', 'face', 'crown')]
    for i, (q, b) in enumerate(zip(L.G, L.b)):
        for nm, z, x, ra, rf, cr in ((f'Sun {i+1}', 'zs', 'xs', 'ras', 'rfs', 'none'), (f'Planet {i+1}, {L.n[i]} off', 'zp', 'xp', 'rap', 'rfp', '0.005' + (f' + taper {t2/1e3:.3f}' if i and t2 else '')), (f'Ring {i+1}', 'zr', 'xr', 'rar', 'rfr', 'none')): rows.append((nm, f'{q[z]}', f'{q["m"]:g}', f'{q[x]:+.4f}', f'{2*q[ra]:.3f}', f'{2*q[rf]:.3f}', f'{b:g}', cr))
    for j, row in enumerate(rows):
        for t, x in zip(row, (222, 254, 272, 292, 314, 338, 360, 380)): s.a.text(x, 94 - 5.2*j, t, size=6.8, weight='bold' if j == 0 else 'normal', va='center')
        s.a.plot([220, 398], [91.4 - 5.2*j]*2, c=INK, lw=.25)
    s.a.text(220, 50, 'Crown: planet flanks 5 \u00b5m lower at both ends of the face than in the middle, suns and rings straight. It must be measured on every planet:\ntooth strength relies on it. The solids are drawn without it.' + (f'\nPlanet 2 taper: both flanks {t2:g} \u00b5m thicker at the REAR end (motor side) than at the front, on top of the crown. See sheet 7.' if t2 else ''), size=6.3)
    # 2 housing
    tq2 = '\nTighten M3 in this part, greased, to 1.2 N\u00b7m, not more: the thread is only 3 mm deep (computed, friction assumed).' if L.c2k == 'ti' else ''; s = Sheet(2, N, 'Housing with bulkhead', 2, f'''7075-T7351, not T6: the press keeps the wall in tension for good, and T6 can crack slowly under that in damp air. Hard anodised outside, bores masked.
Datum A: \u00d8{2*xr.ro:g} output-bearing bore, bored to the measured bearing: {ht("obrg.out")}. Warm the housing to fit it.
Output bearing class C1: measure its play on arrival, accept {bp["play_on_arrival_um"][0]} to {bp["play_on_arrival_um"][1]} \u00b5m (up to 20: bore this seat to its tight end).\nThe two seats then leave {bp["left_um_20C"][0]} to {bp["left_um_20C"][1]} \u00b5m at 20 C (computed; minus: squeezed).
Above about {bp["outer_ring_loose_above_C"]} C at the housing this press is gone. Shoulder and lock ring still clamp the outer ring along the axis.
Carrier-bearing seat, ring-2 pilot and thread in the same clamping. Carrier-bearing seat, to the measured bearing: {ht("cbrg.out")}.
Stator bore: bored last, to the measured stack (sheet 6): {L.fit[0]:.3f} to {L.fit[1]:.3f} smaller at 20 C, runout 0.02 to A.
Stop ring in front of the stator, {L.stop["ring"]:g} long, inside \u00d8{2*L.stop["ri"]:.2f}, with 3 teeth {L.stop["w"]:g} wide x {L.stop["deep"]:g} deep x {L.stop["long"]:g} long, milled from the rear.
Ring 1 on {L.n1s} x M2.5 (rear face), ring 2 on {L.S2[1]} x M3 (front face), \u00d8{2*L.r2s:.2f}. Faces flat 0.01.
{len(L.DW["ang"])} x \u00d8{L.DW["d"]:g} dowel holes on \u00d8{2*L.DW["r"]:.2f}, reamed through ring 2 and bulkhead together, a push fit.
Thigh: {nT} x \u00d8{TS["d"]:g} H7, {TS["e"]:g} deep from \u00d8{2*OD:g}, then M{L.ST[0]:g}. Ream with the link in place; link 7075, at least 5 thick there. Screw shoulder 7.9 long for 5.{tq2}
Gauge wires leave by the \u00d82.2 hole between two pads, run outside between two low ribs, enter by the rear slot.
Seal the hole. No wire groove inside: it would bend the stator (sheet 6).''', L, m_('housing', 'plate')); s.view(82, 182, ('Section A-A', 274))
    s.cut([M['housing'], M['plate']], *YP, AX, '////')
    s.axis(-4, L.len + 4); s.dia(0, L.Rcov, 66, f'\u00d8{2*L.Rcov:.2f} H7 cover'); s.dia(0, OD, 50, f'\u00d8{2*OD:g} h7'); s.dia(0, L.Rso, 58, f'\u00d8{2*L.Rso:.2f} stator, shrink'); s.dia(L.len, xr.ro, 206, f'\u00d8{2*xr.ro:g} bearing, press'); s.dia(L.len, L.Rlock, 214, f'M{2*L.Rlock:g}x0.75-6H'); s.dia(bk[1], L.mid_b.ro, 200, f'\u00d8{L.mid_b.D:g} bearing') ; s.dia(L.f2[1], L.Rf, 222, f'\u00d8{2*L.Rf:.2f} H7 ring 2 pilot')
    for i, (u0, u1, t) in enumerate(((0, L.len, f'{L.len:.1f}'), (0, xr.z0, f'{xr.z0:.2f} bearing shoulder'), (0, bk[1], f'{bk[1]:.2f}'), (0, bk[0], f'{bk[0]:.2f} bulkhead rear'))): s.length(u0, u1, -OD, 74 + 6*i, t)
    s.view(312, 188, (f'Bulkhead, cut at z = {bk[1] - .4:.1f}', 281))
    s.cut([M['housing'], M['plate']], (0, 0, bk[1] - .4), (1e-5, 0, 1), EN, '////')
    s.cross(OD + 4); s.lead(L.rs1*1, 0, 403, 180, f'{L.n1s} x M2.5\non \u00d8{2*L.rs1:.2f}', 'center'); a = math.pi/L.S2[1]*3; s.lead(L.r2s*math.cos(a), L.r2s*math.sin(a), 400, 250, f'{L.S2[1]} x M3\non \u00d8{2*L.r2s:.2f}', 'center'); a = math.pi/nT; s.lead(OD*math.cos(a), OD*math.sin(a), 403, 216, f'{nT} pads\n\u00d8{TS["d"]:g} H7 / M{L.ST[0]:g}', 'center')
    s.table(232, 84, (0, 16, 60, 90, 106, 142), [('Joint', 'fasteners', 'N on the worst', 'safety', 'friction alone, 0.10', '')] + [(k, f"{q['n']} x \u00d8{q['d_mm']:.3g} on \u00d8{q['circle_mm']:.1f}", f"{q['design_load_N']:.0f}", f"{q['lowest']:.2f}", f"{fr[k.replace(' ', '')]:.2f}") for k, q in J.items()], title=f"Shear path at {L.Tj:.0f} N\u00b7m with {L.Fj:.0f} N side load, friction not counted"); al = L.J['allowables_MPa']
    s.a.text(230, 57.5, f"Computed (analysis/structure/joints.py). Assumed: bearing yield {al['bearing_7075_T73']:.0f} MPa in 7075-T73 and {al['bearing_steel']:.0f} in steel,\nshear yield {al['shear_dowel']:.0f} (dowel) and {al['shear_12p9']:.0f} (12.9 screw); the worst pin takes 1/0.7 of an even share.", size=6.3, va='top'); S.append(s)
    # 3 ring gear 2
    g2, f2 = L.g2, L.f2; s = Sheet(3, N, 'Ring gear 2 with sensing neck', 2.5, f'''31CrMoV9, quenched and tempered, gas nitrided: case 0.15 to 0.20 on the teeth, 700 HV min, white layer 0.008 max.
Nitriding depth measured to core hardness + 50 HV (NHD, ISO 18203). Teeth: edges broken 0.03 to 0.06 before nitriding. The 0.2 of the title block does not apply to teeth.
Teeth: {C["zr"]}, module {C["m"]:g}, 20 deg, spur, x = {C["xr"]:+.4f}, tip \u00d8{2*C["rar"]:.3f}, root \u00d8{2*C["rfr"]:.3f}, ISO 1328 grade 7. Skived, not ground after the furnace; space widened {L.backlash/2:.3f}.
Wall outside the tooth roots {L.Ro2 - C["rfr"]:.1f}. Skive with 0.003 of opposite taper over the face, corrected from the first ring.
Before the furnace: pilot +0.30 on diameter, mounting face +0.15, neck +0.15 a side ({L.neck_t + .3:g} thick), all masked with stop-off paint.
After the furnace, one chucking on a toothed mandrel in the tooth spaces (pitch circle = datum B): finish pilot and face, runout 0.01 to B,
then the neck, last cuts 0.05. Then drill the flange. Ream the dowel holes together with the bulkhead; the dowels, not the pilot, hold it central when hot.
Neck: \u00d8{2*L.rn[0]:.2f} / \u00d8{2*L.rn[1]:.2f}, wall {L.neck_t:g} \u00b10.02 (the torque reading scales with it), Ra 0.8 where gauges sit.
At {L.T:g} N\u00b7m it shears by about {L.T*C["zr"]/(C["zr"] + C["zs"])*1e3/(2*math.pi*(sum(L.rn)/2)**2*L.neck_t)/80000*1e6:.0f} microstrain (hand calculation; ring 2 carries {C["zr"]/(C["zr"] + C["zs"]):.3f} of the output torque).
Gate, ring screwed to a flat round master seat: lead slope 0.007 max over the face, both flanks, 8 teeth;
out of round 0.015 max at the pitch circle. One coupon per furnace load, cut for case depth. Stock and limits are assumed shop values.''', L, m_('stage2.ring')); s.view(20, 175, None); s.o = (80 - s.k*f2[0], 175); s.a.text(110, 268, 'Section A-A', size=8.5, weight='bold', ha='center'); s.cut(M['stage2.ring'], *YP, AX); s.axis(f2[0] - 4, g2[1] + 4); s.dia(f2[0], L.Rf, 56, f'\u00d8{2*L.Rf:.2f} h6'); s.dia(g2[1], L.Ro2, 134, f'\u00d8{2*L.Ro2:.2f}'); s.dia(g2[1], C['rar'], 126, f'\u00d8{2*C["rar"]:.2f} tips')
    for i, (u0, u1, t) in enumerate(((f2[0], g2[1], f'{g2[1] - f2[0]:.2f}'), (f2[0], g2[0], f'{g2[0] - f2[0]:.2f}'), (f2[0], f2[1], f'{L.fl2:g}'))): s.length(u0, u1, -L.Ro2, 72 + 5.5*i, t)
    s.view(290, 178, (f'Flange, cut at z = {f2[0] + .5:.1f}', 282)); s.cut(M['stage2.ring'], (0, 0, f2[0] + .5), (1e-5, 0, 1), EN); s.cross(L.Rf + 4); a = math.pi/L.S2[1]; s.lead(L.r2s*math.cos(a), L.r2s*math.sin(a), 392, 200, f'{L.S2[1]} x \u00d83.1\ncsk 90 for M3\non \u00d8{2*L.r2s:.2f}', 'center'); a = L.DW['ang'][1] if len(L.DW['ang']) > 1 else 0; L.DW['ang'] and s.lead(L.DW['r']*math.cos(a), L.DW['r']*math.sin(a), 340, 275, f"{len(L.DW['ang'])} x \u00d8{L.DW['d']:g} H7 for dowels, on \u00d8{2*L.DW['r']:.2f}\nreamed together with the bulkhead", 'center'); S.append(s)
    # 4 carrier 2
    r2, f, k2 = L.c2r, L.c2f, L.K[1]; tq4 = ' Tighten M5, greased, to 6 N\u00b7m, M3 to 1.2: M5 has 3.5 of thread (computed, friction assumed).\nOutput flange: ten shoulder holes 6.2, because aluminium grows 0.026 more on radius here at 90 C. Shank plate: round 6 H7, no slots. Screw shoulder 11.4 long for a 5 mm plate.' if L.c2k == 'ti' else ''; peen = '\nReam them 0.02 under size, shot-peen the bores (steel shot S110, 0.15 to 0.20 mm A), hone to size, at most 0.01 off a side.\nRubbing cost polished Ti-6Al-4V 70 % of its fatigue strength in one test (Lockheed 1972), and peened Ti-6Al-4V nothing in another (GE 1971).' if L.c2k == 'ti' else ''; c2n = '\nAnnealed bar, deburred; the bronze washers run on the planets, not on the titanium.\nSteel seizes in bare titanium: grease every screw, never press a dry pin.' if L.c2k == 'ti' else ''; seat = f'ground or finish-turned to the measured bearing, ring warmed to 90 C and dropped on: {ht("obrg.in")}.\nFront face 0.02 to 0.04 below the measured inner ring (drawn: 0.03), so that the output flange clamps the ring and not the carrier' if L.c2k == 'ti' else f'turned to the measured bearing, a slide fit clamped by the output flange: {ht("obrg.in")}'; s = Sheet(4, N, 'Carrier 2, output carrier', 2.5, f'''{L.c2mat}, machined in one piece. Planets go in from the side, pins from the front.{c2n}
Rear plate inside \u00d8{2*max(C["ras"] + .9, min(L.mid_b.ro + 1.8, C["a"] - k2[0]/2 - 1.54)):.1f}, so that metal closes round every pin hole.
Pin holes: {L.n[1]} x \u00d8{k2[0]:g} on \u00d8{2*C["a"]:.2f}, reamed through both plates in one pass, position 0.015 to datum A.{peen}
Sort the ground pins in two size groups and match them to the holes: {ht("stage2.pin")}.
{'Retaining compound as well' if L.c2k == 'ti' else 'Loctite 648 as well'}; the shoulder at the rear end stops the pin. Front plate {L.tp2 + L.boss2:g} thick in bosses round the pins, {L.tp2:g} elsewhere.
Datum A: \u00d8{2*xr.ri:g} seat of the output bearing, {seat}.
Bearing shoulder square to A within 0.01.{tq4}''', L, m_('stage2.carrier')); s.o = (70 - s.k*r2[0], 175); s.a.text(105, 268, 'Section A-A', size=8.5, weight='bold', ha='center'); s.cut(M['stage2.carrier'], *YP, AX); s.axis(r2[0] - 4, L.out[0] + 4); s.dia(r2[0], L.Rc[1], 46, f'\u00d8{2*L.Rc[1]:.2f}'); s.dia(xr.z1 - .03, xr.ri, 144, f'\u00d8{2*xr.ri:g} ' + ('press' if L.c2k == 'ti' else 'slide')); s.dia(f[0], xr.ri + 1.6, 152, f'\u00d8{2*xr.ri + 3.2:g}')
    for i, (u0, u1, t) in enumerate(((r2[0], xr.z1 - .03, f'{xr.z1 - .03 - r2[0]:.2f}'), (r2[0], xr.z0, f'{xr.z0 - r2[0]:.2f}'), (r2[0], f[0], f'{f[0] - r2[0]:.2f}'), (r2[0], r2[1], f'{L.tp2:g}'))): s.length(u0, u1, -L.Rc[1], 66 + 6.5*i, t)
    s.view(290, 188, (f'Between the plates, cut at z = {sum(L.g2)/2:.1f}, and front face', 285)); s.cut(M['stage2.carrier'], (0, 0, L.out[0] - .5), (1e-5, 0, 1), EN, None, 'white', .4, '#8a959d'); s.cut(M['stage2.carrier'], (0, 0, sum(L.g2)/2), (1e-5, 0, 1), EN); s.cross(xr.ri + 4); s.lead(L.rbo*math.cos(PI5(L)), L.rbo*math.sin(PI5(L)), 385, 262, f'{nO} x \u00d8{OS["d"]:g} H7, {OS["e"]:g} deep,\nthen M{L.SO[0]:g}, on \u00d8{2*L.rbo:g}', 'center')
    s.table(196, 88, (0, 50, 66, 98, 130, 162), [('Bearings, pins and rings: press on diameter' if L.c2k == 'ti' else 'Steel in 7075: press on diameter', 'size', '20 C', '90 C', '-20 C', '')] + [(q['seat'], f"{q['d_mm']:g}", *(b3(q[k]) for k in ('press_um_20C', 'press_um_hot', 'press_um_cold'))) for q in HF], dy=4.1, size=6); s.a.text(362, 84, 'Minus means play. What\nholds each seat then:\nanalysis/structure/\nhot_fits.json', size=6, va='top'); S.append(s)
    more(L, M, mj, S, N, m_, turned, ht)
    with PdfPages(d + '/knee_actuator.pdf') as pdf:
        for s in S: pdf.savefig(s.f); s.f.savefig(f'{d}/sheet{s.no}.svg'); s.f.savefig(f'{d}/sheet{s.no}.png', dpi=110); plt.close(s.f)
def PI5(L): return math.pi/L.n[1] - (L.OS['d']/2 + 2.2)/L.rbo
if __name__ == '__main__':                                                  # redraw from the last build's meshes, no CAD kernel work
    import pickle, sys, types; H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H); from actuator import Layout
    d, ids, M, mj = pickle.load(open(os.environ.get('KNEE_CACHE') or H + '/../scratch/cad_mesh.pkl', 'rb')); sheets(Layout(d), [types.SimpleNamespace(id=i, group=g) for i, g in ids], M, mj, os.environ.get('KNEE_CAD_OUT') or H + '/out')
