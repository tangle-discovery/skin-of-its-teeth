"""Dimensioned drawings of any design: general arrangement, motor section, gear data. SVG and PDF, true scale on A3.
python remix_drawings.py [design.json] [folder that holds cad/page.glb, cad/masses.json, data/winner.json; drawings/ is written there]
The section is cut from the CAD meshes (0.02 to 0.1 mm chord); every written dimension comes from design.json, Layout and winner.json, not from the mesh."""
import os,sys,json,math,tempfile,datetime; import numpy as np
ROOT=os.path.dirname(os.path.abspath(__file__)); H=ROOT+'/cad'; sys.path[:0]=[H,ROOT+'/analysis/em',ROOT+'/analysis/thermal']
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt; from matplotlib import font_manager as fm; from matplotlib.path import Path; from matplotlib.patches import PathPatch
from shapely.geometry import Polygon,MultiLineString,box; from shapely import affinity; from shapely.ops import unary_union
import involute as iv
FILM,INK,INK2,RULE,BLUE,COP='#eef2f0','#15242c','#475860','#8b9a9e','#17458f','#a3551f'
WASH=dict(structure='#dfe5e6',gears='#d3dbe2',bearings='#e9e2cf',motor='#d9dcdc',electronics='#d5e0d6',fasteners='#c9ced0'); MAG,CU='#e6d3d1','#edd3bd'
def fonts():
    """The page's own lettering, unpacked from woff2 for matplotlib."""
    from fontTools.ttLib import TTFont; d=tempfile.mkdtemp(); o={}
    for k,f in(('let','drawing-letter'),('txt','libre-franklin')):
        try: t=TTFont(f'{ROOT}/page/fonts/{f}.woff2'); t.flavor=None; p=f'{d}/{f}.ttf'; t.save(p); o[k]=fm.FontProperties(fname=p); chars[k]=set(t.getBestCmap())
        except Exception as e: print('font',f,'not usable:',e); o[k]=fm.FontProperties(family='DejaVu Sans'); chars[k]=None
    return o
chars={}; F={}
class Sheet:
    W,H_=420.,297.
    def __init__(s,title,V,no,scale,verdict):
        if not F: F.update(fonts())
        s.f=plt.figure(figsize=(s.W/25.4,s.H_/25.4),facecolor=FILM); s.a=s.f.add_axes([0,0,1,1]); s.a.set_xlim(0,s.W); s.a.set_ylim(0,s.H_); s.a.axis('off'); L=s.line; L([(10,10),(410,10),(410,287),(10,287),(10,10)],.7)
        x=230; L([(x,10),(x,46),(410,46)],.5); L([(x,34),(410,34)],.25); L([(x,22),(410,22)],.25); L([(320,10),(320,34)],.25); L([(365,10),(365,22)],.25)
        s.text(x+3,38,title,5.2); n=V['version'].replace('remix-',''); s.text(x+3,26.5,n,3.6); s.text(x+3,14.5,'Dimensions in mm. Computed, not built.',2.9,INK2); s.text(323,26.5,verdict,3.1,INK if 'pass' in verdict else '#9c2f22'); s.text(323,14.5,'Scale '+scale,3.2); s.text(368,14.5,f'Sheet {no} of 3',3.2)
    def text(s,x,y,t,h=3.2,c=INK,ha='left',va='baseline',rot=0,k='let'):
        ok=chars.get(k); t=str(t).replace('∅','Ø'); u=F[k] if ok is None or all(ord(q) in ok for q in t if q!='\n') else F['txt'] if chars.get('txt') and all(ord(q) in chars['txt'] for q in t if q!='\n') else fm.FontProperties(family='DejaVu Sans')
        s.a.text(x,y,t,fontproperties=u,fontsize=h*72/25.4*1.35,color=c,ha=ha,va=va,rotation=rot,rotation_mode='anchor',zorder=9)
    def line(s,P,w=.25,c=INK,ls='-'): P=np.asarray(P,float); s.a.plot(P[:,0],P[:,1],color=c,lw=w*72/25.4,ls=ls,solid_capstyle='round',solid_joinstyle='round',zorder=5)
    def poly(s,g,fill=None,w=.3,hatch=None,gap=2.2,c=INK,z=2):
        for q in getattr(g,'geoms',[g]):
            if q.is_empty or q.geom_type!='Polygon': continue
            v,k=[],[]
            for r in [q.exterior,*q.interiors]: a=np.array(r.coords); v+=a.tolist(); k+=[Path.MOVETO]+[Path.LINETO]*(len(a)-2)+[Path.CLOSEPOLY]
            s.a.add_patch(PathPatch(Path(v,k),fc=fill or 'none',ec=c,lw=w*72/25.4,zorder=z,joinstyle='round'))
        if hatch is not None and not g.is_empty:
            x0,y0,x1,y1=g.bounds; R=math.hypot(x1-x0,y1-y0)/2+gap; cx,cy=(x0+x1)/2,(y0+y1)/2; t=math.radians(hatch); u,n=np.array([math.cos(t),math.sin(t)]),np.array([-math.sin(t),math.cos(t)]); o=np.array([cx,cy])@n; m=[]
            for i in range(math.floor((o-R)/gap),math.ceil((o+R)/gap)+1): p=n*(i*gap)+u*(np.array([cx,cy])@u); m.append([p-R*u,p+R*u])
            h=MultiLineString(m).intersection(g.buffer(-.05)); h=[q for q in getattr(h,'geoms',[h]) if q.geom_type=='LineString' and q.length>.15]
            if h:
                from matplotlib.collections import LineCollection; s.a.add_collection(LineCollection([np.array(q.coords) for q in h],colors=INK,linewidths=.13*72/25.4,zorder=z+.5))
    def arrow(s,p,d,l=2.6): p,d=np.array(p,float),np.array(d,float)/np.hypot(*d); n=np.array([-d[1],d[0]]); s.a.fill(*np.array([p,p-l*d+.42*n,p-l*d-.42*n]).T,color=INK,lw=0,zorder=6)
    def dim(s,a,b,off,t,axis='x',h=3.1):
        """Dimension between points a and b, line at coordinate `off` (y for axis x, x for axis y)."""
        k=0 if axis=='x' else 1; q=lambda p: (p[0],off) if k==0 else (off,p[1]); A,B=q(a),q(b); sg=lambda p: 1 if off>p[1-k] else -1
        for p,e in((a,A),(b,B)): d=np.array([0,sg(p)]) if k==0 else np.array([sg(p),0]); s.line([np.array(p)+d*.8,np.array(e)+d*1.5],.13)
        s.line([A,B],.18); l=abs(B[k]-A[k]); d=np.array(B)-np.array(A)
        if l>7: s.arrow(A,-d); s.arrow(B,d)
        else: s.arrow(A,d); s.arrow(B,-d); u=d/np.hypot(*d); s.line([np.array(A)-5*u,A],.18); s.line([B,np.array(B)+5*u],.18)
        w=len(str(t))*h*.55; m=(np.array(A)+B)/2
        if k==0: s.text(m[0] if w<l-5 or l<=7 and w<l+4 else max(A[0],B[0])+6+w/2,off+1.0,t,h,ha='center')
        elif w<l-4: s.text(off-1.0,m[1],t,h,ha='center',rot=90)
        else: s.text(off-1.0,max(A[1],B[1])+6+w/2,t,h,ha='center',rot=90)
    def lead(s,p,q,t,h=3.1):
        s.line([p,q],.18); s.arrow(p,np.array(p)-q); d=1 if q[0]>=p[0] else -1; s.line([q,(q[0]+3*d,q[1])],.18); s.text(q[0]+4*d,q[1]-1.1,t,h,ha='left' if d>0 else 'right')
    def table(s,x,y,rows,cols,h=2.75,dy=4.7,head=True):
        """rows of strings; cols = widths. y is the top."""
        W=sum(cols); s.line([(x,y),(x+W,y)],.4)
        for i,r in enumerate(rows):
            X=x
            for t,w in zip(r,cols): s.text(X+1,y-dy*(i+1)+1.35,t,h,INK2 if head and i==0 else INK); X+=w
            s.line([(x,y-dy*(i+1)),(x+W,y-dy*(i+1))],.3 if head and i==0 else .1,INK if head and i==0 else RULE)
        return y-dy*len(rows)
    def save(s,p): s.f.savefig(p+'.svg',facecolor=FILM); s.f.savefig(p+'.pdf',facecolor=FILM); plt.close(s.f); return [p+'.svg',p+'.pdf']
f2=lambda v: f'{v:.2f}'.rstrip('0').rstrip('.')
def loops(M,ang=0.):
    """Section of one mesh by the plane through the axis at `ang`: shapely area in (z, r)."""
    c,sn=math.cos(ang),math.sin(ang); q=M.section(plane_origin=(0,0,0),plane_normal=(-sn,c,1e-5)); out=Polygon()
    if q is None: return out
    for e in sorted((np.c_[e[:,2],e[:,0]*c+e[:,1]*sn] for e in q.discrete if len(e)>3),key=lambda e: -abs(Polygon(e).area)): out=out.symmetric_difference(Polygon(e).buffer(0))
    return out
def arrangement(V,O,verdict):
    import trimesh,actuator as A; L=A.Layout(V); G=trimesh.load(O+'/cad/page.glb'); mj=json.load(open(O+'/cad/masses.json')); info={p['id']:p for p in mj['parts']}; k=next(k for k in(2.5,2.,1.5,1.) if 2*L.OD*k<=190 and L.len*k<=165); S=Sheet('General arrangement, section',V,1,f'{f2(k)}:1',verdict); x0=50.; y0=166.
    P=lambda z,r: (x0+z*k,y0+r*k); T=lambda g: affinity.translate(affinity.scale(g,k,k,origin=(0,0)),x0,y0); plain=('balls','needles','screw','pin','dowel','washer','tube'); H_={}; n=0; at={}
    for nm,g in G.geometry.items():
        i=info.get(nm); q=loops(trimesh.Trimesh(g.vertices,g.faces,process=True,merge_norm=True,merge_tex=True))
        if i is None or q.is_empty: continue
        grp=i['group']; w=CU if nm.startswith('coil') else MAG if nm.startswith('mag') else WASH.get(grp,'#ddd'); at[nm]=max(getattr(q,'geoms',[q]),key=lambda t: t.area*(1 if t.centroid.y>0 else .5)).representative_point(); n+=1
        S.poly(T(q),w,.3,None if any(x in nm for x in plain) else (45,135,45,135,60,120,30,150)[n%8],(1.5,1.9,2.3)[n%3] if grp!='structure' else 2.8,z=2+(.4 if grp=='fasteners' else 0))
    S.line([P(-4,0),P(L.len+4,0)],.18,INK,(0,(14,3,2,3))); R=L.OD
    S.dim(P(0,-R),P(L.len,-R),y0-R*k-9-7,f2(L.len)); S.dim(P(L.mz[0],-L.Rs),P(L.mz[1],-L.Rs),y0-R*k-7,f2(V['motor']['L']*1e3)+' stack')
    S.dim(P(0,-R),P(0,R),x0-24,'Ø'+f2(2*R),'y'); (S.dim(P(0,-L.Rh),P(0,L.Rh),x0-14,'Ø'+f2(2*L.Rh),'y') if R-L.Rh>.1 else None); X=x0+L.len*k
    S.dim(P(L.len,-L.xr.ri),P(L.len,L.xr.ri),X+14,'Ø'+f2(L.xr.d),'y'); S.dim(P(L.len,-L.xr.ro),P(L.len,L.xr.ro),X+24,'Ø'+f2(L.xr.D),'y')
    # balloons with a parts list
    want=['housing','cover','stator','coilA','magN','rotor','shaft','stage1.sun','stage1.planet.0','stage1.ring','stage1.carrier','stage2.sun','stage2.planet.0','stage2.ring','stage2.carrier','obrg.in','output','lock','encoder','rbrg.in']; have=[w for w in want if w in at]; have.sort(key=lambda w: at[w].x); rows=[['No.','Part','Off','Mass, g']]; m=len(have); y=y0+R*k+15; top=[P(at[w].x,abs(at[w].y))[0] for w in have]; xs=list(top)
    for _ in range(200):                                                   # spread the balloons so they do not touch
        for a in range(m-1):
            d=8.2-(xs[a+1]-xs[a])
            if d>0: xs[a]-=d/2; xs[a+1]+=d/2
    for j,w in enumerate(have):
        p=P(at[w].x,at[w].y); q=(xs[j],y); d=np.array(q)-p; S.line([p,q-d/np.hypot(*d)*3.2],.13); S.a.add_patch(plt.Circle(p,.5,fc=INK,lw=0,zorder=7)); S.a.add_patch(plt.Circle(q,3.2,fc=FILM,ec=INK,lw=.7,zorder=7)); S.text(q[0],q[1]-1.15,j+1,3.,ha='center')
        b=w.rsplit('.',1)[0] if w[-2:]=='.0' else w[:4] if w.startswith('coil') else 'mag' if w=='magN' else 'obrg' if w=='obrg.in' else 'rbrg.' if w=='rbrg.in' else w; z=[q for q in mj['parts'] if q['id']==w or b!=w and q['id'].startswith(b)]; nm={'obrg.in':'Output bearing '+L.xr.name,'rbrg.in':'Rotor bearing '+L.rear.name,'coilA':'Winding, three phases','magN':'Magnets '+V['motor']['mg']}.get(w,info[w]['name'].split(',')[0]); rows.append([str(j+1),nm[:38],str(1 if 'brg' in w else sum(q['count'] for q in z)),f"{sum(q['mass_g'] for q in z):.1f}"])
    rows+=[['','Everything else','',f"{mj['total_g']-sum(float(r[3]) for r in rows[1:]):.1f}"],['','Complete actuator','',f"{mj['total_g']:.0f}"]]; y=S.table(272,280,rows,(10,84,14,30)); s=V.get('spec',{}); T_=s.get('torque_Nm',145); t=[f"Peak {T_:g} N·m, ratio {V['gear']['ratio']:.3f} to 1",f'Cut through planet 0 of each stage.','Balls, needles, pins and screws are drawn whole.','General tolerance ISO 2768-mK. Motor: sheet 2. Gears: sheet 3.']
    [S.text(272,y-7-5*i,q,2.7,INK2) for i,q in enumerate(t)]; return S
def slot_shapes(g,k0,k1):
    """Stator section between slot centres k0 and k1, and the coil sides, as in cad/actuator.py. mm."""
    Q=g['Q']; m=lambda n: g[n]*1e3; Rs,Rso,bt,bo=m('Rsi'),m('Rso'),m('bt'),m('bo'); ry=Rso-m('hsy'); r1=Rs+m('ht'); r2=r1+m('ht2'); tp=2*math.pi/Q; hf=lambda r: math.asin(min(.98,bt/2/r)); op=lambda r: math.pi/Q-math.asin(min(.95,bo/2/r)); V=lambda r,a: (r*math.cos(a),r*math.sin(a)); arc=lambda r,a,b,n=9: [V(r,t) for t in np.linspace(a,b,n)]
    T=[];C=[]
    for k in range(k0,k1):
        c=(k+.5)*tp; T.append(Polygon(arc(Rso,c-tp/2,c+tp/2)+arc(ry,c+tp/2,c+hf(ry))+[V(r2,c+hf(r2)),V(r1,c+op(r1))]+arc(Rs,c+op(Rs),c-op(Rs))+[V(r1,c-op(r1)),V(r2,c-hf(r2))]+arc(ry,c-hf(ry),c-tp/2)))
        for sg in(-1,1): C.append((k,Polygon([V(r2+.15,c+sg*(hf(r2+.15)+.012)),V(ry-.15,c+sg*(hf(ry)+.006)),V(ry-.15,c+sg*(tp/2-.012)),V(r2+.15,c+sg*(tp/2-.012))])))
    return unary_union([t.buffer(1e-4) for t in T]),C
def motor(V,O,verdict):
    import em2d; m=V['motor']; g=m['g']; mm=lambda n: g[n]*1e3; Q,p=g['Q'],g['p']; Ro=mm('Rso'); k=next(k for k in(2.,1.5,1.) if 2*Ro*k<=175); S=Sheet('Motor section and winding',V,2,f'{f2(k)}:1',verdict); cx,cy=120.,186.
    ph,sg,_=em2d.winding(Q,p); Rm=mm('Rsi')-mm('g'); Rb=Rm-mm('hm'); Rr=Rb-mm('hry'); st,co=slot_shapes(g,0,Q); from shapely.geometry import Point
    ring=lambda a,b: Point(0,0).buffer(b,quad_segs=90).difference(Point(0,0).buffer(a,quad_segs=90)); pp=math.pi/p; sec=lambda a,b,r0,r1: Polygon([(r*math.cos(t),r*math.sin(t)) for r,ts in((r1,np.linspace(a,b,7)),(r0,np.linspace(b,a,7))) for t in ts]); e=(1-g['alpha'])*pp/2; mags=[]
    for j in range(2*p):
        mags.append((sec(j*pp+e,(j+1)*pp-e,Rb,Rm),'N' if j%2==0 else 'S'))
        if g['mag']=='halbach': mags.append((sec(j*pp-e,j*pp+e,Rb,Rm),'x'))
    def draw(T,gap,w,clip=None):
        q=lambda s: T(s if clip is None else s.intersection(clip)); S.poly(q(st),'#dde2e3',w,45,gap); S.poly(q(ring(Rr,Rb)),'#d6d9da',w,135,gap); [S.poly(q(b),CU,w*.6) for _,b in co]; [S.poly(q(b),MAG if n!='x' else '#efe6e4',w*.6) for b,n in mags]
    T=lambda s: affinity.translate(affinity.scale(s,k,k,origin=(0,0)),cx,cy); draw(T,1.9,.25); X=lambda r,a: (cx+r*k*math.cos(a),cy+r*k*math.sin(a))
    for a in(0,math.pi/2): S.line([X(-Ro-3,a),X(Ro+3,a)],.13,INK,(0,(14,3,2,3)))
    n=np.unique([*range(Q)])
    if Q<=36: [S.text(*np.array(X(Ro+3.2/k*2.0,(j+.5)*2*math.pi/Q))-[0,1.],'ABC'[ph[j]]+('' if sg[j]>0 else '-'),2.6,ha='center') for j in n]
    for j,(r,a,t) in enumerate(((Rr,-2.62,f'Ø{2*Rr:.2f} rotor bore'),(Rm,-2.50,f'Ø{2*Rm:.2f} +-0.03 magnets'),(mm('Rsi'),-2.36,f'Ø{2*mm("Rsi"):.2f} +-0.020 bore'),(Ro,-2.2,f'Ø{2*Ro:.2f} outside'))):
        q=np.array(X(r,a)); y=cy-Ro*k*.80-7*j-14; S.line([q,(60,y),(57,y)],.18); S.arrow(q,q-(60,y)); S.text(14,y-1.,t,2.9)
    # detail of two teeth
    K=3*k; dx,dy=318.,226.; rc=(Rr+Ro)/2; ax=(1)*2*math.pi/Q; hw=min(34./K,rc*math.sin(2*math.pi/Q)*1.15); clip=box(-hw,Rr-1,hw,Ro+1); R_=lambda s: affinity.rotate(s,90-math.degrees(ax),origin=(0,0)); st2,co2,mg2=R_(st),[(j,R_(b)) for j,b in co],[(R_(b),n) for b,n in mags]; D=lambda s: affinity.translate(affinity.scale(s.intersection(clip),K,K,origin=(0,0)),dx,dy-rc*K)
    S.poly(D(st2),'#dde2e3',.35,45,2.6); S.poly(D(ring(Rr,Rb)),'#d6d9da',.35,135,2.6); [S.poly(D(b),CU,.2) for _,b in co2]; [S.poly(D(b),MAG if n!='x' else '#efe6e4',.2) for b,n in mg2]
    Y=lambda x,r: (dx+x*K,dy-rc*K+r*K); th=lambda a: (rc*math.sin(a)); ry=Ro-mm('hsy'); tc=math.pi/Q; ym=(mm('Rsi')+mm('ht')+mm('ht2')+ry)/2; xl=dx-hw*K; xr=dx+hw*K
    for a,b,t,s_ in((ry,Ro,f'{mm("hsy"):.2f} yoke',1),(Rb,Rm,f'{mm("hm"):.2f} magnet',1),(Rr,Rb,f'{mm("hry"):.2f} ring',-1),(Rm,mm('Rsi'),f'{mm("g"):.2f} gap',-1)): x=xr+6 if s_>0 else xl-6; y0_,y1_=Y(0,a)[1],Y(0,b)[1]; S.line([(xr if s_>0 else xl,y0_),(x+2*s_,y0_)],.13); S.line([(xr if s_>0 else xl,y1_),(x+2*s_,y1_)],.13); S.arrow((x,y0_),(0,1)); S.arrow((x,y1_),(0,-1)); S.line([(x,y0_-4),(x,y0_)],.18); S.line([(x,y1_),(x,y1_+4)],.18); S.text(x+2.5*s_,(y0_+y1_)/2-1.1,t,3.,ha='left' if s_>0 else 'right')
    xo=mm('bo')/2; S.dim(Y(-xo,mm('Rsi')),Y(xo,mm('Rsi')),Y(0,Rr)[1]-9,f'{mm("bo"):.2f} slot opening'); a=tc; xt=ym*math.sin(a); yt=ym*math.cos(a); u=np.array([math.cos(a),-math.sin(a)]); P1,P2=Y(*(np.array([xt,yt])-u*mm('bt')/2)),Y(*(np.array([xt,yt])+u*mm('bt')/2)); S.arrow(P1,u); S.arrow(P2,-u); S.line([np.array(P1)-u*6,P1],.18); S.line([P2,np.array(P2)+u*6],.18); S.line([np.array(P2)+u*6,(xr+4,P2[1]-2)],.18); S.text(xr+5,P2[1]-3.1,f'{mm("bt"):.2f} tooth',3.)
    d=e_=None
    try: d=json.load(open(O+'/data/drive.json')); e_=json.load(open(O+'/data/duty.json'))
    except Exception: pass
    rows=[['Item','Value'],['Slots and poles',f'{Q} and {2*p}'],['Stack',f'{m["L"]*1e3:.1f} mm'],['Stator',{'CoFe':'49% cobalt iron, 0.2 mm sheet','NO20':'NO20 silicon steel, 0.2 mm'}.get(m['stat'],m['stat'])],['Rotor ring',{'1018':'1018 steel','CoFe':'49% cobalt iron'}.get(m['rot'],m['rot'])],['Magnets',f'{m["mg"]}, {g["mag"]}, main arc {g["alpha"]:.2f} of a pole']]
    if d: w=d['wire']; rows+=[['Coil',f'{d["turns"]} turns, {w["in_hand"]} strands of {w["wire_mm"]} mm'],['Copper fill',f'{w["copper_fill"]:.2f}'],['Phase, 20 C',f'{e_["R_phase_20C"]*1e3:.1f} mOhm, {e_["L_phase_H"]*1e6:.0f} uH'],['Torque constant',f'{e_["Kt_peak"]:.4f} N·m per peak A']]
    S.text(dx,dy+34,f'Two teeth, {f2(K)}:1',3.4,ha='center'); S.table(262,150,rows,(38,104)); S.text(262,155,'Letters round the outside: phase of each tooth, minus = wound the other way.',2.6,INK2); return S
def gears(V,O,verdict):
    W=json.load(open(O+'/data/winner.json')); st=[W['stage1'],W['stage2']]; g_=[iv.stage_geometry(t['m_mm'],t['zs'],t['zp'],t['zr'],t.get('a_mm'),t.get('xs',.5)) for t in V['gear']['stages']]; R=max(q['rfr']+3.2*q['m'] for q in g_); k=next(k for k in(2.,1.5,1.) if 2*R*k<=122); S=Sheet('Gears',V,3,f'{f2(k)}:1',verdict)
    import actuator as A
    for i,(q,t,c) in enumerate(zip(g_,V['gear']['stages'],((78,212),(208,212)))):
        n=t['n']; _,pl,rg,_=A.kin(q,n); T=lambda s: affinity.translate(affinity.scale(s,k,k,origin=(0,0)),*c); from shapely.geometry import Point; ro=q['rfr']+max(1.6,3.2*q['m']); P=lambda *a,**b: Polygon(iv.loop(*a,**b)).buffer(0)
        S.poly(T(Point(0,0).buffer(ro,quad_segs=90).difference(P(q['zr'],q['m'],q['xr'],q['rar'],internal_=True,rot=rg))),'#d3dbe2',.25,45,2.2); sun=P(q['zs'],q['m'],q['xs'],q['ras']); S.poly(T(sun),'#d3dbe2',.25,45,1.6); pin=st[i]['pin']['d_mm']; bore=st[i]['planet']['bore_mm']
        for f,a in pl: x=affinity.translate(affinity.rotate(P(q['zp'],q['m'],q['xp'],q['rap']),math.degrees(a),origin=(0,0)),q['a']*math.cos(f),q['a']*math.sin(f)); o=Point(q['a']*math.cos(f),q['a']*math.sin(f)); S.poly(T(x.difference(o.buffer(bore/2))),'#dfe4e8',.25,135,1.6); S.poly(T(o.buffer(pin/2)),'#e9e2cf',.2)
        for a in(0,math.pi/2): S.line([(c[0]-(ro+2)*k*math.cos(a),c[1]-(ro+2)*k*math.sin(a)),(c[0]+(ro+2)*k*math.cos(a),c[1]+(ro+2)*k*math.sin(a))],.13,INK,(0,(14,3,2,3)))
        S.text(c[0],c[1]+ro*k+4.5,f'Stage {i+1}: {st[i]["ratio"]:.3f} to 1, {n} planets',3.6,ha='center'); y=c[1]-ro*k-7; S.dim((c[0]-ro*k,c[1]),(c[0]+ro*k,c[1]),y,f'Ø{2*ro:.2f}'); f=pl[0][0]; S.dim((c[0],c[1]),(c[0]+q['a']*k*math.cos(f),c[1]+q['a']*k*math.sin(f)),y-7,f'{q["a"]:.3f} +-{st[i]["centre_distance_tol_mm"]}')
    f=lambda v: f'{v:.3f}' if isinstance(v,float) else str(v); al=lambda q: '%.3f / %.3f'%tuple(q['thickness_allowance_mm']); it=[(a,w) for a in(0,1) for w in('sun','planet','ring')]; rows=[['']+[f'{w.capitalize()} {a+1}' for a,w in it]]
    for nm,fn in(('Teeth',lambda a,w: st[a][w]['teeth']),('Module',lambda a,w: st[a]['module_mm']),('Pressure angle',lambda a,w: '20 deg'),('Profile shift x',lambda a,w: f'{st[a][w]["x"]:+.4f}'),('Reference Ø',lambda a,w: st[a][w]['d']),('Tip Ø',lambda a,w: st[a][w]['d_tip']),('Root Ø',lambda a,w: st[a][w]['d_root']),('Face width',lambda a,w: f'{st[a][w]["face_mm"]:.1f}'),('Tooth thickness',lambda a,w: st[a][w]['tooth_thickness_at_d']),('Allowance on it',lambda a,w: al(st[a][w])),('ISO 1328 grade',lambda a,w: 7 if w=='ring' else 6)): rows.append([nm]+[f(fn(a,w)) for a,w in it])
    y=S.table(18,118,rows,(42,30,30,30,30,30,30)); m=W['materials']; q=[f'Sun, planets: {m["sun_planet"]}',f'Rings: {m["ring"]}','Basic rack: root depth 1.25 m, tip height 1.0 m, tip radius 0.3 m. Tips shortened as listed.','Crown: planet flanks 5 um lower at both ends of the face than in the middle, suns and rings straight. Measure every planet.']+([f'Taper: planets of stage 2, both flanks {t2:g} um thicker at the rear end (motor side). Laser dot on the rear face.'] if (t2:=V['gear'].get('planet2_taper_um')) else []); [S.text(18,y-6-4.6*i,t,2.7,INK2) for i,t in enumerate(u for t in q for u in __import__('textwrap').wrap(t,108,subsequent_indent='   '))]
    try:
        w=json.load(open(O+'/data/winner_check.json')); r=[['At peak torque','Stage 1','Stage 2']]; s=lambda k_: [w['walk_squat'][z]['peak145'][k_] for z in('stage1','stage2')]
        for nm,v in(('Highest root stress, MPa',[max(x.values()) for x in s('root_MPa')]),('Flank stress, sun, MPa',s('sun_flank_MPa')),('Root safety, sun',s('sun_SF')),('Root safety, planet',s('planet_SF')),('Root safety, ring',s('ring_SF')),('Flank safety, sun',s('sun_SH'))): r.append([nm]+[f'{x:.0f}' if x>50 else f'{x:.2f}' for x in v])
        r.append(['Lost motion at output',f'{w["backlash"]["median_arcmin"]:.1f} arcmin','median']); S.table(290,200,r,(56,32,28))
    except Exception as e: S.text(290,200,'Stress check not available.',2.8)
    return S
def sheets(V,O,checks=None,out=None):
    out=out or O+'/drawings'; os.makedirs(out,exist_ok=True); n=sum(c['ok'] is False for c in checks or []); v='Checks not run' if checks is None else f'All {sum(c["ok"] is True for c in checks)} checks pass' if not n else f'{n} checks FAIL, see report'; o=[]; plt.rcParams.update({'pdf.fonttype':42,'svg.fonttype':'path'})
    for nm,f in(('general-arrangement',arrangement),('motor-section',motor),('gears',gears)):
        try: o+=f(V,O,v).save(out+'/'+nm)
        except Exception as e: import traceback; traceback.print_exc(); print('drawing',nm,'failed:',e)
    return [os.path.relpath(p,O) for p in o]
if __name__=='__main__': O=sys.argv[2] if len(sys.argv)>2 else ROOT; print(sheets(json.load(open(sys.argv[1] if len(sys.argv)>1 else ROOT+'/design.json')),O))
