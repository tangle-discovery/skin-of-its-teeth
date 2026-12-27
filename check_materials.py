"""Is every part analysed and weighed in the material the parts list gives it? Compares parts.csv with the densities in cad/out/masses.json and with
the stiffness recorded by the finite-element runs on the carriers' own solids (analysis/gear/carrier_solid.csv) and by any JSON that has E_GPa and `part`. Exit code 1 on a mismatch. Written after a carrier was drawn in aluminium and checked in steel."""
import csv,json,glob,os,re,sys; R=os.path.dirname(os.path.abspath(__file__))+'/'; X=os.environ.get('KNEE_PARTS')   # set by remix.py: another machine's parts list, weights only (its carriers have no finite-element run)
M=[('7075',2.81,72),('6061',2.70,69),('Ti-6Al-4V',4.43,114),('cobalt-iron',8.12,205),('100Cr6',7.85,208),('CrNiMo',7.85,206),('CrMoV',7.85,206),('17-7',7.80,204),('stainless',7.9,195),('NdFeB',7.6,None),('neodymium',7.6,None),('bronze',8.8,110),('steel',7.85,206)]   # name in the grade, g/cm3, GPa; handbook values from memory
def look(t):
    """first metal named in a grade; parts made of several things return None"""
    if any(w in t for w in('tube,','bonded ferrite','silicone','laminate','foil')): return None
    return next((m for m in M if m[0] in t),None)
P={r['id' if 'id' in r else list(r)[0]]:list(r.values())[3] for r in csv.DictReader(open(X or R+'parts.csv'))}; bad=n=0; skipped=[]
for p in json.load(open((os.environ['KNEE_CAD_OUT'] if X else R+'cad/out')+'/masses.json'))['parts']:
    g=P.get(p['id']) or P.get(re.sub(r'\.\d+$','',p['id'])); m=look(g) if g else None; pack=.95 if p['id']=='stator' else 1.   # stator: 95% iron, the rest glue between sheets
    if not m: skipped.append(p['id']); continue
    n+=1
    if p.get('density_g_cm3') and abs(p['density_g_cm3']/m[1]/pack-1)>.02: bad+=1; print('MISMATCH weight:',p['id'],'is',g,'but weighed at',p['density_g_cm3'],'g/cm3')
def walk(o):
    if isinstance(o,dict):
        yield o
        for v in o.values(): yield from walk(v)
    elif isinstance(o,list):
        for v in o: yield from walk(v)
ne=0; solid={}
for f in [] if X else glob.glob(R+'analysis/**/*.json',recursive=True):
    if os.path.getsize(f)>5e6: continue
    try: J=json.load(open(f))
    except Exception: continue
    for o in walk(J):
        if 'E_GPa' not in o: continue
        part=o.get('part'); m=look(P[part]) if part in P else None
        if not m or not m[2]: skipped.append(os.path.relpath(f,R)+': E_GPa without a part name'); continue
        ne+=1
        if abs(o['E_GPa']/m[2]-1)>.08: bad+=1; print('MISMATCH stiffness:',os.path.relpath(f,R),part,'is',P[part],'but solved at',o['E_GPa'],'GPa')
for q in [] if X else csv.DictReader(open(R+'analysis/gear/carrier_solid.csv')):     # the run that counts: each carrier's own solid, in the metal of the parts list
    if q['solid']!='final': continue
    part=f"stage{q['carrier']}.carrier"; m=look(P[part]); solid.setdefault(part,[]).append(abs(float(q['E_GPa'])/m[2]-1)<=.08)
for part,ok in solid.items():
    ne+=1
    if not any(ok): bad+=1; print('MISMATCH stiffness: analysis/gear/carrier_solid.csv has no run of',part,'in',P[part])
print(f'{n} weights and {ne} stiffnesses compared with parts.csv, {bad} mismatched. Not compared: {", ".join(dict.fromkeys(skipped)) or "none"}'); sys.exit(bad>0)
