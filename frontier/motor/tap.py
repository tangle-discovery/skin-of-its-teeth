"""What a bare wound stator should sound like when hung on a string and tapped: the number that would settle how much the coils count. -> tap.json"""
import json,os
from ring2 import run,H
R=[run(Et=e,bare=True) for e in (200.,3000.,10000.,30000.)]; json.dump(R,open(H+'/tap.json','w'),indent=1); [print(r['tooth_zone_GPa'],r['ring_note_Hz'],r['notes_Hz']) for r in R]
