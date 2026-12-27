"""Re-solve a random sample of stored designs here and compare with what the run file says. usage: recheck.py glob n"""
import sys,json,glob,random,os; H=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,H); import swarm
fs=sorted(glob.glob(H+'/runs/'+sys.argv[1])); L=[(os.path.basename(f),json.loads(l)) for f in fs for l in open(f)]; L=[x for x in L if 'r' in x[1]]
print(len(fs),'files',len(L),'solved'); w=0
for f,d in random.Random(3).sample(L,min(int(sys.argv[2]),len(L))):
    e=swarm.evaluate(d); q=max(abs(a/b-1) for a,b in zip(e['T'],d['r']['T'])); w=max(w,q); print(f,d['g']['Q'],d['g']['p'],'max torque difference %.3f%%'%(100*q),'mass difference %.3f%%'%(100*(e['m16']['total']/d['r']['m16']['total']-1)))
print('worst %.3f%%'%(100*w)); sys.exit(w>.02)
