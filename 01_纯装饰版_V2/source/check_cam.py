from pathlib import Path
import json, warnings
from gerbonara import LayerStack
from shapely.geometry import Polygon,GeometryCollection,LineString,Point
from shapely.ops import unary_union
from shapely import affinity
from PIL import Image,ImageDraw
ROOT=Path(__file__).parent;OUT=ROOT/'output'
with warnings.catch_warnings(record=True) as ww:
 warnings.simplefilter('always');stack=LayerStack.open(OUT/'gerber')
expected=json.loads((OUT/'geometry.json').read_text())
mapping={'F.Cu':('top','copper'),'B.Cu':('bottom','copper'),'F.Mask':('top','mask'),'B.Mask':('bottom','mask'),'F.SilkS':('top','silk'),'B.SilkS':('bottom','silk')}
actual={};report={'parser_warnings':[str(w.message) for w in ww],'layers':{}}
for k,key in mapping.items():
 layer=stack.graphic_layers[key];dark=[];g=GeometryCollection()
 for o in layer.objects:
  assert hasattr(o,'outline'),f'Unexpected object {type(o)}'
  assert all(c is None for c in o.arc_centers),'Unexpected arc'
  p=Polygon(o.outline).buffer(0)
  if o.polarity_dark:dark.append(p)
  else:
   g=g.union(unary_union(dark)).difference(p);dark=[]
 g=g.union(unary_union(dark));g=affinity.scale(g,xfact=1,yfact=-1,origin=(0,35))
 exp=unary_union([Polygon(p['outer'],p['holes']) for p in expected[k]])
 error=g.symmetric_difference(exp).area
 assert error<.01,(k,error)
 actual[k]=g
 report['layers'][k]={'objects':len(layer.objects),'area_mm2':round(g.area,6),'geometry_difference_mm2':round(error,8),'matched':True}
outline=stack.graphic_layers[('mechanical','outline')]
pts=[]
for o in outline.objects:
 pts += [(o.x1,o.y1),(o.x2,o.y2)]
assert max(x for x,y in pts)-min(x for x,y in pts)==100
assert max(y for x,y in pts)-min(y for x,y in pts)==70
drills=[o for layer in stack.drill_layers for o in layer.objects]
assert len(drills)==1
d=drills[0];assert abs(d.x-4.8)<1e-5 and abs(d.y-65.2)<1e-5
assert abs(d.tool.diameter-3)<1e-5
report['board']={'size_mm':[100,70],'npth_count':1,'npth_diameter_mm':d.tool.diameter,'npth_center_mm':[d.x,d.y]}
hole=Point(4.8,4.8).buffer(1.5,resolution=64)
for side in ('F','B'):
 copper,mask,silk=[actual[side+'.'+k] for k in ('Cu','Mask','SilkS')]
 assert copper.difference(mask).area<1e-6
 assert copper.intersection(hole.buffer(.59)).area<1e-6
 assert silk.intersection(mask).area<1e-6
 report[side]={'copper_to_hole_mm':round(copper.distance(hole),4),'silk_to_opening_mm':round(silk.distance(mask),4)}
for side in ('top','bottom'):(OUT/f'CAM-{side}.svg').write_text(str(stack.to_pretty_svg(side=side)),encoding='utf8')
report['passed']=True
(OUT/'CAM-validation.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf8')
# Re-render the exported data, including the single mirrored backside view.
outline_body=Polygon(expected['outline']).difference(hole)
for side,name in [('F','front'),('B','back')]:
 image=Image.new('RGB',(2000,1400),'#e8e3d9')
 def render_shape(geo,color):
  if side=='B':geo=affinity.scale(geo,xfact=-1,yfact=1,origin=(50,0))
  mask=Image.new('L',image.size,0);draw=ImageDraw.Draw(mask)
  ps=[geo] if geo.geom_type=='Polygon' else list(geo.geoms)
  for p in ps:
   if p.geom_type!='Polygon':continue
   draw.polygon([(round(x*20),round(y*20)) for x,y in p.exterior.coords],fill=255)
   for ring in p.interiors:draw.polygon([(round(x*20),round(y*20)) for x,y in ring.coords],fill=0)
  image.paste(color,mask=mask)
 render_shape(outline_body,'#10282e')
 render_shape(actual[side+'.Cu'],'#d6ad73')
 render_shape(actual[side+'.SilkS'],'#eee8d9')
 image.save(OUT/f'CAM-{name}.png')
print(json.dumps(report,ensure_ascii=False,indent=2))
