/** a colour ramp of ink.js as a css gradient */
export const css=R=>`linear-gradient(90deg,${R.map(c=>Array.isArray(c)?`${c[1]} ${c[0]/R[R.length-1][0]*100}%`:c).join(',')})`;
