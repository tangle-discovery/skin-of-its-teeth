# What we would change next, and what each change should give

Nothing here is in the drawings. Every number is computed; the files say how. Written so that somebody else can take one line and carry it further.

| change | what it should give | what it costs | what must be found out first | file |
|---|---|---|---|---|
| **A rubber stop in the leg**, one that gives a third of a millimetre at 50 mm from the axis | a bare metal stop at running speed makes 577 N·m in the gears; this brings it down to the 290 they are sized for | nothing in the knee; it belongs to the leg | how rubber that thin behaves at that speed | `frontier/edge/RESULT-4.md` |
| **A rounder crown on the second planets**: 8 µm instead of 5 | the second sun, hot and with its bearing shifted aside, dents at 324 N·m instead of 304; hot without the shift at 344 instead of 329 (honest load factor) | nothing in weight, one figure on a drawing; a little life in walking (sun 2 flank 1.40 to 1.39 when hot, ring 2 root 1.90 to 1.81) | whether a shop can hold 8 µm on a gear of 20 mm | `analysis/gear/NOTES.md` |
| **A slip ring under the rotor**, slipping at 11 N·m on the motor shaft | the hardest landing falls by about a fifth (352 → 281), the bare metal stop from 577 to 322 | some grams of spring steel, not drawn; saves little weight by itself | whether it still slips at 11 after a year of holding at 7.7 | `frontier/edge/RESULT-3.md` |
| **Polished gear teeth**, once the landing is softened to 240 N·m | 80 g of the machine, the biggest prize we found | one more step in making the gears; not priced | whether polish helps or harms teeth that rock in grease. Ten million strides on two pairs of gears | `frontier/edge/RESULT-5.md` |
| **A wear test of the small teeth in grease** | tells whether the first sun lives 340 hours or practically for ever | one gearbox, opened after 100,000 strides | everything; nobody we found has measured teeth this small, rocking | `analysis/gear/NOTES.md` |

If only one of these is done, do the first. It costs a strip of rubber, and it guards against the hardest blow we found.

If two: the first and the wear test. Our strength sums assume the teeth do not wear, and that is the assumption with the least behind it.

**One change we no longer propose.** For an evening this page said: make the five posts of the output carrier thicker, they are why the planet pins lean. Then the gear engineer gave a simplified copy the thicker posts: 10.2 µm of lean instead of 11.0. Seven per cent, for four grams. The lean comes from the whole part.
