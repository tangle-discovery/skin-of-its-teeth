// Where each row of the frontier is met. The rows say it in words or part ids (`where`); this says it in part ids and moments. A row may carry its own `at`, which wins.
//   "<part>", "@<moment>" or "<part>@<moment>"; the grammar is in margin.js. The build names every row that has no place. Order matters: where two notes share a place, the upper one comes first.
export const PLACES={
  'vibration-squat-buzz':'output@squat',
  'bench-case-depth-of-what':'stage1.ring','bench-sign-of-the-zero':'gauge','bench-magnets-shrink-when-warm':'magX',
  'gear-ring-breathes':'stage2.ring','gear-own-footprint':'stage2.needles@still','gear-hunting-cog':'stage1.planet','gear-stiff-grease':'obrg',
  'edge-limit':'@map','edge-every-size':'@map',
  'legs-brake':'coil@still','legs-worm':'stage2.carrier@hold','legs-rotor-energy':'rotor@fast','legs-rotor-shock':'stage1.sun@push','legs-loose-key':'dowel.ring2@apart','legs-ratio':'stage1.ring','legs-fall-torque':'output',
  'edge-own-hammer':'stage1.carrier','vibration-tap-the-rotor':'mag','edge-pull-the-punch':'gauge@push','edge-polish-prize':'stage2.planet@open',
  'motor-two-lobes':'stator','motor-coarse-file':'stator','motor-how-many-seconds':'coil','motor-wires-in-hand':'coil@apart','motor-do-coils-count':'stator@step.wind','motor-dead-air':'housing','motor-esson-kapp':'rotor',
};
