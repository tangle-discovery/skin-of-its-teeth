# Can the motor pull its own punch? The answer, beside the prediction

A leg in mid-swing is stopped dead. The rotor keeps spinning and winds the gears up like a spring. Our teeth are built for a landing of 290 N·m. Can the drive turn the motor against its own rotor in time?

**Yes, if it answers within an eighth of a millisecond, and only if something besides the gears gives.** On a stiff leg the blow falls from 355 N·m to 286. At one millisecond nothing is left to save. Many drives look at their torque a thousand times a second; for them the punch has landed before the first look.

**The better answer came from checking our own guess.** We had assumed how stiff the gears and the leg are together, 15 to 50 kN·m/rad. Another part of this project had since computed the gears alone: 132. That changes who is in danger:

- **A foot that catches, on a leg of ordinary tubes, was never a danger.** The tubes bend: 188 N·m at running speed, with no cure at all.
- **A hard end stop is the real killer.** If the knee runs into a bare metal stop at running speed, only the gears give: 577 N·m. The motor can take that down to 515, which saves nothing. Anything above 4.8 rad/s is too much.
- **The cure costs cents.** The leg's end stop must give by 0.33 mm at 50 mm from the axis when the knee pushes with 290 N·m (softer than 18 kN/mm). A hard rubber pad does that. It belongs to the leg, not to this machine, so we have to say it here.

| how the leg is stopped | what gives | kN·m/rad | left alone | answered in 0.1 ms | in 0.25 ms | in 1 ms |
|---|---|---|---|---|---|---|
| running leg, motor idle | leg of thin tubes | 14 | 188 | **130** | 139 | 175 |
| running leg, motor idle | middle | 25 | 251 | **186** | 200 | 246 |
| running leg, motor idle | stiff leg | 50 | 355 | **286** | 307 | 355 |
| running leg, motor idle | tubes eight times stiffer | 64 | 403 | **334** | 358 | 403 |
| running leg, motor idle | hard stop at the knee, only the gears give | 132 | 577 | **515** | 547 | 577 |
| walking leg, motor idle | leg of thin tubes | 14 | 141 | **96** | 104 | 133 |
| walking leg, motor idle | middle | 25 | 189 | **135** | 147 | 185 |
| walking leg, motor idle | stiff leg | 50 | 267 | **208** | 227 | 267 |
| walking leg, motor idle | tubes eight times stiffer | 64 | 303 | **243** | 265 | 303 |
| walking leg, motor idle | hard stop at the knee, only the gears give | 132 | 434 | **379** | 408 | 434 |
| stopped at 5 rad/s while pushing 100 N·m | leg of thin tubes | 14 | 199 | **168** | 174 | 195 |
| stopped at 5 rad/s while pushing 100 N·m | middle | 25 | 232 | **190** | 201 | 231 |
| stopped at 5 rad/s while pushing 100 N·m | stiff leg | 50 | 287 | **236** | 254 | 287 |
| stopped at 5 rad/s while pushing 100 N·m | tubes eight times stiffer | 64 | 312 | **260** | 281 | 312 |
| stopped at 5 rad/s while pushing 100 N·m | hard stop at the knee, only the gears give | 132 | 404 | **354** | 382 | 404 |

N·m at the knee, all computed, design v3.1 (`pull.py`; `KNEE_DESIGN`, `KNEE_OUT` choose the machine). The leg: two aluminium tubes of 0.42 m, 40 and 50 mm thick, assumed. The gears: `analysis/vibration/driveline.py`. The motor is taken at its worst strength, 0.83.

| | predicted (`PREDICTION-4.md`, committed first) | came out for v3, the machine asked about |
|---|---|---|
| 50 kN·m/rad, called "stiffest" then | 305 (280 to 330) | 283, inside the range |
| 25 kN·m/rad | 205 (185 to 225) | 184, just outside |
| "it does not reach 290, so the ring is still needed" | | **wrong** by our own rule: it does |

We were too gloomy about the winding. It turns its current round in 0.23 ms, because the spinning rotor's own voltage pushes the same way as the brake. And we were wrong about which case is the stiffest.

## Would it take fright at an ordinary step?
No. Drops of up to 20 cm on a rubber sole change the torque by at most 18 N·m within 0.2 ms, on a thin hard sole by 30; the drive waits for 40 (`heel.py`). In the accident above it changes by 28 to 95.

**But on bare metal it does harm.** Landing on a bare metal foot from 10 cm also passes 40. There our simple reflex, full push with the foot for 3 ms, threw the rotor forward and made the second blow worse: 331 became 428. A reflex must know which accident it is in. Ours does not, so it is not ready to be used.

## What it asks of the drive
- **Notice.** The torque sensor on the last gear must see 40 N·m of surprise, and its amplifier must be as quick as the loop.
- **Answer.** From there to the first volt, 0.125 ms at most on a stiff leg. A current loop at 20 kHz has two or three looks in that time.
- **Let go.** The brake must end when the rotor stands, or it throws the leg back.

## Checks
With the motor off, stepping through time gives the textbook blow, speed times the root of stiffness times inertia, to 0.1 N·m. With a hundred times the voltage and no delay it falls to 148 and 243, within 4% of what a hand calculation gives for a brake that is there from the first instant (143 and 235); the rest is the current controller's own 0.05 ms (`pull_check.py`).

## What could overturn it
- **The people who know best say no.** Wensing and others, who built the MIT Cheetah, write that control behind high gears "has not demonstrated robustness to impacts" and that a leg must be built with little rotor to feel ([Proprioceptive actuator design in the MIT Cheetah, 2017](https://fab.cba.mit.edu/classes/865.18/motion/papers/mit-cheetah-actuator.pdf), p. 2). Our sum does not refute them. It asks about one accident with 22.7 to 1 and says how fast the answer must be.
- The gears are one spring here. The ring gear and the planets ring among themselves in the same tenths of a millisecond.
- The tubes are a bare spring; their own mass is left out.
- Nobody here has built it. The ring that slips (`RESULT-3.md`) needs no electricity and works with the battery out.

One web search found leg robots that detect contact from joint torque ([Contact sensing via joint torque sensors, 2025](https://arxiv.org/html/2510.10843v1), seen as an excerpt), and nothing on saving the gears this way. That is a short search. We do not call it new.
