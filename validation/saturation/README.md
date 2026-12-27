# Does our field model hold when the iron is full?

The answer is in [RESULT.md](RESULT.md): **no verdict**. On the 2004 Prius motor the model passes our rule, on the 2007 Camry motor it fails it. We keep taking 13% off our peak torque for the usual error and 17% for the worst.
[PREDICTION.md](PREDICTION.md) was committed before the measured torque was opened, and has not been changed since.

## What moves our own peak torque
One change at a time, solved at 60 A/mm² with magnets at 80 °C. At that point the fullest tooth carries 2.36 T, the yoke 2.35 T, and the torque is at 0.90 of what it would be without saturation. (`own.py`, `own.json`)

| change | peak torque |
|---|---|
| cobalt-iron from a published table (`CoFe_table`) instead of our curve from memory | -0.8% |
| the lowest published cobalt-iron curve we found (FEMM, Hiperco-50) | -2.1% |
| stacking factor 0.92 / 0.97 instead of 0.95 | -1.6% / +1.0% |
| magnet strength 2% lower / higher | -1.5% / +1.5% |
| magnets at 100 °C instead of 80 °C | -1.8% |
| air gap 0.03 mm larger / smaller | -1.5% / +1.4% |
| all of these against us, with the Hiperco-50 curve | -8.1% |
| **magnets 15% weaker** | **-12.0%** |

The last row is there for a reason. In both cars the magnets act 12% and 17% weaker than their published strength, and we have not found out why. If our magnets did the same, that alone would use up almost all of our usual 13%.

## Cobalt-iron
No silicon-steel motor can test our cobalt-iron curve, so we checked it against published numbers. It is right up to about 2.26 T and too high above that:

| field | our curve | published table |
|---|---|---|
| 8 kA/m | 2.31 T | 2.28 T |
| 20 kA/m | 2.36 T | 2.31 T |

The table is "Vanadium Permedur" from the [FEMM material library](https://raw.githubusercontent.com/crobarcro/xfemm/master/cfemm/femmcli/release/matlib.dat). It is a library, not a maker's sheet. The makers' own sheets could not be opened; VAC's numbers, seen only as quotes in search results, agree with the table within about 0.02 T.
At weak field our curve is kinder than thick strip: NASA measured 1.73 T at 500 A/m on 0.35 mm Hiperco 50, ours gives 2.03 T ([NASA/TM-2018-219872](https://ntrs.nasa.gov/api/citations/20180002561/downloads/20180002561.pdf), table 2). This hardly touches the peak.

## A fault we found in our own check
`predict.py` read a motor's torque constant from the torque at a small current, at three rotor positions. All three fell on the same phase of the cogging, so torque that has nothing to do with the current leaked in: +2 to +4.5% on most ILM motors, -13% on one maxon motor. Our errors therefore looked smaller than they are. It is repaired; old and new side by side:

| | before | repaired |
|---|---|---|
| motor constant, 21 motors: furthest off | 14% | 15% |
| torque at four times rated current, same current, eight motors: middle / worst | 16% / 20% high | 19% / 23% high |
| continuous torque, four motors: middle | 24% high | 31% high |

At the same copper heat, the question that fits our motor, it is 12.7% and 18.6%.

## Why our continuous torque reads 31% high, and what that says about our temperatures
On four maxon motors we predicted the torque they can hold for ever at a 155 °C winding, and got 31% too much. maxon prints everything needed to take that apart: its motor constant, its heat resistances, its loss when spinning free. Each row changes one thing (`heat.py`, `heat.json`; without the 5% that `predict.py` took off for good measure):

| | torque against published, middle of four | range |
|---|---|---|
| start: our copper heat, maxon's heat resistances, nothing else | +35% | +20 to +46 |
| (a) maxon's copper heat instead of ours | +30% | +18 to +31 |
| (b) our heat resistance from winding to housing instead of maxon's | +34% | +21 to +44 |
| (c) heat lost at speed added, from maxon's no-load figure | +30% | +15 to +39 |
| (d) magnets as warm as they really get | **+16%** | +3 to +26 |
| (c) and (d) together | +12% | -1 to +20 |
| everything from maxon: what is left is not ours | +7% | -3 to +9 |

**Warm magnets are the main reason.** The check forgot them. The calculation of our own temperatures does not: it has warm magnets and loss at speed in it. What stays for us is the +12% row. We already take 13% off our torque when we compute heat, which adds 32% to the heat in the copper. With that, the same four motors come out at -3% in the middle and +3% at worst.

So the usual miss makes our motor no hotter than we say. The worst of the four would make its rise 6% larger: squatting 80 °C instead of 77, running 103 °C instead of 99.

Two things matter more:
- **How the housing sheds its heat.** We assume 1.5 K/W. maxon states 1.1 for its 85 mm motor in an aluminium housing on a 210 mm square aluminium plate, and 2.4 with only its mounting flange. At 2.4 our squat would reach about 113 °C and running about 153 °C, close to the 155 °C limit. This is an assumption, not a measurement.
- **Our loss at speed is probably too high.** On the four motors we compute 2.2 to 3.5 times maxon's whole no-load figure. We guessed their slot openings and their steel, so we do not lower our own numbers for it.

## Files
| file | what it is |
|---|---|
| `ipm.py`, `run_ipm.py` | the two car motors and their solution; writes `predicted_*.json` |
| `emf_check.py`, `emf_*.json` | voltage at no load, compared before the prediction |
| `write_prediction.py` | wrote PREDICTION.md; do not run it again |
| `measured.json` | measured torque with source, page and reading error |
| `compare.py`, `comparison.json` | the rule applied, and the other steels |
| `after_opening_camry.json` | the three Camry currents solved after the data were open |
| `ilm.py`, `ilm.json` | the eight bought motors at the same current, guessed and fitted iron |
| `same_loss.py`, `same_loss.json` | the same eight at the same copper heat |
| `calibrate2.py`, `calibration2.json` | iron and magnets fitted on one motor, then tried on the rest |
| `errors_repaired.json`, `km_repaired.py` | the check on 21 motors after the repair |
| `heat.py`, `heat.json` | the four maxon motors at their continuous torque |
| `bh_published.json`, `fetch_curves.py` | steel and cobalt-iron curves with links; the four from FEMM are fetched, not copied |
| `plot.py`, `error_vs_depth.png` | the figure |
