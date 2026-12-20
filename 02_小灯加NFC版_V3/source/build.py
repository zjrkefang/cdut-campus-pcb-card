from design import *
from artlib import textshape,polys
from shapely.geometry import LineString,GeometryCollection
from shapely.ops import unary_union,triangulate,split
from PIL import Image,ImageDraw,ImageFont,ImageFilter
from collections import defaultdict
import json,math

R=json.loads((OUT/'routing.json').read_text());old=json.loads((ROOT/'reference/v2-geometry.json').read_text())
board=Polygon(old['outline']);hole=Point(4.8,4.8).buffer(1.5,quad_segs=40);physical=board.difference(hole)
art=defaultdict(list)
label_keep=[]
def add(g,k='F.Cu'):art[k].append(g)
def txt(t,x,y,h=1.5,k='F.SilkS',align='left'):
 g=textshape(t,x,y,h,align).buffer(.035,join_style=2);add(g,k);return g
def line(pts,w=.18,k='F.Cu'):add(LineString(pts).buffer(w/2,cap_style=1,join_style=1),k)
def oldg(k):return unary_union([Polygon(p['outer'],p['holes']) for p in old[k]])
for k in ('F.Cu','F.SilkS'):
 g=oldg(k).intersection(box(3,12,95,62)).difference(box(70,54,100,63))
 if k=='F.SilkS':
  oldlabels=[('正门',185,532,1.85),('芙蓉食堂',278,367,1.65),('行政楼',417,377,1.65),('砚湖',491,437,2.0),('西区运动场',228,696,1.65),('银杏餐厅',491,766,1.65),('银杏园',646,747,1.7),('机电工程学院',757,89,1.6),('东区教学楼',968,72,1.65),('东区图书馆',1065,338,1.8),('东区运动场',1183,417,1.65),('香樟园',1341,178,1.6),('珙桐园',850,657,1.65),('松林园',1113,654,1.65),('银杏路',618,589,1.5)]
  for t,x,y,h in oldlabels:
   xx=7+(x-180)*.066;yy=13.5+(y-60)*.058
   g=g.difference(box(*textshape(t,xx,yy,h).bounds).buffer(.18))
 g=affinity.translate(affinity.scale(g,xfact=.76,yfact=.90,origin=(0,0)),1.4,2)
 if 'Silk' in k:g=g.buffer(.025,join_style=2)
 add(g,k)

for t,x,y in [('正门',5.7,40),('西区运动场',7.5,47.3),('行政楼',13.0,26.5),('砚湖',26.6,34.5),('机电工程学院',33.4,13.8),('东区教学楼',45.3,13.7),('东区图书馆',48.0,30.7),('东区运动场',61.9,32.8),('松林园',59.0,45.5),('银杏园',30,51.3),('香樟园',65.5,20.2),('珙桐园',40.3,45.2)]:
 q=txt(t,x,y,1.45);label_keep.append(box(*q.bounds).buffer(.45))

txt('穷究于理，成就于工',9.0,2.0,2.0)
txt('机甲恐龙战队',9.0,5.0,1.75)
txt('客访.秋霁.暮梧',9.0,7.6,1.6)
txt('成都理工大学',55.0,2.6,2.55,align='center')
txt('CDUT / CAMPUS CIRCUIT',55.0,6.7,1.25,align='center')
txt('夜游成理',95,3.0,2.5,align='right')
txt('NIGHT WALK / 03',95,7.3,1.3,align='right')
line([(9,11),(96,11)],.20)
line([(73,13),(73,20)],.2)
txt('成都 · 二仙桥',85,14,1.8,align='center')
txt('8 地标 · RGB · NFC',85,17.8,1.25,align='center')

# RF region is white ink only; no copper on either layer.
c=(85.4,34.6)
add(Point(*c).buffer(11.5,quad_segs=64).boundary.buffer(.10),'F.SilkS')
txt('NFC',85.4,30.4,3.5,align='center')
txt('碰一碰',85.4,35.5,1.9,align='center')
txt('自定义校园入口',85.4,39.0,1.35,align='center')
txt('空白标签 / 手机写入',85.4,42.8,1.05,align='center')

txt('夜色点亮，每站皆是回忆',5,63.1,1.65)
txt('USB-C 5V',85.5,48.1,1.4,align='center')
txt('模式 / 长按关灯',52.0,55.6,1.1,align='center')
txt('下一站 / 亮度',65.0,55.6,1.1,align='center')
txt('CDUT / NIGHT WALK · V3',5,67.2,1.35)

# Restrained geological contour engraving on rear, in board top-view coordinates.
for i in range(7):
 pts=[(4+j*.8,33+i*3+1.5*math.sin(j*.12+i*.65)+.4*math.sin(j*.39)) for j in range(82)]
 line(pts,.12,'B.Cu')
def backtxt(t,x,y,h=1.5):
 g=textshape(t,x,y,h).buffer(.035,join_style=2)
 add(affinity.scale(g,xfact=-1,yfact=1,origin=(50,0)),'B.SilkS')
backtxt('夜游成理',7,7,4.0)
backtxt('LIGHT UP THE PLACES WE REMEMBER',7,13.8,1.5)
backtxt('穷究于理，成就于工',34,20,2.1)
backtxt('机甲恐龙战队',34,23.8,1.75)
backtxt('客访.秋霁.暮梧',34,27,1.65)
backtxt('USB-C 供电 · 八站彩灯 · 自定义 NFC',29,58,1.6)
backtxt('地图据学校公开示意图艺术化重绘',29,62,1.4)
backtxt('CDUT / CAMPUS CIRCUIT / 03',29,66,1.5)
add(Point(*c).buffer(11.2,quad_segs=64).boundary.buffer(.1),'B.SilkS')
g=textshape('贴 NFC 标签',14.6,33.2,1.7,'center')
add(affinity.scale(g,xfact=-1,yfact=1,origin=(50,0)),'B.SilkS')

metal={0:[],1:[]};pads={0:[],1:[]};bodies=[]
for p in parts:
 b=box(p['x']-p['body'][0]/2,p['y']-p['body'][1]/2,p['x']+p['body'][0]/2,p['y']+p['body'][1]/2)
 bodies.append(b)
 for q in p['pads']:
  g=padgeo(q);metal[0].append(g);pads[0].append(g)
  if q['drill']:metal[1].append(g);pads[1].append(g)
 # Designator outlines remain readable after assembly; detailed ref lookup is on drawing.
 if p['ref'] not in ('U1','S1','S2'):
  x=p['x'];y=p['y']-p['body'][1]/2-1.25
  txt(p['ref'],x,y,.95,align='center')
 if p['ref'].startswith('D'):
  # Pin 1 marker above-left, and fine package outline.
  add(Point(p['x']-2.4,p['y']-1.6).buffer(.18),'F.SilkS')
  add(b.boundary.buffer(.07),'F.SilkS')
for r in R['routes']:metal[r['layer']].append(LineString(r['points']).buffer(r['width']/2,quad_segs=96))
for v in R['vias']:
 for z in (0,1):metal[z].append(Point(v['x'],v['y']).buffer(.3,quad_segs=96))

G={};expected={};BODIES=unary_union(bodies)
for z,side in enumerate(('F','B')):
 m=unary_union(metal[z]);pd=unary_union(pads[z]);gold=unary_union(art[side+'.Cu'])
 # Active circuit is mask-covered. Decorative metal never touches functional nets.
 gold=gold.difference(m.buffer(.25)).difference(NFC).difference(hole.buffer(.65)).intersection(board.buffer(-.75))
 if side=='F':gold=gold.difference(BODIES.buffer(.35))
 if side=='F':gold=gold.difference(unary_union(label_keep))
 gold=unary_union([p for p in polys(gold) if p.area>.012]).simplify(.004,preserve_topology=True)
 mask=gold.buffer(.05,join_style=2).union(pd.buffer(.05,join_style=1,quad_segs=64))
 silk=unary_union(art[side+'.SilkS']).difference(mask.buffer(.20)).difference(hole.buffer(.65)).intersection(board.buffer(-.65))
 if side=='F':silk=silk.difference(BODIES.buffer(.12))
 G[side+'.Cu']=gold;G[side+'.Mask']=gold.buffer(.05,join_style=2);G[side+'.SilkS']=silk
 expected[side+'.Cu']=gold.union(m);expected[side+'.Mask']=mask;expected[side+'.SilkS']=silk
 expected[side+'.Paste']=unary_union([padgeo(q) for p in parts for q in p['pads'] if side=='F' and not q['drill']])

def serial(g):return [dict(outer=list(p.exterior.coords),holes=[list(r.coords) for r in p.interiors]) for p in polys(g)]
data={k:serial(g) for k,g in G.items()};data['outline']=list(board.exterior.coords);data['hole']=[4.8,4.8,3.0]
(OUT/'geometry.json').write_text(json.dumps(data,separators=(',',':')),encoding='utf8')
(OUT/'expected-cam.json').write_text(json.dumps({k:serial(g) for k,g in expected.items()},separators=(',',':')),encoding='utf8')

# Region tessellation preserves holes for the editor's single-contour fill primitives.
def noholes(g):
 out=[]
 for p in polys(g):
  if not p.interiors:out.append(list(p.exterior.coords));continue
  cy=Polygon(p.interiors[0]).representative_point().y
  pieces=split(p,LineString([(p.bounds[0]-1,cy),(p.bounds[2]+1,cy)]))
  for q in pieces.geoms:out.extend(noholes(q))
 return out
(OUT/'native-polygons.json').write_text(json.dumps({k:noholes(g) for k,g in G.items()},separators=(',',':')),encoding='utf8')

def render(assembled=False):
 scale=22;im=Image.new('RGB',(2200,1540),'#e8e3d9')
 def draw(g,col):
  mask=Image.new('L',im.size,0);d=ImageDraw.Draw(mask)
  for p in sorted(polys(g),key=lambda p:Polygon(p.exterior).area,reverse=True):
   d.polygon([(round(x*scale),round(y*scale)) for x,y in p.exterior.coords],fill=255)
   for ring in p.interiors:d.polygon([(round(x*scale),round(y*scale)) for x,y in ring.coords],fill=0)
  im.paste(col,mask=mask)
 draw(physical,'#10282e');draw(expected['F.Cu'].intersection(expected['F.Mask']),'#d6ad73');draw(G['F.SilkS'],'#eee8d9')
 if assembled:
  for p in parts:
   x,y=p['x'],p['y'];w,h=p['body'];b=box(x-w/2,y-h/2,x+w/2,y+h/2)
   if p['ref']=='U1':
    draw(b,'#214f58');draw(box(x-3.5,y-2.5,x+3.5,y+4.5),'#232a2d');draw(box(x-4.2,66,x+4.2,70),'#9faab1');draw(box(x-3.3,68.2,x+3.3,70),'#33373a')
    draw(textshape('XIAO',x,51.8,1.75,'center'),'#deded2')
   elif p['ref'].startswith('D'):
    draw(b,'#e5dfcc');draw(Point(x,y).buffer(1.0),'#b5c0bd');draw(Point(x,y).buffer(.64),'#70d2cb')
   elif p['ref'].startswith('S'):
    draw(b,'#b7c0c4');draw(box(x-2.2,y-1.5,x+2.2,y+1.5),'#202729')
   elif p['ref']=='U2':draw(b,'#333a3c');draw(Point(x-.4,y-.8).buffer(.15),'#b5bebc')
   else:
    draw(b,'#b9aa86' if p['ref'].startswith('C') else '#383d3b')
  # LED glow is illustrative only, never a fabricated layer.
  glow=Image.new('RGB',im.size,0);gd=ImageDraw.Draw(glow)
  for i,p in enumerate([p for p in parts if p['ref'].startswith('D')]):
   x,y=p['x']*scale,p['y']*scale;r=13
   gd.ellipse((x-r,y-r,x+r,y+r),fill=['#2bd6c4','#6ce8c2','#f4c578','#fc9a6e'][i%4])
  from PIL import ImageChops
  im=ImageChops.screen(im,glow.filter(ImageFilter.GaussianBlur(13)))
 im.save(OUT/('assembled-preview.png' if assembled else 'board-front.png'))
render();render(True)
print('art primitives',sum(len(noholes(g)) for g in G.values()))
