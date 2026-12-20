"""Trace the university's published illustrated map into manufacturing geometry.
Coordinates below refer to reference/map.png (1599 x 919 pixels).
All manufacturing artwork is vector geometry; no raster is sent to the fab.
"""
from pathlib import Path
import math,json,uuid,zipfile,shutil
from collections import defaultdict
from PIL import Image,ImageDraw,ImageFilter
from shapely.geometry import Polygon,LineString,Point,box,GeometryCollection
from shapely.ops import unary_union,split
from shapely import affinity
from fontTools.ttLib import TTFont
from fontTools.pens.basePen import BasePen

ROOT=Path(__file__).parent
OUT=ROOT/'output'; OUT.mkdir(exist_ok=True)
W,H=100.,70.
FONT=TTFont(r'C:\Windows\Fonts\simhei.ttf')
GLYPHS=FONT.getGlyphSet(); CMAP=FONT.getBestCmap(); UPM=FONT['head'].unitsPerEm
layers=defaultdict(list); labels=[]; text_geometries=defaultdict(list)

def polys(g):
    if g.is_empty:return []
    if g.geom_type=='Polygon':return [g]
    return [p for s in g.geoms for p in polys(s)]

class FlatPen(BasePen):
    def __init__(self):super().__init__(GLYPHS);self.rings=[];self.cur=[]
    def _moveTo(self,p):self.cur=[p]
    def _lineTo(self,p):self.cur.append(p)
    def _qCurveToOne(self,p1,p2):
        p0=self.cur[-1]
        for i in range(1,9):
            t=i/8;self.cur.append(tuple((1-t)**2*p0[j]+2*(1-t)*t*p1[j]+t*t*p2[j] for j in (0,1)))
    def _curveToOne(self,p1,p2,p3):
        p0=self.cur[-1]
        for i in range(1,13):
            t=i/12;self.cur.append(tuple((1-t)**3*p0[j]+3*(1-t)**2*t*p1[j]+3*(1-t)*t*t*p2[j]+t**3*p3[j] for j in (0,1)))
    def _closePath(self):
        if len(self.cur)>2:self.rings.append(self.cur)
        self.cur=[]
    def _endPath(self):self._closePath()

def textshape(text,x,y,h,align='left'):
    pieces=[];cursor=0
    for ch in text:
        name=CMAP.get(ord(ch))
        if name is None:raise ValueError('Missing font character '+ch)
        pen=FlatPen();GLYPHS[name].draw(pen);g=GeometryCollection()
        for ring in pen.rings:
            p=Polygon(ring).buffer(0)
            g=g.symmetric_difference(p)
        pieces.append(affinity.translate(g,xoff=cursor));cursor+=GLYPHS[name].width
    g=unary_union(pieces)
    if g.is_empty:return g
    g=affinity.scale(g,xfact=h/UPM,yfact=-h/UPM,origin=(0,0))
    minx,miny,maxx,maxy=g.bounds
    dx=x-minx-(maxx-minx)*(0.5 if align=='center' else 1 if align=='right' else 0)
    return affinity.translate(g,xoff=dx,yoff=y-miny)

def add(g,layer='F.Cu'):
    if not g.is_empty:layers[layer].append(g.buffer(0))
def line(points,w=.24,layer='F.Cu',closed=False):
    if closed:points=points+[points[0]]
    add(LineString(points).buffer(w/2,join_style=1,cap_style=1,quad_segs=4),layer)
def txt(t,x,y,h=1.65,side='F',align='left',cut=True):
    # Reinforce small labels for conventional white silkscreen printing.
    h=max(h,1.5)
    g=textshape(t,x,y,h,align).buffer(.05,join_style=2)
    add(g,side+'.SilkS')
    text_geometries[side].append(g)
    if cut:labels.append((side,box(*g.bounds).buffer(.25)))
def mp(x,y):return (7+(x-180)*.066,13.5+(y-60)*.058)
def ml(points,w=.7,layer='F.Cu',closed=False):line([mp(*p) for p in points],w,layer,closed)
def chip(x,y,w,h,angle=0,rows=4):
    cx,cy=mp(x,y); w*=.066;h*=.058
    keep=affinity.translate(affinity.rotate(box(-w/2-.38,-h/2-.38,w/2+.38,h/2+.38),angle,origin=(0,0)),cx,cy)
    layers['F.Cu']=[g.difference(keep) for g in layers['F.Cu']]
    frame=box(-w/2,-h/2,w/2,h/2).boundary.buffer(.12,join_style=2)
    pins=[]
    n=max(2,int(w/.65));m=max(2,int(h/.65))
    for i in range(n):
        q=-w/2+(i+.5)*w/n
        for s in (-1,1):pins.append(box(q-.14,s*h/2-.14,q+.14,s*h/2+.14).buffer(.07,join_style=2))
    for i in range(m):
        q=-h/2+(i+.5)*h/m
        for s in (-1,1):pins.append(box(s*w/2-.14,q-.14,s*w/2+.14,q+.14).buffer(.07,join_style=2))
    # Leads are exposed metal; core edge is white silkscreen with a central die.
    for g in pins:add(affinity.translate(affinity.rotate(g,angle,origin=(0,0)),cx,cy))
    inner=box(-w/2+.42,-h/2+.42,w/2-.42,h/2-.42)
    if inner.area>0:add(affinity.translate(affinity.rotate(inner,angle,origin=(0,0)),cx,cy))
def dorm(x,y,nx,ny,dx=29,dy=25):
    for i in range(nx):
        for j in range(ny):
            cx,cy=mp(x+i*dx,y+j*dy)
            q=box(cx-.62,cy-.38,cx+.62,cy+.38)
            add(q.boundary.buffer(.105,join_style=2))
def stadium(x,y,w,h):
    cx,cy=mp(x,y);w*=.066;h*=.058
    outer=box(cx-w/2+.9,cy-h/2+.9,cx+w/2-.9,cy+h/2-.9).buffer(.9,quad_segs=12)
    inner=outer.buffer(-.47)
    add(outer.difference(inner))
    add(inner.buffer(-.45).boundary.buffer(.08),'F.SilkS')
    line([(cx-w/2+.95,cy),(cx+w/2-.95,cy)],.16,'F.SilkS')
    add(Point(cx,cy).buffer(.55,quad_segs=20).boundary.buffer(.08),'F.SilkS')
    for sign in (-1,1):
        yy=cy+sign*(h/2-1.1)
        line([(cx-.8,yy),(cx-.8,yy-sign*1.05),(cx+.8,yy-sign*1.05),(cx+.8,yy)],.16,'F.SilkS')

# Card structure.
board=box(3,3,W-3,H-3).buffer(3,quad_segs=24)
hole=Point(4.8,4.8).buffer(1.5,quad_segs=48)
physical=board.difference(hole)
line([(10.5,11),(94.5,11)],.24)
txt('穷究于理，成就于工',10.5,2.0,2.3,cut=False)
txt('机甲恐龙战队',10.5,5.0,2.0,cut=False)
txt('客访.秋霁.暮梧',10.5,7.8,1.7,cut=False)
txt('成都理工大学',54,3.5,3.2,align='center',cut=False)
txt('CHENGDU UNIVERSITY OF TECHNOLOGY',54,8.0,1.5,align='center',cut=False)
txt('校园地图卡',94.0,4.4,2.1,align='right',cut=False)
txt('成都校区 · CDUT',94.0,8.0,1.45,align='right',cut=False)
line([(5,63.6),(95,63.6)],.24)
txt('穷究于理 · 成就于工',5,65.2,2.05,cut=False)
txt('CAMPUS CIRCUIT / 01',95,65.7,1.3,align='right',cut=False)

# Illustrated campus outline: manually traced from the official PDF.
boundary=[(181,576),(312,401),(451,229),(578,197),(696,169),(721,83),(818,89),(829,172),(921,163),(932,87),(1006,43),(1115,52),(1238,167),(1304,183),(1306,55),(1443,55),(1441,389),(1322,394),(1278,473),(1203,523),(1218,617),(1070,628),(910,666),(783,735),(530,843),(407,748)]
ml(boundary,.23,'F.SilkS',True)

# Main circulation and bridging paths. Absolute positions follow the source map.
roads=[
([(455,242),(407,332),(354,420),(379,520),(427,645),(480,685),(556,665),(661,629),(786,580),(902,535),(1033,520),(1189,504),(1275,448),(1312,373),(1315,218)],.80),
([(360,423),(455,376),(576,324),(697,281),(817,278),(923,290)],.70),
([(458,235),(573,207),(692,187),(825,195),(931,192),(1017,218),(1062,227),(1150,205),(1307,211)],.72),
([(942,194),(960,290),(958,412),(970,518)],.63),
([(427,646),(484,797)],.55),
([(560,663),(590,763)],.55),
([(693,188),(712,286),(733,395),(757,490),(782,578)],.50),
([(420,520),(502,538),(618,504),(724,478)],.50),
([(1048,229),(1005,278),(1008,361),(1030,383),(1080,370),(1166,370),(1231,339)],.48),
([(1029,384),(1058,478),(1066,515)],.45),
([(919,296),(904,390),(835,417),(813,516),(786,580)],.48),
([(536,336),(525,293),(562,251),(578,207)],.45),
([(612,311),(650,404),(683,482)],.45),
([(285,540),(344,539),(379,520)],.75),
]
for p,w in roads:ml(p,w)

# Shahe channel and Yanhu lake, shown with parallel contours and wave hatching.
river=[(697,68),(689,168),(702,253),(723,359),(742,450),(763,545),(775,639),(762,717)]
river_geom=LineString([mp(*p) for p in river]).buffer(.55,quad_segs=6)
add(river_geom.boundary.buffer(.09),'F.SilkS')
lake=Polygon([mp(*p) for p in [(452,455),(470,427),(510,426),(538,413),(574,415),(599,438),(583,467),(540,479),(518,499),(483,486),(453,482)]])
add(lake.boundary.buffer(.12))
for y in [35.1,35.8,36.5,37.2]:
    g=LineString([(23,y),(36,y-.2)]).buffer(.075).intersection(lake.buffer(-.25))
    add(g,'F.SilkS')

# Teaching/research blocks and dining halls (positions traced, footprints stylized).
for a in [
 (334,551,62,40,-16),(431,617,45,72,14),(399,497,50,34,-16),
 (395,450,36,28,-14),(346,401,49,47,-14),(540,716,52,51,16),
 (495,511,56,52,-12),(453,407,72,30,-16),(564,360,45,39,-16),
 (528,315,76,56,-16),(500,251,45,37,-16),(559,252,35,28,-16),
 (611,237,46,30,-16),(661,231,30,44,-10),(661,351,52,83,-15),
 (853,477,69,48,0),(960,544,53,33,0),(880,241,65,37,-8),
 (787,134,55,66,0),(901,150,48,38,-10),(1023,116,75,70,0),
 (1103,118,63,57,7),(1180,145,76,57,40),(1129,278,90,85,18),
 (1162,557,58,42,0),(1190,611,58,42,0),(1372,234,83,38,0),
 (607,465,55,28,-12),(459,361,35,25,-12),(730,452,31,32,-10)]:chip(*a)
dorm(620,665,3,3,35,24)
dorm(844,581,5,3,31,24)
dorm(1345,89,3,4,32,27)
dorm(1345,303,3,3,32,27)
dorm(794,221,3,2,29,25)
dorm(854,326,3,3,28,26)
dorm(490,568,4,2,48,31)
stadium(363,640,76,128)
stadium(1254,309,77,163)

# Court arrays.
for x,y,nx,ny in [(435,744,3,3),(1108,572,2,3)]:
    for i in range(nx):
        for j in range(ny):
            cx,cy=mp(x+20*i,y+26*j)
            r=box(cx-.5,cy-.6,cx+.5,cy+.6)
            add(r.boundary.buffer(.085),'F.SilkS')
            line([(cx-.5,cy),(cx+.5,cy)],.15,'F.SilkS')

# Open parkland: a few sparse contours rather than invented buildings.
for p in [[(1010,404),(1055,417),(1118,401),(1179,408)],[(1004,434),(1059,446),(1129,433),(1175,442)],[(1025,467),(1080,481),(1138,472)]]:
    ml(p,.16,'F.SilkS')

# Landmark names are deliberately fewer/larger than on the source map.
for t,x,y,h in [
 ('正门',185,532,1.85),('芙蓉食堂',278,367,1.65),('行政楼',417,377,1.65),
 ('砚湖',491,437,2.0),('西区运动场',228,696,1.65),('银杏餐厅',491,766,1.65),
 ('银杏园',646,747,1.7),('机电工程学院',757,89,1.6),('东区教学楼',968,72,1.65),
 ('东区图书馆',1065,338,1.8),('东区运动场',1183,417,1.65),('香樟园',1341,178,1.6),
 ('珙桐园',850,657,1.65),('松林园',1113,654,1.65),('银杏路',618,589,1.5)]:
    xx,yy=mp(x,y);txt(t,xx,yy,h)

# Compact map note / legend in the natural lower-right whitespace.
txt('校道',76,55.5,1.6);line([(72.4,56.2),(74.8,56.2)],.55)
txt('建筑',88,55.5,1.6);add(box(84.5,55.6,86.2,56.8).boundary.buffer(.12))
txt('依校园平面图示意绘制',72.4,59.0,1.3)

# Back: a geological crystal with contour strata and CDUT lettermark.
for inset in (2.5,3.5):
    q=box(inset+2,inset+2,W-inset-2,H-inset-2).buffer(2,quad_segs=16)
    add(q.boundary.buffer(.105),'B.Cu')
crystal=[(42,16),(50,10),(58,16),(60,34),(50,43),(40,34)]
line(crystal,.48,'B.Cu',True)
for p in [[(50,10),(50,43)],[(42,16),(50,21),(58,16)],[(40,34),(50,29),(60,34)],[(42,16),(50,29),(58,16)]]:line(p,.30,'B.Cu')
for i in range(5):
    y=29+i*2.1
    line([(10,y+3),(19,y),(28,y+3),(35,y+1)],.23,'B.Cu')
    line([(65,y+1),(73,y-1),(83,y+2),(90,y)],.23,'B.Cu')
txt('CDUT',50,45.2,7.7,'B','center')
txt('穷究于理   成就于工',50,55.1,3.0,'B','center')
txt('CHENGDU UNIVERSITY OF TECHNOLOGY',50,61.4,1.65,'B','center')
txt('成都理工大学 · 校园地图纪念卡',50,5.5,2.0,'B','center')

# Resolve each physical layer. Silk avoids every mask opening by >=0.20 mm.
G={k:unary_union(v).buffer(0) for k,v in layers.items()}
for side in ('F','B'):
    knock=unary_union([g for s,g in labels if s==side])
    sidehole=hole if side=='F' else affinity.scale(hole,xfact=-1,yfact=1,origin=(W/2,0))
    G[side+'.Cu']=G[side+'.Cu'].difference(knock).difference(sidehole.buffer(.6)).intersection(board.buffer(-.75))
    G[side+'.Mask']=G[side+'.Cu'].buffer(.05,join_style=1,quad_segs=4)
    G[side+'.SilkS']=G[side+'.SilkS'].difference(knock).union(unary_union(text_geometries[side])).difference(G[side+'.Mask'].buffer(.20)).difference(sidehole.buffer(.6)).intersection(board.buffer(-.75))

def pathdata(g):
    arr=[]
    for p in polys(g):
        for r in [p.exterior,*p.interiors]:
            c=list(r.coords);arr.append('M'+' L'.join(f'{x:.4f},{y:.4f}' for x,y in c)+' Z')
    return ' '.join(arr)

def svg(side):
    color={'Cu':'#d6ad73','SilkS':'#eee8d9'}
    body=physical if side=='F' else affinity.scale(physical,xfact=-1,yfact=1,origin=(W/2,0))
    bits=[f'<svg xmlns="http://www.w3.org/2000/svg" width="100mm" height="70mm" viewBox="0 0 100 70">',f'<path d="{pathdata(body)}" fill="#10282e" fill-rule="evenodd"/>']
    for suffix in ('Cu','SilkS'):bits.append(f'<path d="{pathdata(G[side+"."+suffix])}" fill="{color[suffix]}" fill-rule="evenodd"/>')
    bits.append('</svg>');return '\n'.join(bits)
for side,name in [('F','front'),('B','back')]:
    (OUT/f'{name}.svg').write_text(svg(side),encoding='utf8')

def drawgeom(draw,g,fill,scale,offset=(0,0)):
    conv=lambda c:[(int((x+offset[0])*scale),int((y+offset[1])*scale)) for x,y in c]
    # Draw each polygon into a mask so holes never erase previous disjoint polygons.
    mask=Image.new('L',draw.im.size,0);d=ImageDraw.Draw(mask)
    for p in polys(g):
        d.polygon(conv(p.exterior.coords),fill=255)
        for r in p.interiors:d.polygon(conv(r.coords),fill=0)
    return mask

def render(side,scale=18):
    im=Image.new('RGB',(int(W*scale),int(H*scale)), '#e8e3d9')
    body=physical if side=='F' else affinity.scale(physical,xfact=-1,yfact=1,origin=(W/2,0))
    for geo,col in [(body,'#10282e'),(G[side+'.Cu'],'#d6ad73'),(G[side+'.SilkS'],'#eee8d9')]:
        mask=drawgeom(ImageDraw.Draw(im),geo,col,scale);im.paste(col,mask=mask)
    return im
front=render('F');back=render('B');front.save(OUT/'front.png');back.save(OUT/'back.png')
sheet=Image.new('RGB',(2200,1730),'#eee9df')
for im,pos in [(front.resize((1800,1260)),(200,120))]:sheet.paste(im,pos)
from PIL import ImageFont
ft=ImageFont.truetype(r'C:\Windows\Fonts\simhei.ttf',37)
d=ImageDraw.Draw(sheet);d.text((200,1450),'成都理工大学 · 校园地图 PCB 纪念卡',font=ft,fill='#173037')
d.text((200,1520),'100 × 70 mm  /  双层板  /  深色阻焊 + 沉金 + 白色丝印',font=ImageFont.truetype(r'C:\Windows\Fonts\simhei.ttf',27),fill='#586868')
sheet.save(OUT/'preview.png')

# Gerber coordinates use the top-view manufacturing coordinate system. Back art
# is mirrored once, because the user-facing back SVG is a view from underneath.
fab={k:(affinity.scale(g,xfact=-1,yfact=1,origin=(W/2,0)) if k.startswith('B.') else g) for k,g in G.items()}

def noholes(p):
    if not p.interiors:return [p]
    ring=Polygon(p.interiors[0]);cx,cy=ring.representative_point().coords[0]
    pieces=split(p,LineString([(p.bounds[0]-1,cy),(p.bounds[2]+1,cy)]))
    out=[]
    for q in pieces.geoms:
        if q.area>1e-8:out.extend(noholes(q))
    return out

def gerber(g,function):
    s=['G04 CDUT campus card - vector artwork*','%FSLAX46Y46*%','%MOMM*%',f'%TF.FileFunction,{function}*%','%TF.FilePolarity,Positive*%','%ADD10C,0.010*%','D10*','G01*']
    def ring(r,dark):
        s.append('%LPD*%' if dark else '%LPC*%');s.append('G36*')
        for i,(x,y) in enumerate(r.coords):s.append(f'X{round(x*1e6)}Y{round((H-y)*1e6)}D{2 if i==0 else 1:02d}*')
        s.append('G37*')
    for p in polys(g):
        ring(p.exterior,True)
        for r in p.interiors:ring(r,False)
    s+=['%LPD*%','M02*'];return '\n'.join(s)+'\n'

gd=OUT/'gerber-reference';gd.mkdir(exist_ok=True)
exts={'F.Cu':('GTL','Copper,L1,Top'),'B.Cu':('GBL','Copper,L2,Bot'),'F.Mask':('GTS','Soldermask,Top'),'B.Mask':('GBS','Soldermask,Bot'),'F.SilkS':('GTO','Legend,Top'),'B.SilkS':('GBO','Legend,Bot')}
for k,(ext,fun) in exts.items():(gd/f'CDUT.{ext}').write_text(gerber(fab[k],fun),encoding='ascii')
outline=['G04 Board edge centerline*','%FSLAX46Y46*%','%MOMM*%','%TF.FileFunction,Profile,NP*%','%ADD10C,0.050*%','D10*','G01*']
for i,(x,y) in enumerate(board.exterior.coords):outline.append(f'X{round(x*1e6)}Y{round((H-y)*1e6)}D{2 if i==0 else 1:02d}*')
outline.append('M02*');(gd/'CDUT.GKO').write_text('\n'.join(outline)+'\n',encoding='ascii')
(gd/'CDUT-NPTH.DRL').write_text('M48\n;TYPE=NON_PLATED\nMETRIC,TZ\nT01C3.000\n%\nG90\nG05\nT01\nX4.800Y65.200\nM30\n',encoding='ascii')

# Portable, editable KiCad board; filled polygons are fractured only at holes.
k=['(kicad_pcb (version 20240108) (generator "cdut_card")','(general (thickness 1.6))','(paper "A4")','(layers (0 "F.Cu" signal) (31 "B.Cu" signal) (36 "B.SilkS" user "b.silkscreen") (37 "F.SilkS" user "f.silkscreen") (38 "B.Mask" user) (39 "F.Mask" user) (44 "Edge.Cuts" user))','(setup (pad_to_mask_clearance 0))','(net 0 "")']
simple={}
for layer,g in fab.items():
    simple[layer]=[q for p in polys(g) for q in noholes(p)]
    for p in simple[layer]:
        pts=' '.join(f'(xy {x+20:.5f} {y+20:.5f})' for x,y in list(p.exterior.coords)[:-1])
        k.append(f'(gr_poly (pts {pts}) (stroke (width 0) (type default)) (fill solid) (layer "{layer}") (uuid "{uuid.uuid4()}"))')
for a,b in zip(list(board.exterior.coords),list(board.exterior.coords)[1:]):
    k.append(f'(gr_line (start {a[0]+20:.5f} {a[1]+20:.5f}) (end {b[0]+20:.5f} {b[1]+20:.5f}) (stroke (width 0.05) (type default)) (layer "Edge.Cuts") (uuid "{uuid.uuid4()}"))')
k.append('(footprint "MountingHole:MountingHole_3mm" (layer "F.Cu") (at 24.8 24.8) (attr through_hole) (pad "" np_thru_hole circle (at 0 0) (size 3 3) (drill 3) (layers "*.Cu" "*.Mask")))')
k.append(')');(OUT/'CDUT-Campus-Card.kicad_pcb').write_text('\n'.join(k),encoding='utf8')

# Preserve geometry for the native EDA file writer and independent CAM checks.
data={k:[{'outer':list(p.exterior.coords),'holes':[list(r.coords) for r in p.interiors]} for p in polys(g)] for k,g in fab.items()}
data['outline']=list(board.exterior.coords);data['hole']=[4.8,4.8,3.0]
(OUT/'geometry.json').write_text(json.dumps(data,separators=(',',':')),encoding='utf8')
native={k:[list(p.exterior.coords) for p in v] for k,v in simple.items()}
(OUT/'native-polygons.json').write_text(json.dumps(native,separators=(',',':')),encoding='utf8')
print(json.dumps({'layers':{k:{'area_mm2':round(g.area,3),'polygons':len(polys(g))} for k,g in fab.items()},'size_mm':[W,H],'native_polygons':sum(map(len,simple.values()))},ensure_ascii=False,indent=2))
