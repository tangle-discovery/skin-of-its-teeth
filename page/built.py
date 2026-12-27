"""The same motor with the magnet we really use: solved with the search's own field model, so the sheet can show the step from the motor the search chose to the one we build.
usage: page/built.py   design.json, analysis/search/runs -> page/data/built.json   (a few minutes of one core)"""
import sys,os,json;H=os.path.dirname(os.path.abspath(__file__));sys.path[:0]=[H+'/../analysis/em',H+'/../analysis/search']
from motor import *;import swarm;from system import knee,load
m=json.load(open(H+'/../design.json'))['motor'];i=m['design_id'];a=m.get('mg_search',m['mg']);b=m['mg'];d=[x for x in load() if x['id']==i][0];r=Temp.Br(1,100)/Temp.Br(1,80);o={}
for g in(a,b):
    e=swarm.evaluate(dict(d,mg=g));o[g]=dict(T=e['T'],Bmin=e['Bmin'],margin=float(e['Bmin']*r-knee(g,100.)-.03))
json.dump(dict(id=i,search=a,built=b,T=o[b]['T'],margin=o[b]['margin'],margin_search=o[a]['margin'],torque_change=o[b]['T'][2]/o[a]['T'][2]-1,src=dict(tag='computed',**{'from':'page/built.py, field model of analysis/search/swarm.py'})),open(H+'/data/built.json','w'),indent=1);print(open(H+'/data/built.json').read())
