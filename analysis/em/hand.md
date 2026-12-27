# The motor by hand

Every number here is **computed**. `hand.py` does the hand calculation (results in `hand.json`), `check_fenics.py` the finite elements.
Inputs: Br 1.40 T, mu_r 1.05, NO20 curve from `materials.py`, stacking 0.95, 24 slots, 22 poles, gap 0.4 mm, magnet 2.5 mm.

1. **Air-gap field.** Solve Laplace's equation in the magnet and gap rings between two smooth, infinitely permeable iron
   cylinders, for the first space harmonic of the real magnetisation pattern (the Zhu and Howe slotless method; derived here, no
   formula copied). Inrunner, parallel magnets: B1 = 1.328 T at the bore.
2. **Carter.** gamma = (4/pi)(x atan x - ln sqrt(1+x^2)), x = bo/(2 g'), g' = g + hm/mu_r = 2.78 mm. The narrow 1.5 mm openings
   give kc = 1.019. The magnetic gap is mostly magnet, so slots hardly matter.
3. **Winding factor.** Four coils of a 60 degree belt, 15 degrees apart: sin 30/(4 sin 7.5) = 0.958. Coil pitch sin(11 x 7.5 deg) = 0.991.
   Product kw = 0.9495.
4. **Flux linkage** per turn, 8 coils in series: 2 B1 Rs/p x kw x 8 = 0.0477 Wb/m.
5. **Torque** at 300 peak ampere-turns: 1.5 p lambda I = 1.5 x 11 x 0.0477 x 300 = 236 N·m/m.
6. **Saturation.** One loop per pole: gap and magnet, tooth, half a pole pitch of each yoke, with H from the B-H curve. Flux falls by 4 to 24%.

| machine | flux, ideal iron: hand / FE | flux, real iron: hand / FE | gap | torque at 300 A-t: hand / FE | gap |
|---|---|---|---|---|---|
| inrunner parallel | .0477 / .0478 | .0457 / .0436 | +4.8% | 226.2 / 206.3 | +9.7% |
| inrunner halbach | .0531 / .0532 | .0493 / .0463 | +6.5% | 244.2 / 221.1 | +10.4% |
| outrunner parallel | .0651 / .0653 | .0527 / .0500 | +5.5% | 261.1 / 243.2 | +7.3% |
| outrunner halbach | .0706 / .0708 | .0536 / .0532 | +0.8% | 265.3 / 259.0 | +2.4% |

**Why the gaps.** With ideal iron (`hand_linear_fe.py`, one rotor position) hand and finite elements agree within 0.4%. So field, Carter and
winding factor are right, and the whole no-load gap is saturation, which one loop per pole treats crudely: it has no saturated
tooth tips and no local leakage. The hand torque also uses the no-load flux; under 300 A-t the finite elements show the d-axis flux
falling another 1.5 to 4.5% (armature flux saturates the same teeth). Together they make the one gap above 10%.
The ideal-iron answer alone would be up to 35% too high in torque. Do not size this motor without the B-H curve.
