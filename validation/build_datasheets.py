#!/usr/bin/env python3
"""Writes datasheets.json and datasheets.md from the values transcribed below.
Every transcribed number is `published` unless it sits in a `measured` group. SI units in the JSON."""
import json, math, pathlib
H = pathlib.Path(__file__).parent
TQ = "https://www.tq-group.com/filedownloads/files/products/robodrive/"
ILM = TQ + "data-sheets/en/DRVA_DB_Servo-Kits_ILM_EN_Rev0414_Web.pdf"
ILME = TQ + "data-sheets/en/DRVA_DB_Servo-Kits_ILM-E_EN_Rev0107_Web.pdf"
EXT = TQ + "extended_data-sheets/DRVA_DB-ILM-Kits_ILM%s_Rev201.pdf"
DRW = TQ + "drawing/drawing_ilm%s_rev.0101.pdf"
MX = "https://www.maxongroup.com/medias/sys_master/root/"
MXM = MX + "9388899303454/ec-frameless-dt-en-03-2025.pdf"
MXB = MX + "9451256479774/Brochure-EC-frameless-DT-06-25-EN.pdf"
ti = json.load(open(H / "tq_ilm_torque_current_digitised.json"))
r6 = lambda x: None if x is None else float(f"{x:.6g}")
mm = lambda x: None if x is None else r6(x * 1e-3)
out = []

def tq(series, name, src, D, g, G, L, l, d, m, p, J, P, Tr, Tp, rpm, Ir, Pcu, kt, km, R, Lh, n0):
    key = name.split("ILM")[-1].replace("-E", "")
    e = series == "ILM-E"
    rec = dict(id=name, maker="TQ-RoboDrive", series=series, kind="published", topology="inner rotor, surface magnets, segmented stator",
      dimensions=dict(kind="published", src=src + " p4", stator_od_m=mm(D), winding_head_od_m=mm(g), pcb_od_m=mm(G),
         total_length_m=mm(L), rotor_length_m=mm(l), rotor_bore_m=mm(d), rotor_od_m=None, stator_bore_m=None,
         mechanical_gap_m=None, lamination_stack_m=None,
         note="Stack length is not published. The name suffix (e.g. x26) is close to it but TQ does not say so."),
      layout=dict(kind="published", src=src + " p2", pole_pairs=p, slots=None, turns_per_coil=None, magnet_grade=None),
      electrical_star_serial=dict(kind="published", src=src + " p3", kt_Nm_per_A_peak_phase=r6(kt*1e-3),
         kt_definition="torque / line-current amplitude (peak of sine), star, 20 C, at rated current",
         R_line_line_ohm_20C=r6(R*1e-3), L_line_line_H=r6(Lh*1e-6), motor_constant_Nm_per_sqrtW_20C=km,
         rated_current_A_peak=Ir, copper_loss_at_rated_W_20C=Pcu, rated_voltage_V=48, no_load_speed_rpm_at_48V=n0,
         no_load_speed_note="7900 is the mechanical limit; the extended sheet gives the electrical value, 9183" if key == "85x04" else "TQ: 'theoretical'"),
      torque=dict(kind="published", src=src + " p2", continuous_Nm=Tr, continuous_condition="not stated beyond 'thermal behavior strongly dependent on installation'; stator -40..125 C",
         peak_Nm=Tp, peak_definition="torque at which T(i) falls 20% below the linear line (a saturation limit, not a thermal or a time limit)", rated_power_W=P, max_mech_speed_rpm=rpm),
      cogging_torque_Nm=None, no_load_loss=None,
      mass=dict(kind="published", src=src + " p2", kit_kg=r6(m*1e-3), stator_kg=None, rotor_kg=None),
      rotor_inertia_kgm2=dict(value=r6(J*1e-4), kind="published", src=src + " p2"))
    if key in ti and not e:
        rec["torque_current_curve"] = dict(kind="measured", src=EXT % key + " p3 (T/I diagram, star-serial, 22 C)",
          method="orange-pixel centroid scaled on the plot's own dashed reference lines", error="+-1% of full scale in torque (+-1 px), +-1% in current",
          i_A_peak=[q[0] for q in ti[key]["pts"]], T_Nm=[q[1] for q in ti[key]["pts"]], peak_current_A_peak=ti[key]["imax"])
    if p == 10:
        f, er, w = ((0.675, .03, "ILM85 photo, " + ILM + " p2 image") if not e else (0.735, .03, "ILM-E photo (size not legible), " + ILME + " p2 image"))
        rec["internals_from_photo"] = dict(kind="measured", src=w, slots=18, slots_error="0: stator segment seams sit %s deg apart in the photo (perspective), 20 deg is 18 slots" % ("20.3" if e else "20.8"),
          slots_applies="counted on one size only; assumed the same for the other 10-pole-pair sizes",
          tooth_face_over_slot_pitch_at_bore=f, tooth_face_error=er, winding="one coil per tooth (concentrated)",
          magnets="20 separate blocks, shallow rounded top, visible gaps, glued on a thin steel ring")
    # hardware drawings
    if name == "ILM85x26":
        rec["dimensions"].update(rotor_od_m=0.06056, rotor_od_tol_m=0.00012, stator_bore_m=0.0616, stator_bore_tol_m=[0.00005, -0.0001],
          mechanical_gap_m=0.00052, stator_shoulder_length_m=0.0270, drawing_src=DRW % key + " p1",
          bore_note="61.6 is the bore of the moulded stator. In the photo the tooth steel looks flush with the moulding, so magnetic gap ~ mechanical gap; TQ does not state it.",
          shoulder_note="35.5 - 8.5 mm on the drawing: length of the 85 mm cylinder. Upper bound for the lamination stack.")
        rec["internals_from_drawing"] = dict(kind="measured", src=DRW % key + " p1, rotor side view, 1500 dpi",
          method="magnet edges in side view at x = h sin(18k) +- w/2 cos(18k)", magnet_width_m=0.0077, magnet_width_error_m=0.0002,
          magnet_foot_radius_m=0.0275, magnet_foot_radius_error_m=0.0003, magnet_thickness_m=0.0028, magnet_thickness_error_m=0.0004,
          rotor_ring_thickness_m=0.0015, rotor_ring_thickness_error_m=0.0004,
          edge_x_mm=[3.89, 4.81, 5.78, 13.01, 14.64, 20.62, 22.11, 26.49, 27.45, 29.86], drawing_scale_check="overall width reads 59.7 mm at outer magnet corners; crown 60.56 mm is dimensioned")
    if name == "ILM50x14":
        rec["dimensions"].update(rotor_od_m=0.0358, rotor_od_tol_m=0.00012, stator_bore_m=0.0363, stator_bore_tol_m=[0.00005, -0.0001],
          mechanical_gap_m=0.00025, stator_shoulder_length_m=0.0148, drawing_src=DRW % key + " p1", shoulder_note="19.8 - 5 mm on the drawing; upper bound for the stack")
    out.append(rec)

#        name        D  g    G     L     l     d  m    p  J      P   Tr   Tp    rpm    Ir    Pcu   kt  km    R    L    n0
for a in [("ILM50x08",50,47.6,48.2,16.4,9.9,30,87,10,.054,209,.30,.96,12000,5.1,10.5,58,.091,540,490,6710),
 ("ILM50x14",50,47.6,48.2,22.6,16.1,30,135,10,.09,219,.54,1.75,12000,5.3,16,103,.136,770,850,3849),
 ("ILM70x10",69,66,67.4,22.7,12.7,42,220,10,.196,250,.66,2.13,10000,6.1,13.1,109,.184,470,910,3650),
 ("ILM70x18",69,66,67.4,30.5,20.7,42,330,10,.321,277,1.25,4.05,10000,6.7,22.2,187,.266,660,1460,2110),
 ("ILM85x04",85,81,83.4,17.7,7.1,52,210,10,.276,284,.30,.99,7900,7.2,5.4,43,.133,140,200,7900),
 ("ILM85x13",85,81,83.4,26.9,15.7,52,400,10,.61,443,1.44,4.66,7900,10.8,19.3,134,.33,220,560,2938),
 ("ILM85x23",85,81,83.4,36.9,25.1,52,620,10,.98,465,2.57,8.31,7900,11.3,28.7,229,.48,300,930,1728),
 ("ILM85x26",85,81,83.4,40.3,27.2,52,670,10,1.06,470,2.9,9.37,7900,11.5,31.7,253,.52,320,1040,1560),
 ("ILM115x25",115,110,112.4,38.7,27.1,74,1070,15,3.93,570,3.9,12.7,2800,14,20.9,281,.87,140,600,1400)]: tq("ILM", a[0], ILM, *a[1:])
for a in [("ILM-E50x08",50,48,48.2,16.25,10.2,30,76,10,.056,215,.32,1.03,12000,5.19,12.2,62,.092,604,477,6422),
 ("ILM-E50x14",50,48,48.2,22.25,16.2,30,134.75,10,.093,209,.53,1.72,12000,5.1,16.4,105,.13,841,802,3768),
 ("ILM-E70x10",69,67.2,67.4,21.7,12.2,42,162.2,10,.232,231,.62,2.01,10000,5.62,11.8,112,.182,498,886,3560),
 ("ILM-E70x18",69,67.2,67.4,29.7,20.8,42,292,10,.327,251,1.2,3.92,10000,6.14,20.2,198,.271,713,1454,1992),
 ("ILM-E85x13",85,82.8,83.4,25.7,15.8,52,356,10,.621,404,1.37,4.43,7900,9.79,16.4,141,.342,228,566,2810),
 ("ILM-E85x23",85,82.8,83.4,35.7,25.2,52,629.8,10,1.08,433,2.58,8.31,7900,10.5,26.7,247,.503,322,938,1606),
 ("ILM-E85x26",85,82.8,83.4,38.7,27.2,52,712,10,1.286,436,2.84,9.2,7900,10.6,29.6,271,.528,351,1042,1464),
 ("ILM-E85x30",85,82.8,83.4,42.7,31.2,52,822,10,1.48,444,3.3,10.6,7900,10.8,33.9,309,.571,389,1191,1286)]: tq("ILM-E", a[0], ILME, *a[1:])

def mx(name, pn, page, step, stepf, lamD, L, kt, R, Lh, n0, i0, Tn, In, Rth2, Rth1, tw, tm_, J, eff, km, Tfoc, Ifoc, Ths, T30, I30, T1, I1, cog, mint, mrot, mst, geo, bore=None):
    cat = MX + page
    out.append(dict(id="EC frameless DT " + name, maker="maxon", part_number=pn, kind="published", topology="inner rotor, surface magnets, potted segmented stator",
      dimensions=dict(kind="published", src=MXM + " p9-10", stator_od_m=mm(lamD), stator_od_note="lamination diameter; the potted unit is larger", total_length_m=mm(L), lamination_stack_m=None, rotor_bore_m=mm(bore)),
      internals_from_cad=dict(kind="measured", src=MX + step + " (" + stepf + ")", method="face radii and plane distances read from maxon's STEP model; the maker's own CAD, which may be simplified", error_m=0.00005, **geo),
      layout=dict(kind="published", src=cat, pole_pairs=10, slots=None, turns_per_coil=None, magnet_grade=None),
      internals_from_photo=dict(kind="measured", src=MXB + " p2 photo (size not named)", slots=18, slots_error="ellipse fit of 7 visible teeth: rms 4.3 px at 18, 5.0 at 21, 8.5 at 24. 18 is likely, 21 not excluded by the photo alone",
        tooth_face_over_slot_pitch_at_bore=0.68, tooth_face_error=0.02, tooth_tip="flat, not concentric: the potting bore leaves crescents at the tooth ends", winding="'single tooth winding' (maxon)"),
      electrical_catalogue=dict(kind="published", src=cat, kt_Nm_per_A=r6(kt*1e-3), kt_definition="block (six-step) commutation, DC current; NOT per sine amplitude", R_line_line_ohm=R, R_temperature_C=None, L_line_line_H=r6(Lh*1e-3),
        nominal_voltage_V=48, no_load_speed_rpm=n0, no_load_current_A=r6(i0*1e-3), no_load_input_W=r6(48*i0*1e-3), no_load_input_note="computed V x I0: iron, magnet, friction and copper together", max_efficiency=eff),
      electrical_foc=dict(kind="published", src=MXM + " p9-10", motor_constant_Nm_per_sqrtW=r6(km*1e-3), nominal_torque_Nm=Tfoc, nominal_current_A_peak=Ifoc, current_note="amplitude: shown by the reconciliation below, not stated by maxon"),
      torque=dict(kind="published", src=cat + " ; " + MXM, continuous_Nm=Tn, continuous_current_A=In, continuous_condition=f"block commutation, winding 155 C max, housing-ambient {Rth2} K/W (aluminium housing on aluminium plate)", continuous_FOC_with_heat_sink_Nm=Ths,
        peak_30pct_linearity_Nm=T30, peak_30pct_current_A=I30, peak_1s_Nm=T1, peak_1s_current_A=I1),
      thermal=dict(kind="published", src=cat, Rth_winding_housing_K_per_W=Rth1, Rth_housing_ambient_K_per_W=Rth2, tau_winding_s=tw, tau_motor_s=tm_, max_winding_C=155),
      cogging_torque_Nm=dict(value=r6(cog*1e-3), kind="published", src=MXB + " p4", note="'typical', peak or peak-to-peak not stated; 'depends on the assembly'"),
      mass=dict(kind="published", src=MXM + " p9-10", for_integration_kg=r6(mint*1e-3), rotor_kg=r6(mrot*1e-3), stator_kg=r6(mst*1e-3), stator_note="'other' stator mass: no flange, no cables"),
      rotor_inertia_kgm2=dict(value=r6(J*1e-7), kind="published", src=cat)))
g85 = dict(magnets=20, magnet_width_m=.0078, magnet_back_flat_radius_m=.02608, magnet_top_radius_m=.028315, magnet_crown_radius_m=.028355, magnet_thickness_centre_m=.002275, rotor_ring_across_flats_radius_m=.026015, rotor_ring_inner_radius_m=.0235, stator_bore_radius_m=.028715, mechanical_gap_m=.00036)
mx("85 M","740953","9569224228894/Catalog-Page-EC-Frameless-DT-85-M-2026-EN.pdf","9060597268510/STEP-740953.zip","STEP_740953.stp",85,33,134,.16,.367,3410,283,2.19,14.3,1.1,.3,21,810,650,.939,353,1.8,15.3,2.11,5.37,57.4,9.58,180,40,517,98,421,dict(g85,magnet_length_m=.01402),47)
mx("85 L","759875","9569224458270/Catalog-Page-EC-Frameless-DT-85-L-2026-EN.pdf","9060597563422/STEP-759875.zip","STEP_759875.stp",85,43,238,.218,.586,1920,204,3.59,13.4,1.0,.205,20,760,1030,.939,533,2.98,14.1,3.42,9.63,57.8,17.2,180,61,765,153,614,dict(g85,magnet_length_m=.0240),47)
mx("65 S","783327","9569223770142/Catalog-Page-EC-Frameless-DT-65-S-2026-EN.pdf","9235151978526/783327-02-2024.zip","783327_9112534_DT65S.stp",65,25,99.7,.332,.458,4570,204,.978,8.48,1.6,.379,12.1,1330,170,.926,181,.734,8.32,.91,2.63,37.8,3.53,82.9,16,219,44,175,
   dict(magnets=20,magnet_width_m=.0059,magnet_back_flat_radius_m=.019275,magnet_crown_radius_m=.02165,magnet_thickness_centre_m=.002375,magnet_length_m=.011,rotor_ring_inner_radius_m=.01775,stator_bore_radius_m=.02187,mechanical_gap_m=.00022),35.5)
mx("50 M","758031","9569223311390/Catalog-Page-EC-Frameless-DT-50-M-758031-2026-EN.pdf","8965339807774/STEP-758031-V2.zip","STEP_758031.stp",50,27,105,.748,.571,4330,109,.6,5.16,2.8,.412,7.11,678,98.8,.919,126,.458,4.9,.55,2.12,28.8,2.41,40,4.6,156,40,116,
   dict(magnets=None,magnet_width_m=None,magnet_crown_radius_m=.017275,magnet_thickness_centre_m=None,rotor_ring_inner_radius_m=.014,magnet_length_m=.0153,stator_bore_radius_m=.0177,mechanical_gap_m=.000425,note="rotor is a plain cylinder in this CAD: treat its OD as an envelope"),28)

# geared-motor paper: measured Kt, partial geometry only
AX = "https://arxiv.org/abs/2609.22795"
out.append(dict(id="18S20P QDD prototype (Huang 2026)", maker="academic", kind="published", src=AX + " Table III",
  layout=dict(kind="published", src=AX, pole_pairs=10, slots=18), dimensions=dict(kind="published", src=AX, note="final geometry not given, only search ranges in Table I. Not usable as an FE test", stator_od_m=None),
  electrical=dict(kind="published", src=AX + " Table III (bench)", kt_Nm_per_A_line_peak_measured=.04453, kt_model=.0478, ke_V_line_line_peak_per_rad_s_measured=.06391, ke_model=.05618, no_load_speed_rad_s_measured=790, no_load_speed_model=898.7),
  mass=dict(kind="published", src=AX, actuator_kg=.729), cogging_torque_Nm=None))

chk = []
for r in out:
    if "electrical_star_serial" in r:
        e = r["electrical_star_serial"]; I, R = e["rated_current_A_peak"], e["R_line_line_ohm_20C"]; T = r["torque"]["continuous_Nm"]
        P = .75*I*I*R; ke = 1/(math.sqrt(3)/1.5*e["kt_Nm_per_A_peak_phase"])*48*30/math.pi
        n0 = 9183 if r["id"]=="ILM85x04" else e["no_load_speed_rpm_at_48V"]
        c = dict(kind="computed", copper_loss_0p75_Ipk2_RLL_W=round(P,2), over_published=round(P/e["copper_loss_at_rated_W_20C"],3), km_from_kt_R=r6(e["kt_Nm_per_A_peak_phase"]/math.sqrt(.75*R)),
                 km_over_published=round(e["kt_Nm_per_A_peak_phase"]/math.sqrt(.75*R)/e["motor_constant_Nm_per_sqrtW_20C"],3), no_load_rpm_from_kt=round(ke), n0_over_published=round(ke/n0,3))
        r["consistency"] = c; chk.append((r["id"], c["over_published"], c["km_over_published"], c["n0_over_published"]))
    elif "electrical_foc" in r:
        k = r["electrical_foc"]["motor_constant_Nm_per_sqrtW"]*math.sqrt(.75*r["electrical_catalogue"]["R_line_line_ohm"])
        r["electrical_foc"].update(kt_Nm_per_A_peak_phase_computed=r6(k)); b = k*2*math.sqrt(3)/math.pi
        r["consistency"] = dict(kind="computed", kt_block_from_foc_km=r6(b), over_published=round(b/r["electrical_catalogue"]["kt_Nm_per_A"],3), relation="kt_block = (2*sqrt(3)/pi) * kt_peak = 1.103 * kt_peak")
        chk.append((r["id"], None, r["consistency"]["over_published"], None))
json.dump(out, open(H/"datasheets.json","w"), indent=1, ensure_ascii=False)

f = lambda x, s="%g": "–" if x is None else s % x
L = ["# Published motor data for testing the magnetic solver", "", "Built by `build_datasheets.py`; every value with its source is in `datasheets.json`. – means the maker does not publish it.", "",
 "| motor | stator OD × length mm | pole pairs | Kt mN·m/A peak | R line-line Ω | L line-line mH | Km N·m/√W | continuous N·m | peak N·m (definition below) | cogging mN·m | rotor J kg·cm² | mass g |", "|---|---|---|---|---|---|---|---|---|---|---|---|"]
for r in out:
    if r["maker"]=="academic": continue
    d=r["dimensions"]; t=r["torque"]
    if "electrical_star_serial" in r:
        e=r["electrical_star_serial"]; k,R_,Lh,km,pk,cg,m=e["kt_Nm_per_A_peak_phase"],e["R_line_line_ohm_20C"],e["L_line_line_H"],e["motor_constant_Nm_per_sqrtW_20C"],t["peak_Nm"],None,r["mass"]["kit_kg"]
    else:
        e=r["electrical_catalogue"]; k,R_,Lh,km,pk,cg,m=r["electrical_foc"]["kt_Nm_per_A_peak_phase_computed"],e["R_line_line_ohm"],e["L_line_line_H"],r["electrical_foc"]["motor_constant_Nm_per_sqrtW"],t["peak_30pct_linearity_Nm"],r["cogging_torque_Nm"]["value"]*1e3,r["mass"]["for_integration_kg"]
    L.append(f'| {r["id"]} | {d["stator_od_m"]*1e3:g} × {d["total_length_m"]*1e3:g} | {r["layout"]["pole_pairs"]} | {k*1e3:.4g}{"" if "electrical_star_serial" in r else " (computed)"} | {R_:g} | {Lh*1e3:.3g} | {km:g} | {t["continuous_Nm"]:g} | {pk:g} | {f(cg)} | {r["rotor_inertia_kgm2"]["value"]*1e4:.3g} | {m*1e3:g} |')
L += ["", "## What the words mean", "",
"- **TQ Kt is per ampere of sine amplitude, not rms.** The extended sheets say 'phase current amplitude'. It also closes: copper loss = 3/2·I²·R_phase = 0.75·I²·R_line-line, Km = Kt/√(0.75·R_line-line), and no-load speed = 48 V over √3·(Kt/1.5). With rms current the loss would be twice the published value. For Kt per rms ampere multiply by √2.",
"- **maxon prints two sets.** The catalogue Kt is for block commutation with DC current. The installation manual gives Km for sine drive. They agree through Kt_block = 1.103·Kt_peak. Compare a sine FE solve with the computed peak value in the table, not with the catalogue 134 or 238.",
"- **Peak torque is a saturation mark.** TQ: 20% below the straight line. maxon: 30% below. Neither is a time or temperature limit. maxon also gives a 1 s peak, about 1.1 to 1.8 times higher.",
"- **Continuous torque**: TQ states no thermal condition, so it cannot test a thermal model. maxon states K/W, so it can.",
"- **Resistance**: TQ is at 20 °C. The maxon catalogue page does not print a temperature.", "",
"## Ratio of recomputed to published (1.000 is perfect)", "", "| motor | copper loss | Km (maxon: Kt block) | no-load speed |", "|---|---|---|---|"] + [f"| {a} | {f(b)} | {f(c)} | {f(d)} |" for a,b,c,d in chk] + ["",
"ILM85x04 is checked against 9183 rpm from its extended sheet; the short sheet prints the 7900 rpm mechanical limit instead.", "",
"## Internals: what is known", "",
"- **Best test pieces: maxon DT 85 M, DT 85 L and DT 65 S.** maxon's own STEP files show the magnets (separate solids in the DT 85s, fused to the rotor in the DT 65 S). DT 85: 20 flat-backed magnets 7.8 mm wide, 2.275 mm thick at the crown, 14.0 mm (M) or 24.0 mm (L) long, on a 2.5 mm steel ring, in a 57.43 mm bore: 0.36 mm mechanical gap. DT 65 S: 5.9 × 2.375 × 11 mm, 0.22 mm gap. Cogging is published for all of them. The M and L share a cross-section, so their difference removes most end effects.",
"- **ILM85x26**: rotor 60.56 mm, bore 61.6 mm, gap 0.52 mm are dimensioned on the drawing. Magnet 7.7 ± 0.2 mm wide and 2.8 ± 0.4 mm thick are measured from the rotor side view. **ILM50x14**: 35.8 / 36.3 mm, gap 0.25 mm; magnets unknown.",
"- **18 slots** for ILM85 and ILM-E, counted in photos (seams 20 to 21° apart). For maxon 18 is the best fit to a photo; 21 is not ruled out by the photo alone. Slot openings are wide: about 0.3 of the slot pitch at the bore.",
"- **Not published by anyone here**: turns, wire, magnet grade, lamination grade, tooth body width, back-iron thickness, stack length. These are free inputs, so agreement on Kt after choosing turns proves little. Turns cancel in Km, in the T/I saturation shape, in L/Kt² and in cogging: test on those.",
"- Eight ILM saturation curves are digitised in `tq_ilm_torque_current_digitised.json` (±1% of full scale).", "",
"## Not obtained", "", "- **Kollmorgen TBM2G/KBM/RBE**: the maker’s site turned away our program and the Internet Archive was offline. No values are given here.",
"- TQ drawings other than 50x14 and 85x26: the maker’s site stopped answering part-way through.",
"- An open motor with full geometry and bench data: not found in what could be opened. MDPI and MIT DSpace hold candidates we could not open: doi 10.3390/engproc2026133027, 10.3390/biomimetics11060412, and Katz's 2018 MIT thesis."]
(H/"datasheets.md").write_text("\n".join(L)+"\n")
