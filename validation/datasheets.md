# Published motor data for testing the magnetic solver

Built by `build_datasheets.py`; every value with its source is in `datasheets.json`. – means the maker does not publish it.

| motor | stator OD × length mm | pole pairs | Kt mN·m/A peak | R line-line Ω | L line-line mH | Km N·m/√W | continuous N·m | peak N·m (definition below) | cogging mN·m | rotor J kg·cm² | mass g |
|---|---|---|---|---|---|---|---|---|---|---|---|
| ILM50x08 | 50 × 16.4 | 10 | 58 | 0.54 | 0.49 | 0.091 | 0.3 | 0.96 | – | 0.054 | 87 |
| ILM50x14 | 50 × 22.6 | 10 | 103 | 0.77 | 0.85 | 0.136 | 0.54 | 1.75 | – | 0.09 | 135 |
| ILM70x10 | 69 × 22.7 | 10 | 109 | 0.47 | 0.91 | 0.184 | 0.66 | 2.13 | – | 0.196 | 220 |
| ILM70x18 | 69 × 30.5 | 10 | 187 | 0.66 | 1.46 | 0.266 | 1.25 | 4.05 | – | 0.321 | 330 |
| ILM85x04 | 85 × 17.7 | 10 | 43 | 0.14 | 0.2 | 0.133 | 0.3 | 0.99 | – | 0.276 | 210 |
| ILM85x13 | 85 × 26.9 | 10 | 134 | 0.22 | 0.56 | 0.33 | 1.44 | 4.66 | – | 0.61 | 400 |
| ILM85x23 | 85 × 36.9 | 10 | 229 | 0.3 | 0.93 | 0.48 | 2.57 | 8.31 | – | 0.98 | 620 |
| ILM85x26 | 85 × 40.3 | 10 | 253 | 0.32 | 1.04 | 0.52 | 2.9 | 9.37 | – | 1.06 | 670 |
| ILM115x25 | 115 × 38.7 | 15 | 281 | 0.14 | 0.6 | 0.87 | 3.9 | 12.7 | – | 3.93 | 1070 |
| ILM-E50x08 | 50 × 16.25 | 10 | 62 | 0.604 | 0.477 | 0.092 | 0.32 | 1.03 | – | 0.056 | 76 |
| ILM-E50x14 | 50 × 22.25 | 10 | 105 | 0.841 | 0.802 | 0.13 | 0.53 | 1.72 | – | 0.093 | 134.75 |
| ILM-E70x10 | 69 × 21.7 | 10 | 112 | 0.498 | 0.886 | 0.182 | 0.62 | 2.01 | – | 0.232 | 162.2 |
| ILM-E70x18 | 69 × 29.7 | 10 | 198 | 0.713 | 1.45 | 0.271 | 1.2 | 3.92 | – | 0.327 | 292 |
| ILM-E85x13 | 85 × 25.7 | 10 | 141 | 0.228 | 0.566 | 0.342 | 1.37 | 4.43 | – | 0.621 | 356 |
| ILM-E85x23 | 85 × 35.7 | 10 | 247 | 0.322 | 0.938 | 0.503 | 2.58 | 8.31 | – | 1.08 | 629.8 |
| ILM-E85x26 | 85 × 38.7 | 10 | 271 | 0.351 | 1.04 | 0.528 | 2.84 | 9.2 | – | 1.29 | 712 |
| ILM-E85x30 | 85 × 42.7 | 10 | 309 | 0.389 | 1.19 | 0.571 | 3.3 | 10.6 | – | 1.48 | 822 |
| EC frameless DT 85 M | 85 × 33 | 10 | 122.3 (computed) | 0.16 | 0.367 | 0.353 | 2.19 | 5.37 | 40 | 0.65 | 517 |
| EC frameless DT 85 L | 85 × 43 | 10 | 215.5 (computed) | 0.218 | 0.586 | 0.533 | 3.59 | 9.63 | 61 | 1.03 | 765 |
| EC frameless DT 65 S | 65 × 25 | 10 | 90.32 (computed) | 0.332 | 0.458 | 0.181 | 0.978 | 2.63 | 16 | 0.17 | 219 |
| EC frameless DT 50 M | 50 × 27 | 10 | 94.37 (computed) | 0.748 | 0.571 | 0.126 | 0.6 | 2.12 | 4.6 | 0.0988 | 156 |

## What the words mean

- **TQ Kt is per ampere of sine amplitude, not rms.** The extended sheets say 'phase current amplitude'. It also closes: copper loss = 3/2·I²·R_phase = 0.75·I²·R_line-line, Km = Kt/√(0.75·R_line-line), and no-load speed = 48 V over √3·(Kt/1.5). With rms current the loss would be twice the published value. For Kt per rms ampere multiply by √2.
- **maxon prints two sets.** The catalogue Kt is for block commutation with DC current. The installation manual gives Km for sine drive. They agree through Kt_block = 1.103·Kt_peak. Compare a sine FE solve with the computed peak value in the table, not with the catalogue 134 or 238.
- **Peak torque is a saturation mark.** TQ: 20% below the straight line. maxon: 30% below. Neither is a time or temperature limit. maxon also gives a 1 s peak, about 1.1 to 1.8 times higher.
- **Continuous torque**: TQ states no thermal condition, so it cannot test a thermal model. maxon states K/W, so it can.
- **Resistance**: TQ is at 20 °C. The maxon catalogue page does not print a temperature.

## Ratio of recomputed to published (1.000 is perfect)

| motor | copper loss | Km (maxon: Kt block) | no-load speed |
|---|---|---|---|
| ILM50x08 | 1.003 | 1.002 | 1.02 |
| ILM50x14 | 1.014 | 0.997 | 1.001 |
| ILM70x10 | 1.001 | 0.998 | 0.998 |
| ILM70x18 | 1.001 | 0.999 | 1.006 |
| ILM85x04 | 1.008 | 0.998 | 1.005 |
| ILM85x13 | 0.997 | 1 | 1.008 |
| ILM85x23 | 1.001 | 1.006 | 1.003 |
| ILM85x26 | 1.001 | 0.993 | 1.006 |
| ILM115x25 | 0.985 | 0.997 | 1.009 |
| ILM-E50x08 | 1 | 1.001 | 0.997 |
| ILM-E50x14 | 1 | 1.017 | 1.003 |
| ILM-E70x10 | 1 | 1.007 | 0.996 |
| ILM-E70x18 | 0.998 | 0.999 | 1.006 |
| ILM-E85x13 | 0.999 | 0.997 | 1.002 |
| ILM-E85x23 | 0.997 | 0.999 | 1.001 |
| ILM-E85x26 | 0.999 | 1 | 1.001 |
| ILM-E85x30 | 1.004 | 1.002 | 0.999 |
| EC frameless DT 85 M | – | 1.006 | – |
| EC frameless DT 85 L | – | 0.999 | – |
| EC frameless DT 65 S | – | 0.999 | – |
| EC frameless DT 50 M | – | 0.991 | – |

ILM85x04 is checked against 9183 rpm from its extended sheet; the short sheet prints the 7900 rpm mechanical limit instead.

## Internals: what is known

- **Best test pieces: maxon DT 85 M, DT 85 L and DT 65 S.** maxon's own STEP files show the magnets (separate solids in the DT 85s, fused to the rotor in the DT 65 S). DT 85: 20 flat-backed magnets 7.8 mm wide, 2.275 mm thick at the crown, 14.0 mm (M) or 24.0 mm (L) long, on a 2.5 mm steel ring, in a 57.43 mm bore: 0.36 mm mechanical gap. DT 65 S: 5.9 × 2.375 × 11 mm, 0.22 mm gap. Cogging is published for all of them. The M and L share a cross-section, so their difference removes most end effects.
- **ILM85x26**: rotor 60.56 mm, bore 61.6 mm, gap 0.52 mm are dimensioned on the drawing. Magnet 7.7 ± 0.2 mm wide and 2.8 ± 0.4 mm thick are measured from the rotor side view. **ILM50x14**: 35.8 / 36.3 mm, gap 0.25 mm; magnets unknown.
- **18 slots** for ILM85 and ILM-E, counted in photos (seams 20 to 21° apart). For maxon 18 is the best fit to a photo; 21 is not ruled out by the photo alone. Slot openings are wide: about 0.3 of the slot pitch at the bore.
- **Not published by anyone here**: turns, wire, magnet grade, lamination grade, tooth body width, back-iron thickness, stack length. These are free inputs, so agreement on Kt after choosing turns proves little. Turns cancel in Km, in the T/I saturation shape, in L/Kt² and in cogging: test on those.
- Eight ILM saturation curves are digitised in `tq_ilm_torque_current_digitised.json` (±1% of full scale).

## Not obtained

- **Kollmorgen TBM2G/KBM/RBE**: the maker’s site turned away our program and the Internet Archive was offline. No values are given here.
- TQ drawings other than 50x14 and 85x26: the maker’s site stopped answering part-way through.
- An open motor with full geometry and bench data: not found in what could be opened. MDPI and MIT DSpace hold candidates we could not open: doi 10.3390/engproc2026133027, 10.3390/biomimetics11060412, and Katz's 2018 MIT thesis.
