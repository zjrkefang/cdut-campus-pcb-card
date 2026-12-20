from pathlib import Path
import json,warnings,math
from gerbonara import LayerStack
from gerbonara.graphic_primitives import Line,Circle,Rectangle,ArcPoly
from shapely.geometry import Polygon,Point,LineString,GeometryCollection
from shapely.ops import unary_union
from shapely import affinity
from PIL import Image,ImageDraw
ROOT=Path(__file__).parent;OUT=ROOT/'output'
with warnings.catch_warnings(record=True) as ww:
 warnings.simplefilter('always');stack=LayerStack.open(OUT/'gerber')
expected=json.loads((OUT/'expected-cam.json').read_text());actual={};rep=dict(parser_warnings=[str(x.message) for x in ww],layers={})
def primitive(p):
 if isinstance(p,Circle):return Point(p.x,p.y).buffer(p.r,quad_segs=64)
 if isinstance(p,Line):return LineString([(p.x1,p.y1),(p.x2,p.y2)]).buffer(p.width/2,quad_segs=48)
 a=p.to_arc_poly().approximate_arcs(max_error=.00004);return Polygon(a.outline).buffer(0)
for k in expected:
 side,suf=k.split('.');key=('top' if side=='F' else 'bottom',{'Cu':'copper','Mask':'mask','SilkS':'silk','Paste':'paste'}[suf])
 if key not in stack.graphic_layers:
  assert not expected[k];continue
 layer=stack.graphic_layers[key];g=GeometryCollection();dark=[]
 for o in layer.objects:
  for p in o.to_primitives():
   geo=primitive(p)
   if p.polarity_dark:dark.append(geo)
   else:g=g.union(unary_union(dark)).difference(geo);dark=[]
 g=g.union(unary_union(dark));g=affinity.scale(g,xfact=1,yfact=-1,origin=(0,35));actual[k]=g
 exp=unary_union([Polygon(p['outer'],p['holes']) for p in expected[k]])
 err=g.symmetric_difference(exp).area;haus=g.hausdorff_distance(exp)
 rep['layers'][k]=dict(objects=len(layer.objects),area_mm2=g.area,difference_mm2=err,hausdorff_mm=haus)
 print(k,'area difference',round(err,5),'hausdorff',round(haus,6),flush=True)
 assert err<.20 and haus<.012,(k,err,haus)
npth=[];pth=[]
edge=stack.graphic_layers[('mechanical','outline')]
edgepts=[(getattr(o,'x1'),getattr(o,'y1')) for o in edge.objects]+[(getattr(o,'x2'),getattr(o,'y2')) for o in edge.objects]
assert abs(max(x for x,y in edgepts)-min(x for x,y in edgepts)-100)<.0001
assert abs(max(y for x,y in edgepts)-min(y for x,y in edgepts)-70)<.0001
rep['board_size_mm']=[100,70]
for l in stack.drill_layers:
 for d in l.objects:
  v=dict(x=d.x,y=70-d.y,diameter=d.tool.diameter)
  (pth if l.is_plated else npth).append(v)
assert len(npth)==1 and len(pth)==50,(len(npth),len(pth))
assert abs(npth[0]['diameter']-3)<1e-6
from design import parts,NFC,padgeo
R=json.loads((OUT/'routing.json').read_text());expectedholes=[dict(x=q['gx'],y=q['gy'],diameter=q['drill']) for p in parts for q in p['pads'] if q['drill']]+[dict(x=v['x'],y=v['y'],diameter=v['drill']) for v in R['vias']]
for d in expectedholes:assert any(max(abs(d[k]-h[k]) for k in d)<.0001 for h in pth),d
for side in ('F','B'):
 assert actual[side+'.Cu'].intersection(NFC).area<1e-8
 assert actual[side+'.SilkS'].intersection(actual[side+'.Mask']).area<1e-7
 rep[side]=dict(silk_to_opening_mm=actual[side+'.SilkS'].distance(actual[side+'.Mask']))
rep['drills']=dict(npth=npth,pth_count=len(pth),all_drills_matched=True)
rep['passed']=True
(OUT/'CAM-validation.json').write_text(json.dumps(rep,ensure_ascii=False,indent=2),encoding='utf8')
geom=json.loads((OUT/'geometry.json').read_text());body=Polygon(geom['outline']).difference(Point(4.8,4.8).buffer(1.5,quad_segs=64))
for side,name in [('F','front'),('B','back')]:
 im=Image.new('RGB',(2000,1400),'#e8e3d9')
 def draw(g,col):
  if side=='B':g=affinity.scale(g,xfact=-1,yfact=1,origin=(50,0))
  mask=Image.new('L',im.size);d=ImageDraw.Draw(mask)
  from artlib import polys
  for p in sorted(polys(g),key=lambda p:Polygon(p.exterior).area,reverse=True):
   d.polygon([(round(x*20),round(y*20)) for x,y in p.exterior.coords],fill=255)
   for ring in p.interiors:d.polygon([(round(x*20),round(y*20)) for x,y in ring.coords],fill=0)
  im.paste(col,mask=mask)
 draw(body,'#10282e');draw(actual[side+'.Cu'].intersection(actual[side+'.Mask']),'#d6ad73');draw(actual[side+'.SilkS'],'#eee8d9')
 for d in pth:draw(Point(d['x'],d['y']).buffer(d['diameter']/2,quad_segs=24),'#444f51')
 im.save(OUT/f'CAM-{name}.png')
 (OUT/f'CAM-{name}.svg').write_text(str(stack.to_pretty_svg(side='top' if side=='F' else 'bottom')),encoding='utf8')
print(json.dumps(rep,ensure_ascii=False,indent=2))
