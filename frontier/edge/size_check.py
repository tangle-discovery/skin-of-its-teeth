"""Do published actuators grow with width as our three do? Reads the table in validation/benchmarks.md. -> size_check.json"""
import re,math,json,os,statistics as st; H=os.path.dirname(os.path.abspath(__file__)); R=[]
for l in open(H+'/../../validation/benchmarks.md'):
    c=[x.strip() for x in l.split('|')]; m=re.match(r'([\d.]+) × ',c[5]) if len(c)>8 else None
    if m and re.fullmatch(r'[\d.]+',c[7]): R.append(dict(name=re.sub(r'\[(.*?)\]\(.*?\)',r'\1',c[1]),width_mm=float(m.group(1)),peak_Nm=float(c[2]),Nm_per_kg=float(c[7]),share_of_our_torque_per_volume=round(float(c[2])/(140*(float(m.group(1))/80)**3),2)))
def fit(x,y):
    n=len(x); mx,my=st.mean(x),st.mean(y); xy=sum((a-mx)*(b-my) for a,b in zip(x,y)); xx=sum((a-mx)**2 for a in x); yy=sum((b-my)**2 for b in y); b=xy/xx; return b,math.sqrt((yy-b*xy)/(n-2)/xx),xy/math.sqrt(xx*yy)
L=math.log; b,e,r=fit([L(a['width_mm']) for a in R],[L(a['Nm_per_kg']) for a in R]); rv=fit([L(a['share_of_our_torque_per_volume']) for a in R],[L(a['Nm_per_kg']) for a in R])[2]; S=json.load(open(H+'/size_result.json')); o=L(S[2]['Nm_per_kg']/S[0]['Nm_per_kg'])/L(100/60)
json.dump(dict(actuators=len(R),exponent=round(b,2),standard_error=round(e,2),correlation_with_width=round(r,2),correlation_with_torque_per_volume=round(rv,2),our_exponent=round(o,2),rows=R),open(H+'/size_check.json','w'),indent=1,ensure_ascii=False); print(len(R),'exponent %.2f +- %.2f'%(b,e),'r %.2f'%r,'with torque per volume r %.2f'%rv,'ours %.2f'%o)
