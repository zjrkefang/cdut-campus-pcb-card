"""Independent verification and rendering of the EDA-exported production files."""
from pathlib import Path
import json,warnings,hashlib
from gerbonara import LayerStack
from gerbonara.graphic_primitives import Circle,Line
from shapely.geometry import Polygon,Point,LineString,GeometryCollection
from shapely.ops import unary_union
from shapely import affinity
from PIL import Image,ImageDraw
from artlib import polys
ROOT=Path(__file__).parent;OUT=ROOT/'output'
with warnings.catch_warnings(record=True) as ww:
    warnings.simplefilter('always');stack=LayerStack.open(OUT/'gerber')
expected=json.loads((OUT/'geometry.json').read_text(encoding='utf8'));actual={}
rep=dict(parser_warnings=[str(w.message) for w in ww],layers={})
mapping={'Cu':'copper','Mask':'mask','SilkS':'silk'}
def primitive(p):
    if isinstance(p,Circle):return Point(p.x,p.y).buffer(p.r,quad_segs=64)
    if isinstance(p,Line):return LineString([(p.x1,p.y1),(p.x2,p.y2)]).buffer(p.width/2,quad_segs=48)
    return Polygon(p.to_arc_poly().approximate_arcs(max_error=.00004).outline).buffer(0)
for side in ('F','B'):
    for suffix in ('Cu','Mask','SilkS'):
        k=side+'.'+suffix;layer=stack.graphic_layers[('top' if side=='F' else 'bottom',mapping[suffix])]
        g=GeometryCollection();dark=[]
        for o in layer.objects:
            for p in o.to_primitives():
                geo=primitive(p)
                if p.polarity_dark:dark.append(geo)
                else:g=g.union(unary_union(dark)).difference(geo);dark=[]
        g=g.union(unary_union(dark));g=affinity.scale(g,xfact=1,yfact=-1,origin=(0,35));actual[k]=g
        exp=unary_union([Polygon(p['outer'],p['holes']) for p in expected[k]])
        err=g.symmetric_difference(exp).area;haus=g.hausdorff_distance(exp)
        assert err<.05 and haus<.005,(k,err,haus)
        rep['layers'][k]=dict(objects=len(layer.objects),area_mm2=g.area,difference_mm2=err,hausdorff_mm=haus)
        print(k,'difference_mm2',round(err,6),'hausdorff_mm',round(haus,7),flush=True)
outline=stack.graphic_layers[('mechanical','outline')]
pts=[(getattr(o,'x1'),getattr(o,'y1')) for o in outline.objects]+[(getattr(o,'x2'),getattr(o,'y2')) for o in outline.objects]
assert abs(max(x for x,y in pts)-min(x for x,y in pts)-100)<.0001
assert abs(max(y for x,y in pts)-min(y for x,y in pts)-70)<.0001
holes=[]
for layer in stack.drill_layers:
    for o in layer.objects:
        assert not layer.is_plated,'Unexpected plated holes'
        holes.append(dict(x=o.x,y=70-o.y,diameter=o.tool.diameter))
assert len(holes)==1
assert abs(holes[0]['x']-4.8)<.0001 and abs(holes[0]['y']-4.8)<.0001 and abs(holes[0]['diameter']-3)<.0001
hole=Point(4.8,4.8).buffer(1.5,quad_segs=64)
n=expected['nfc'];nfc=Point(*n['center_front_mm']).buffer(n['copper_free_radius_mm'],quad_segs=128)
for side in ('F','B'):
    copper,mask,silk=[actual[side+'.'+suffix] for suffix in ('Cu','Mask','SilkS')]
    assert copper.intersection(nfc.buffer(-.0002)).area<1e-7
    assert copper.difference(mask).area<1e-7
    assert copper.distance(hole)>.599
    assert silk.intersection(mask).area<1e-7
    assert silk.distance(mask)>.199
    rep[side]=dict(nfc_copper_free=True,silk_to_opening_mm=silk.distance(mask),copper_to_hole_mm=copper.distance(hole))
rep.update(passed=True,board_size_mm=[100,70],drills=holes,plated_holes=0,production_zip_sha256=hashlib.sha256((OUT/'CDUT-V4-NFC-Gerber.zip').read_bytes()).hexdigest())
(OUT/'CAM-validation.json').write_text(json.dumps(rep,ensure_ascii=False,indent=2),encoding='utf8')
body=Polygon(expected['outline']).difference(hole)
for side,name in [('F','front'),('B','back')]:
    im=Image.new('RGB',(2200,1540),'#e8e3d9')
    def draw(g,col):
        if side=='B':g=affinity.scale(g,xfact=-1,yfact=1,origin=(50,0))
        m=Image.new('L',im.size);d=ImageDraw.Draw(m)
        for p in sorted(polys(g),key=lambda p:Polygon(p.exterior).area,reverse=True):
            d.polygon([(round(x*22),round(y*22)) for x,y in p.exterior.coords],fill=255)
            for r in p.interiors:d.polygon([(round(x*22),round(y*22)) for x,y in r.coords],fill=0)
        im.paste(col,mask=m)
    draw(body,'#10282e');draw(actual[side+'.Cu'],'#bec8ce');draw(actual[side+'.SilkS'],'#eee8d9')
    im.save(OUT/f'CAM-{name}.png')
    with warnings.catch_warnings():
        warnings.simplefilter('ignore')
        (OUT/f'CAM-{name}.svg').write_text(str(stack.to_pretty_svg(side='top' if side=='F' else 'bottom')),encoding='utf8')
print(json.dumps(rep,ensure_ascii=False,indent=2))
