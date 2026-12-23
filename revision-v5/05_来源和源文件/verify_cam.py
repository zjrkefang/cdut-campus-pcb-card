"""Verify exported manufacturing layers against the intended physical layout."""
from design import *
from gerbonara import LayerStack
from gerbonara.graphic_primitives import Circle,Line
import warnings,hashlib

with warnings.catch_warnings(record=True) as ww:
    warnings.simplefilter('always');stack=LayerStack.open(OUT/'gerber')
def primitive(p):
    if isinstance(p,Circle):return Point(p.x,p.y).buffer(p.r,quad_segs=64)
    if isinstance(p,Line):return LineString([(p.x1,p.y1),(p.x2,p.y2)]).buffer(p.width/2,quad_segs=64)
    return Polygon(p.to_arc_poly().approximate_arcs(max_error=.00005).outline).buffer(0)
def layergeo(layer):
    if layer is None:return GeometryCollection()
    g=GeometryCollection();dark=[]
    for o in layer.objects:
        for p in o.to_primitives():
            q=primitive(p)
            if p.polarity_dark:dark.append(q)
            else:g=g.union(unary_union(dark)).difference(q);dark=[]
    return affinity.scale(g.union(unary_union(dark)),xfact=1,yfact=-1,origin=(0,35))
g=load_geometry();expect={};actual={};rep=dict(layers={},parser_warnings=[str(w.message) for w in ww])
top=[];bottom=[];paste=[]
for p in parts:
    for q in p['pads']:
        r=box(q['gx']-q['w']/2,q['gy']-q['h']/2,q['gx']+q['w']/2,q['gy']+q['h']/2);top.append(r)
        if not p.get('printed') and not p.get('dnp'):paste.append(r)
for a,b in zip(COIL,COIL[1:]):top.append(LineString([a,b]).buffer(COIL_WIDTH/2,quad_segs=64))
for r in routes:
    for a,b in zip(r['points'],r['points'][1:]):(top if r['layer']==0 else bottom).append(LineString([a,b]).buffer(r['width']/2,quad_segs=64))
for v in vias:
    for ls in [top,bottom]:ls.append(Point(v['x'],v['y']).buffer(v['diameter']/2,quad_segs=64))
expect={'F.Cu':unary_union(top),'B.Cu':unary_union(bottom),'F.Mask':g['mask'],'B.Mask':GeometryCollection(),'F.SilkS':g['front'],'B.SilkS':g['back'],'F.Paste':unary_union(paste)}
for k,e in expect.items():
    side,suffix=k.split('.');ln={'Cu':'copper','Mask':'mask','SilkS':'silk','Paste':'paste'}[suffix]
    l=stack.graphic_layers.get(('top' if side=='F' else 'bottom',ln));a=layergeo(l);actual[k]=a
    err=a.symmetric_difference(e).area;haus=0 if a.is_empty and e.is_empty else a.hausdorff_distance(e)
    rep['layers'][k]=dict(objects=len(l.objects) if l else 0,area_mm2=a.area,difference_mm2=err,hausdorff_mm=haus)
    print(k,rep['layers'][k],flush=True)
    assert err<.06 and haus<.006,(k,err,haus)
outline=stack.graphic_layers[('mechanical','outline')]
xy=[(o.x1,o.y1) for o in outline.objects]+[(o.x2,o.y2) for o in outline.objects]
assert abs(max(x for x,y in xy)-min(x for x,y in xy)-100)<.0001
assert abs(max(y for x,y in xy)-min(y for x,y in xy)-70)<.0001
holes=[]
for l in stack.drill_layers:
    for o in l.objects:holes.append(dict(x=o.x,y=70-o.y,diameter=o.tool.diameter,plated=l.is_plated))
npth=[h for h in holes if not h['plated']];pth=[h for h in holes if h['plated']]
assert len(npth)==1 and abs(npth[0]['diameter']-3)<.0001 and abs(npth[0]['x']-4.8)<.0001 and abs(npth[0]['y']-4.8)<.0001,npth
assert len(pth)==len(vias),(len(pth),len(vias))
for v in vias:assert any(abs(h['x']-v['x'])<.0001 and abs(h['y']-v['y'])<.0001 and abs(h['diameter']-.3)<.0001 for h in pth)
for side in ['F','B']:
    a=actual[side+'.Cu'];assert a.distance(g['hole'])>.3
    assert actual[side+'.SilkS'].intersection(actual[side+'.Mask']).area<.00001
rep.update(passed=True,holes=holes,engineering_prototype=True,rf_performance_tested=False,
           source_zip_sha256=hashlib.sha256((OUT/'CDUT-V5-NFC-Light-ENGINEERING-Gerber.zip').read_bytes()).hexdigest())
(OUT/'CAM-validation.json').write_text(json.dumps(rep,ensure_ascii=False,indent=2),encoding='utf8')
# Render the actual exported layers, not just the intended design.
for side,name in [('F','front'),('B','back')]:
    im=Image.new('RGB',(2200,1540),'#eee9df')
    def draw(shape,col):
        if side=='B':shape=affinity.scale(shape,xfact=-1,yfact=1,origin=(50,0))
        m=Image.new('L',im.size);d=ImageDraw.Draw(m)
        for p in sorted(polys(shape),key=lambda p:Polygon(p.exterior).area,reverse=True):
            d.polygon([(round(x*22),round(y*22)) for x,y in p.exterior.coords],fill=255)
            for r in p.interiors:d.polygon([(round(x*22),round(y*22)) for x,y in r.coords],fill=0)
        im.paste(col,mask=m)
    draw(g['board'].difference(g['hole']),'#151d20');draw(actual[side+'.Cu'],'#22322d')
    draw(actual[side+'.Cu'].intersection(actual[side+'.Mask']),'#bdc7cd');draw(actual[side+'.SilkS'],'#eeeade')
    im.save(OUT/f'CAM-{name}.png')
print('CAM comparison passed')
