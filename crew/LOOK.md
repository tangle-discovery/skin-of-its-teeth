# What makes it look real (sizes in mm)

**Sources:** no picture was seen. Links = text read as search excerpts only. **G** = general knowledge, typical sizes; so is anything unmarked. **P** = our `parts.csv` or `design.json`. The layout wins any conflict.

1. **No empty hole** (all). M2/M2.5/M3 socket heads are 3.8/4.5/5.5 mm across [S1]; countersunk where P says so. Socket 1 to 1.5 deep, chamfered head, bright ring where the head turned. One bought robot dog: over 60 fasteners [S2].

2. **Round wire, not copper slabs** (stator). P: 36 coils, 7 turns of five 0.45 mm wires in hand. Sweep strands over tooth corners, radius 1, slightly crossing. Enamel: dark amber-red under clear coat, never bare orange. G.

3. **Potting fills the voids** (stator). P: filled epoxy in slots and rear end turns. Grey, satin, meniscus 0.5 up the wires, few pinholes; crowns just show. Cuts show epoxy between wires. Keep over 2 clear above potted windings [S3].

4. **Leads with a whole journey** (leads, cover). Unitree Go2: three leads end in large board holes A, B, C, under a thermal pad [S4]. Ours: 1.5 mm² silicone, about 3 outside; coil tails, sleeved solder joints, laced to end turns [S5], grommet, clamp within 15, slack loop, ring lugs. Bend radius at least 10. G.

5. **Edges broken** (all metal). 0.2 to 0.3 chamfer outside, 0.1 on gear tips, 0.5 lead-ins at bores. Each edge catches a thin bright line; vary widths. G.

6. **Two skins on one part** (housing, cover, thigh, shin). Hard anodise: charcoal, matt, roughness about 0.45, faint turning lines at 0.1 pitch. Bores, spigots and bearing seats masked: bright aluminium, sharp boundary. Ears flow into the wall through 1 to 2 fillets. G.

7. **Output bearing: rollers touch, seals hide them** (output bearing). P: CRBS 608 V UU; V means full complement, no cage, UU sealed [S6]. 60 × 76 × 8. Our model spaces them 0.55 apart: close to 0.05, axes alternating 90° [S7]. Black rubber lip about 0.8 wide, both sides; rollers show only in the cut.

8. **Layers behind every gap** (housing, stage 2). Through any window: flange, seal lip, carrier, planet, ring teeth, greased dark. Unitree's G1 knee stacks gearbox, rotor, stator, hollow shaft, second gearbox [S8]. Gaps 0.3 to 1, never 5.

9. **Laminations** (stator). P: 0.2 sheets, 14.1 stack, so about 70 lines. Bore wire-cut, dull grey; edges show brown bond varnish. Bump map; real 0.02 steps in close-ups. 0.2 cream-amber liners stick out 0.5 to 1 beyond each slot.

10. **Magnets with glue line** (rotor). P: 34 main, 34 side, 2.36 thick. Separate blocks, 0.1 grey epoxy between and beneath, squeeze-out at ends. Nickel sides, ground outer face duller. Air gap only 0.35.

11. **Gears ground, not chromed** (stages 1, 2). Flanks: fine lines along the tooth, roughness 0.2. Sides: turned rings; roots darker grey. Nitrided rings: matt grey. Tip chamfer 0.1; contact band slightly brighter. G.

12. **Needles, cages, washers** (stages 1, 2). P: caged needles, 0.3 bronze washers, hollow pins. Rollers show through cage windows; pins pressed, ends chamfered, thin green retaining-compound ring. Our three ball bearings are open types: balls, riveted ribbon cage, no shields.

13. **Grease** (stages, bearing). P: 8 g, NLGI 1. Translucent honey film 0.1 to 0.5: wedges in tooth roots, ridges beside planets, smear on carrier. Never a uniform coat. G.

14. **Thread-lock and witness marks** (screws, leg). P: Loctite 243 (blue), 222 (purple): bead 0.3 at thread exit; paint stripe 1 to 1.5 wide across head and part, hand-drawn, structural screws only. G.

15. **Sensor board** (cover). P: 0.8 thick, four M1.6 screws. Dark green or black mask, gold pads, 0402 parts 1.0 × 0.5, solder fillets, vias 0.3, white text 0.8 high, 8-way connector latched, fiducials, date code. Chips have pin-1 dot, bevel, faint laser text.

16. **Drive electronics** (drive). A comparable drive is 46 × 53, two XT30 power plugs, two JST PH-3 data plugs [S9]. Add six power transistors, two electrolytics diameter 8 to 10, 1 mΩ shunts, grey thermal pad 1 thick onto ribbed aluminium.

17. **Harness** (thigh, shin). Ties at most every 19 on bundles to 6.4, 38 on bundles to 12.7 [S10], and either side of each branch [S11]. Braided sleeve, heat-shrink ends, screwed P-clamps, service loop across the knee, printed labels.

18. **Seals squeezed** (cover, joints). Static O-rings: 20 to 30% face squeeze [S12]. For 1.0 section: groove 0.75 deep, 1.35 wide. Cuts show a flattened D, not a circle.

19. **Marks** (housing, bearing, leg). Laser text on anodise: pale grey, 0.02 deep, 1.5 high; serial, matrix code 6 × 6, arrow, zero line. Bearing number etched on ring face. Only `README.md` figures; no maker's logo. G.

20. **Handled, not dirty** (all). Fingerprints in roughness only; bolt rub marks; two hairline scratches; oil halo beside seal. Straw-to-blue tint only beside welds or overheated steel, never on aluminium. G.

## Five mistakes that shout CAD

1. Empty holes, blank walls, black voids in cuts.
2. Razor edges, or one identical fillet everywhere.
3. One uniform metal; mirror chrome gears.
4. Perfect repetition: vary each coil, screw angle and tie.
5. Parts touching nothing: wires ending in air, cables without clamps, rollers without races.

[S1]: https://cdn.standards.iteh.ai/samples/24643/ff479778e7af4f3eb742ad5ca38881f2/ISO-4762-1997.pdf
[S2]: https://www.simplexitypd.com/blog/unitree-go2-quadruped-robot-dog-teardown/
[S3]: https://www.kollmorgen.com/en-us/developer-network/frameless-motor-mounting-practices-clamping-and-bolting
[S4]: https://www.simplexitypd.com/blog/unitree-go2-motor-teardown/
[S5]: https://patents.google.com/patent/US5970600
[S6]: https://hvhindustrial.com/pdfs/IKO-Crossed-Roller-Bearings-Catalog.pdf
[S7]: https://www.thk.com/jp/en/products/cross_roller_ring/cross_roller_ring/
[S8]: https://www.china-amass.net/news/deep-dismantling-of-unitree-g1-knee-joint-actuator-full-analysis-of-120-n%c2%b7m-torque-twostage-planetary-reduction-and-dual-encoders/
[S9]: https://reach.dog/shop/mjbots-robotic-systems/products/moteus-r4-11
[S10]: https://www.sandman.com/files/NASAcable%20lacing40-43.pdf
[S11]: https://nepp.nasa.gov/files/27631/nstd87394a.pdf
[S12]: https://www.marcorubber.com/assets/site/userAssets/file/O-Ring_Gland_General_Design_Considerations02.pdf
