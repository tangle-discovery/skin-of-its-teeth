// What each part is for, in general terms. A "why" column in parts.csv replaces these.
export const WHY=[
['housing','Holds everything in line and is the only way heat gets out to the air. The gears push back against it with the full joint torque.'],
['cover','Closes the motor end and carries the encoder board. It comes off first when something needs a look.'],
['encoder','Reads the rotor’s angle, so the drive knows which coils to feed at each instant.'],
['stator','Thin sheets of silicon steel, stacked. The teeth collect the magnets’ field and pass it through the coils. Sheets rather than a solid block, because a changing field would drive heating currents through solid steel.'],
['coil','Copper around one tooth. Current here pulls the magnets round. Most of the machine’s heat starts here.'],
['magX','Magnetised sideways, along the rotor. They push the neighbours’ field towards the gap, so the steel behind can be thinner.'],
['mag','Permanent magnets, alternating north and south. Too hot, with too much opposing current, and they lose strength for good.'],
['rotor','A steel ring that carries the field from one magnet round to the next.'],
['shaft','Takes the rotor’s torque in to the first sun gear.'],
['rbrg','Keeps the rotor central while the magnets try to pull it to one side.'],
['obrg','Carries the leg: the joint’s side loads and bending go through these balls, so the gears see only torque.'],
['plate','Stands between motor and gears. It seats the rotor bearing and gives the stator something to hold on to.'],
['hub','Holds the stator from inside and leads its heat to the middle plate.'],
['sun','The small gear in the middle. It touches every planet at once, so each of its teeth is loaded several times a turn.'],
['planet','Shares the load. Each planet is squeezed twice a turn, once by the sun and once by the ring, on opposite faces of the same tooth.'],
['ring2','Teeth on the inside of a ring. The planets walk round it.'],
['ring','Teeth on the inside of a ring. The planets walk round it.'],
['carrier','Holds the planets’ pins. The planets’ slow walk round the ring turns this, and this is the output of the stage.'],
['output','Bolts to the shank. Everything else exists to turn this disc.']];
export const why=id=>{const k=id.split('.').slice(id.startsWith('stage')?1:0)[0];return(WHY.find(w=>k.startsWith(w[0]))||[])[1]||''};
