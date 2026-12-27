# Actuators to compare against

Built by `build_benchmarks.py`. N·m/kg is computed from the published torque and mass. *snippet* means we could not open the maker's page and the number came from a search extract: check it before quoting.

## The 131 N·m/kg claim

**It is one builder's own claim.** It comes from a public post on X (2026) about a self-built knee actuator: 140 N·m peak in 80 × 67 mm. At 131 N·m/kg that implies about 1.07 kg. We have not opened the post and do not know what the mass includes, how long the peak lasts or how it was measured. Our search of arXiv, OpenAlex (1185 abstracts) and the web found no paper with that figure.

**The published rival is NSK's medium rotary: 80 × 79 mm, 110 N·m, at most 1.0 kg, about 110 N·m/kg.** NSK brochures give 0.9 kg, which would make it 122.

## Table

| actuator | peak N·m | continuous N·m | mass kg | Ø × L mm | ratio, gear | peak N·m/kg | what 'peak' means | basis |
|---|---|---|---|---|---|---|---|---|
| [HEJ 90-48-140](https://global.maxongroup.com/hubfs/Datasheet_HEJ_90_48_140_rev2.3.pdf) (maxon) | 140 | 75 | 1.987 | 108 × 90 | – not stated | 70.5 | actively controlled and repetitive, about 4-5 s before temperature protection | read |
| [Rotary actuator, medium](https://www.nsk.com/tools-resources/research-and-development/technical-review/2026/actuators-for-robots/) (NSK) | 110 | – | 1 | 80 × 79 | – precision reducer from Harmonic Drive Systems | 110 | 'repeatable peak torque'; duration not given | snippet |
| [R90 (X2-N robot)](https://arxiv.org/abs/2604.21541) (academic) | 120 | – | 0.99 | – × – | 16 planetary | 121.2 | not stated | read |
| [Berkeley Humanoid 8518](https://arxiv.org/abs/2407.21781) (UC Berkeley) | 62.6 | 26.1 | 0.856 | 104 × 55 | 9 planetary | 73.1 | not stated | read |
| [Berkeley Humanoid 10413](https://arxiv.org/abs/2407.21781) (UC Berkeley) | 81.1 | 34.2 | 1.011 | 123 × 50 | 9 planetary | 80.2 | not stated | read |
| [Mini Cheetah actuator](https://arxiv.org/abs/2202.12395) (MIT) | 17 | 6.9 | 0.48 | 96 × 40 | 6 planetary | 35.4 | duration not provided | read |
| [3D-printed 15:1](https://arxiv.org/abs/2202.12395) (U. Michigan (Urs 2022)) | 38.2 | 8.8 | 0.536 | 90 × 90 | 15.04 Wolfrom (compound planetary) | 71.3 | 2 s, a thermal rating; maximum tested torque was lower | read |
| [C-QDD](https://arxiv.org/abs/2410.16591) (cycloidal QDD (2410.16591)) | 89.9 | 37.5 | 1.4 | – × – | 10 cycloidal | 64.2 | 89.9 N·m reported, 120 in brackets in the same table | read |
| [D151 knee](https://arxiv.org/abs/2505.12231) (3-DOF hopping robot (2505.12231)) | 320 | – | 2.27 | 170 × 47.2 | 20 3K compound planetary | 141 | at 50 A; duration not stated | read |
| [D110A](https://arxiv.org/abs/2505.12231) (3-DOF hopping robot (2505.12231)) | 176 | – | 1.1 | 131 × 40.5 | 8 single-stage planetary | 160 | at 50 A; duration not stated | read |
| [18S20P co-design](https://arxiv.org/abs/2609.22795) (Huang 2026) | 52 | 26 | 0.729 | – × – | 32.63 planetary family (NGW/NW/3K search) | 71.3 | 2x rated, commanded in jump tests; knee reached 49.3 N·m | read |
| [DM8009](https://arxiv.org/abs/2609.22795) (Damiao) | 40 | 20 | 0.896 | – × – | 9 planetary | 44.6 | 2x rated | read |
| [RobStride 04](https://www.seeedstudio.com/Robostride-04-Actuator-p-6775.html) (RobStride) | 120 | 40 | 1.42 | 120 × 56 | 9 planetary | 84.5 | not stated | snippet |
| [RobStride 03](https://files.seeedstudio.com/Bazaar/product_pdf/100081690.pdf) (RobStride) | 60 | 20 | 0.88 | 106 × 56 | 9 planetary | 68.2 | not stated | snippet |
| [AK10-9 V2.0 KV60](https://www.cubemars.com/category-122-AK+Series+Robotic+Actuation+Module.html) (CubeMars) | 48 | 18 | 0.96 | 98 × 61.7 | 9 planetary | 50 | not stated | snippet |
| [AK80-64](https://www.cubemars.com/category-122-AK+Series+Robotic+Actuation+Module.html) (CubeMars) | 120 | 48 | 0.85 | 98 × 61.9 | 64 planetary | 141.2 | not stated | snippet |
| [RMD-X8-P20-120-E](https://openelab.io/products/myactuator-rmd-x8-p20-actuator) (MyActuator) | 120 | 43 | 1.4 | 96 × 76 | 19.612 planetary | 85.7 | not stated | snippet |
| [GO-M8010-6](https://unitree.com/go1/motor) (Unitree) | 23.7 | – | 0.53 | 96.5 × 42.3 | 6.33 planetary | 44.7 | 'maximum torque' | snippet |
| [H1 knee (M107)](https://unitree.com/h1) (Unitree) | 360 | – | – | – × – | – not stated | – | 'maximum joint torque' | snippet |
| [Optimus rotary, largest](https://humanoid.guide/linear-vs-rotary-actuators-humanoid-joints/) (Tesla) | 180 | – | – | – × – | – strain wave (reported, not checked) | – | not stated | snippet |

## Reading it

- **Only two sources here say how long peak lasts**: maxon (4 to 5 s) and Urs (2 s or 20 s, and the answer changes 2.5 times). Quote our own figure with a duration and a start temperature.
- **The best-documented rival is the maxon HEJ 90**: same 140 N·m, published losses, sealed and with its controller, at about 70 N·m/kg. Its data sheet has a loss table by speed and torque, useful for checking a whole-actuator model.
- Several larger-diameter units beat 131 on paper (D151, AK80-64, D110A). None states a duration, and none fits in 80 mm.

## Human knee: `gait_knee.csv`

- **Source**: Nuckols et al. 2020, PLOS ONE, doi [10.1371/journal.pone.0231996](https://doi.org/10.1371/journal.pone.0231996); data doi [10.5061/dryad.ns1rn8pqc](https://doi.org/10.5061/dryad.ns1rn8pqc), CC0. Eight adults on a treadmill, walking 1.25 m/s and running 2.25 m/s, level and at ±5.7° (`up10`, `down10`) and ±8.5° (`up15`, `down15`).
- 101 points from heel strike to heel strike: knee angle (flexion positive), velocity (rad/s, flexion positive), moment (extension positive, N·m per kg of body mass), its SD, and power (W/kg, positive when the knee drives).
- Power is the mean of each person's power, not mean moment times mean velocity.
- **Averaging hides peaks.** Stride time is derived here from angle slope over velocity.

| condition | peak of mean curve | mean of each person's peak | highest person | rms | top speed rad/s | stride s (derived) |
|---|---|---|---|---|---|---|
| walk level | 0.62 | 0.63 | 0.82 | 0.26 | 7.2 | 1.10 |
| walk up 8.5° | 0.89 | 0.90 | 1.19 | 0.38 | 5.6 | 1.12 |
| walk down 8.5° | 1.45 | 1.62 | 2.14 | 0.65 | 6.9 | 1.00 |
| run level | 1.73 | 1.74 | 2.43 | 0.65 | 9.6 | 0.74 |
| run down 5.7° | 2.01 | 2.13 | 2.41 | 0.81 | 9.7 | 0.74 |

One of the eight people has no moment data for `up10`.

## Squat: peaks only, no time curve

Cotter et al. 2013, [PMC4064719](https://pmc.ncbi.nlm.nih.gov/articles/PMC4064719/), Tables 1 and 2, 16 trained men, mean ± SE, per kg body mass:

| depth | peak knee flexion | no load | +50% 1RM | +85% 1RM |
|---|---|---|---|---|
| above parallel | 105° | 1.21 ± 0.04 | 1.78 ± 0.06 | 2.09 ± 0.04 |
| parallel | 125° | 1.38 ± 0.05 | 2.07 ± 0.08 | 2.29 ± 0.07 |
| below parallel | 140° | 1.51 ± 0.06 | 2.48 ± 0.10 | 2.87 ± 0.12 |

Peak flexion is the no-load value; it shifts with load. **No open squat torque-time curve was found.** A squat cycle built from these peaks is *assumed*: say so on the page. These are human values; a robot with different link lengths and mass will differ.
