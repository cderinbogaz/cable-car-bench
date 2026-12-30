import math, sys, os, bpy
from math import pi,cos,sin
from mathutils import Vector, Matrix
sys.path.insert(0,os.path.dirname(__file__))
import kit as k, engines,look
from kit import mesh,box,cyl,line,loft,collection,strut,torus
k.setup()
engines.build_engines(k)
def sample(data,y):
    for a,b in zip(data,data[1:]):
        if y<=b[0]+.00001:break
    t=(y-a[0])/(b[0]-a[0]);return [u+(v-u)*t for u,v in zip(a[1:],b[1:])]
def ys(data,y1,y2):
    return [y1]+[p[0] for p in data if y1+.001<p[0]<y2-.001]+[y2]
def panel(name,xy,fn,thick,mat,b=.009):
    return loft(name,[[fn(x,y,z) for x,y in xy] for z in (-thick,0)],mat,b)
def rect(x,y,w,l):
    return [(x-w/2,y-l/2),(x+w/2,y-l/2),(x+w/2,y+l/2),(x-w/2,y+l/2)]
def cham(x,y,w,l,r):
    a=x-w/2;c=x+w/2;d=y-l/2;e=y+l/2
    return [(a+r,d),(c-r,d),(c,d+r),(c,e-r),(c-r,e),(a+r,e),(a,e-r),(a,d+r)]
collection('01    Airframe')
# stations, half beam, deck height, keel
body=[(-9.45,.17,.025,-.22),(-9,.46,.158,-.32),(-7.28,.814,.38,-.571),(-5.83,1.044,.56,-.69),(-4.1,1.226,.72,-.817),(-2.64,1.37,.814,-.89),(-1.15,1.56,.86,-.97),(1.6,1.8,.87,-1.01),(3.7,1.60,.76,-.909),(5.16,1.34,.55,-.72),(5.84,1.02,.30,-.54)]
def hull(y,kind=0):
    w,t,b=sample(body,y);h=t+.1
    if kind==0: p=[(.55*w,t-.06),(.91*w,t-.23*h),(.978*w,-.1),(.78*w,b*.84),(.5*w,b+.04)]
    if kind==1: p=[(.56*w,t),(.91*w,t-.35*h),(w,-.035),(.98*w,-.093),(.64*w,-.165)]
    if kind==2: p=[(.985*w,-.16),(.95*w,b*.65),(.66*w,b),(.34*w,b)]
    return [(x,y,z) for x,z in p]+[(-x,y,z) for x,z in p[::-1]]
loft('Pressure hull',[hull(p[0]) for p in body],'dark',.032)
for a,b,m in [(-9.45,-9.02,'dark'),(-8.997,-7.31,'white'),(-7.28,-6.79,'orange'),(-6.77,-5.86,'white'),(-5.83,-4.12,'white'),(-4.09,-2.66,'white'),(-2.63,-1.17,'white'),(-1.14,1.58,'pearl'),(1.61,3.68,'white'),(3.71,5.14,'pearl'),(5.17,5.84,'dark')]:
    for kind,mt in [(1,m),(2,'dark' if a<-8 or a>3 else 'metal')]:
        loft('Shield   /   '+str(a),[hull(y,kind) for y in ys(body,a,b)],mt,.017)
def deck(x,y,d=0):return (x,y,sample(body,y)[1]+d)
for a,b,w,m in [(-9,-7.29,.235,'orange'),(-7.27,-6.795,.18,'white'),(-6.76,-5.82,.235,'orange')]:
    panel('Racing stripe',rect(0,(a+b)/2,w,b-a),lambda x,y,z:deck(x,y,z+.007),.015,m,.003)
# glazed cockpit
collection('02    Flight deck')
cab=[(-6.25,.11,.47,.50),(-5.9,.393,.51,.68),(-5.2,.625,.56,1.045),(-4.28,.802,.63,1.505),(-3.49,.872,.685,1.767),(-2.78,.898,.741,1.885),(-2.15,.89,.782,1.896),(-1.27,.853,.8,1.79),(-.6,.803,.826,1.641),(.42,.71,.834,1.31),(1.68,.57,.80,1.044),(2.38,.41,.756,.82)]
def spline(y):
    for i in range(len(cab)-1):
        if y<=cab[i+1][0]+.0001:break
    a,b=cab[i:i+2];u=cab[max(0,i-1)];v=cab[min(len(cab)-1,i+2)]
    h=b[0]-a[0];t=(y-a[0])/h
    return [a[j]*(2*t+1)*(t-1)**2+b[j]*(3-2*t)*t*t+h*t*(1-t)*((1-t)*(b[j]-u[j])/(b[0]-u[0])-t*(v[j]-a[j])/(v[0]-a[0])) for j in (1,2,3)]
def arc(y,theta,d=0):
    w,z,t=spline(y)
    return ((w+d)*sin(theta),y,z+(t-z+d)*cos(theta))
def cabin(label,a,b,key,d=0):
    loops=[]
    for i in range(1+round(18*(b-a))):
        y=a+(b-a)*i/round(18*(b-a))
        w,z,t=spline(y)
        loops.append([arc(y,pi*j/48,d) for j in range(-24,25)]+[(w*.86,y,z-.18),(-w*.86,y,z-.18)])
    o=loft(label,loops,key,0,True);o.data.set_sharp_from_angle(angle=.46)
cabin('Quartz   /   bubble canopy',-6.25,-1.72,'glass')
cabin('Flight deck   /   seal',-1.74,-1.59,'black',.023)
cabin('Pressure arch   /   fore',-1.69,-1.58,'silver',.044)
cabin('Pressure arch   /   rear',-1.59,-1.33,'orange',.035)
cabin('Turtledeck   /   forward',-1.318,.24,'white',.022)
cabin('Turtledeck   /   spine',.26,2.38,'pearl')
for y,r,m in [(-4.26,.037,'dark'),(-4.26,.016,'metal'),(-5.99,.04,'metal'),(.246,.024,'black')]:
    line('Canopy bow',[arc(y+.21*cos(t*pi/64) if y<-4.2 and y>-5 else y,t*pi/64,.012 if m!='metal' else .045) for t in range(-32,33)],r,m)
for s in [-1,1]:
    for ang,r,m in [(1.515,.072,'dark'),(1.42,.022,'gold'),(1.60,.046,'pearl')]:
        line('Cockpit sill',[arc(-6.21+i*.08,s*ang) for i in range(105)],r,m)
    line('Windscreen edge',[arc(-6.21+i*.058,s*(.44+.59*i/37),.012) for i in range(38)],.025,'dark')
# wing panels
for s,side in [(-1,'Port'),(1,'Starboard')]:
    collection('03    '+side+'    /    Swept planes')
    def wing(x,y,z=0):return (s*x,y,.29-.054*(x-3)+z)
    def wp(name,pts,top,thick,m,b=.015):
        return panel(name,pts,lambda x,y,z:wing(x,y,z+top),thick,m,b)
    wp('Main spar',[(1,-.54),(2.83,-.54),(7.34,3.95),(7.34,5.35),(5.59,5.18),(4.91,4.72),(1,4.78)],-.11,.32,'dark',.046)
    wp('Engine bearer',[(.82,-2.85),(1.31,-2.38),(1.49,-1.51),(2.34,-.53),(2.26,4.08),(1.2,5.32),(.82,5.32)],.07,.81,'pearl',.09)
    wp('Leading ceramic',[(3.02,-.74),(7.31,3.90),(7.31,4.37),(6.94,4.29),(3.07,.45)],-.031,.30,'metal',.043)
    wp('Flight surface',[(3.1,-.45),(7.26,4.06),(7.26,5.21),(5.61,5.06),(4.98,4.64),(3.12,4.64)],-.04,.25,'white',.03)
    for x1,x2,key in [(3.14,4.22,'white'),(4.25,5.72,'white'),(5.75,5.87,'orange'),(5.9,6.035,'white'),(6.064,6.77,'orange'),(6.8,7.29,'pearl')]:
        lead=lambda x:1.081*(x-3.1)-.44
        back=lambda x:3.81+.20*max(0,x-4.22)
        wp('Wing skin',[(x1,lead(x1)),(x2,lead(x2)),(x2,back(x2)),(x1,back(x1))],.04,.118,key,.018)
    for x1,x2,b1,b2,m in [(3.18,4.95,4.78,4.78,'pearl'),(4.987,5.63,4.78,5.213,'metal'),(5.665,7.27,5.219,5.36,'dark')]:
        wp('Elevon',[(x1,back(x1)+.04),(x2,back(x2)+.04),(x2,b2),(x1,b1)],.012,.22,m,.024)
    wp('Sweep stripe',[(3.49,.72),(5.72,3.134),(5.72,3.33),(3.49,.916)],.052,.02,'orange',.003)
    # swept twin canted rudders
    def fin(y,z,d):return (s*(2.47+.43*(z-1)+d),y,z)
    def fp(name,pts,th,m,b=.015):
        return panel(name,pts,lambda y,z,d:fin(y,z,d+th),th*2,m,b)
    fp('Tail root',[(1.05,.91),(1.65,1.48),(3.99,1.43),(4.62,.91)],.22,'dark',.044)
    fp('Canted stabilizer',[(1.46,1.21),(4.99,3.97),(5.96,3.97),(4.43,1.18)],.095,'white',.033)
    fp('Rudder',[(3.63,1.26),(5.19,3.55),(5.79,3.55),(4.53,1.26)],.105,'dark',.015)
    fp('Fin flash',[(4.206,3.32),(4.978,3.94),(5.99,3.94),(5.65,3.32)],.113,'orange')
    fp('Edge cap',[(4.989,3.95),(5.114,4.05),(6.02,4.05),(5.99,3.95)],.11,'dark')
    fp('Fin pinstripe',[(3.91,3.09),(4.04,3.192),(5.57,3.192),(5.518,3.09)],.115,'orange')
    # wing tip light pods
    def rail(y,w,h):
        x=7.25
        return [wing(x+w*i,y,h*j-.076) for i,j in [(-.62,1),(.62,1),(1,.55),(1,-.55),(.62,-1),(-.62,-1),(-1,-.55),(-1,.55)]]
    for a,b,c,d,e,f,m in [(2.06,.074,.09,3.26,.19,.20,'metal'),(3.28,.19,.20,3.64,.22,.226,'orange'),(3.65,.22,.226,4.937,.216,.225,'white'),(4.95,.215,.223,5.67,.15,.15,'dark')]:
        loft('Navigation boom',[rail(a,b,c),rail(d,e,f)],m,.024)
    cyl('Optic shroud',wing(7.25,2.11,-.076),.085,.48,'dark',bevel=.01)
    cyl('Optic',wing(7.25,1.84,-.076),.061,.087,'ice',bevel=.01)
    box('Navigation light',wing(7.466,4.31,-.076),(.035,.48,.104),'green' if s==1 else 'red',.015)
collection('04    Flight systems')
box('Power bay',(0,3.45,.795),(1.38,2.86,.32),'dark',.085)
for i in range(11):
    box('Radiator',(0,2.32+i*.213,1.00-i*.011),(1.2,.132,.125),'metal',.022,(.33,0,0))
for s in (-1,1):
    box('Heat pipe',(s*.69,3.54,.896),(.076,2.71,.12),'gold',.03)
    box('Actuator shroud',(s*.96,3.328,.71),(.392,3.32,.36),'white',.075)
exec(open('work/detail.py').read())
look.lighting()
look.space()
a=look.camera('01    /    Kestrel',(22,-19,14),(1.18,-.18,1.10),55,-6)
b=look.camera('02    /    Ion drives',(14,24,10),(-.57,.38,-.34),54,-5)
sc=k.sc
sc.render.compositor_device="CPU"
sc.camera=a
look.view(a,(.68,-.4,.78),19.6)
bpy.context.preferences.filepaths.save_version=0
exec(open('work/flight.py').read())
