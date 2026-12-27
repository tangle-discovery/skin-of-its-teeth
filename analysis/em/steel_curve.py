"""What our motor loses if its cobalt-iron follows the published 'Vanadium Permedur' table of the FEMM library instead of our own curve. -> steel_curve.json
usage from the repo root: steel_curve.py part <J A/mm2>, one process per J, then steel_curve.py join"""
import sys,json,glob,math; sys.path[:0]=['analysis/em','analysis/search']
B=[0,.6,1.0,1.6,1.8,2.0,2.1,2.2,2.26,2.3,2.34,2.39]; H=[0,71.4,119,175,268,493,804,1910,4775,15120,42971,79577]
if sys.argv[1]=='part':
    import materials as mt; from motor import *; from swarm import BR20
    J=float(sys.argv[2]); D=json.load(open('design.json')); m=D['motor']; g=m['g']; T={}
    for name in('ours','table'):
        if name=='table': next(v for v in vars(mt).values() if isinstance(v,dict) and 'CoFe' in v)['CoFe'].update(B=B,H=H)
        M=Machine(g,stat=m['stat'],rot=m['rot'],Br=Temp.Br(BR20[m['mg']],80.),h=1.,tol=1e-3); M.find_d(); T[name]=float(M.torque(J*1e6*coil(g,.01)['As']*m['fill']*math.sqrt(2),npos=2)[0])
    json.dump([J,T['table']/T['ours'],T],open(f'scratch/tmp/sc_{J:g}.json','w')); print(J,T)
else:
    R=sorted(json.load(open(f)) for f in glob.glob('scratch/tmp/sc_*.json')); json.dump(dict(src='analysis/em/steel_curve.py, computed; B-H table opened in the FEMM library (Vanadium Permedur, xfemm matlib.dat)',J_A_mm2=[r[0] for r in R],torque_kept=[round(r[1],4) for r in R]),open('analysis/em/steel_curve.json','w'),indent=1); print(R)
