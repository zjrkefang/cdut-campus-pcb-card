"""V4: preserve campus artwork, remove all electronics, add passive NFC space."""
from pathlib import Path
import json,math
from collections import defaultdict
from shapely.geometry import Polygon,Point,LineString,box,GeometryCollection
from shapely.ops import unary_union,split
from shapely import affinity
from PIL import Image,ImageDraw,ImageFont
from artlib import polys,textshape

ROOT=Path(__file__).parent;OUT=ROOT/'output';OUT.mkdir(exist_ok=True)
BOARD_ID='a7e21654c4094d23'
TAG_CENTER=(86.5,50.8)  # coordinates viewed from front, in mm
TAG_DIAMETER=22.0
RF_RADIUS=12.2
NFC=Point(*TAG_CENTER).buffer(RF_RADIUS,quad_segs=128)
old=json.loads((ROOT/'reference/v2-geometry.json').read_text(encoding='utf8'))
board=Polygon(old['outline']);hole=Point(4.8,4.8).buffer(1.5,quad_segs=64)
physical=board.difference(hole)
art=defaultdict(list);textboxes=defaultdict(list)

def add(g,k):
    if not g.is_empty:art[k].append(g)
def oldg(k):return unary_union([Polygon(p['outer'],p['holes']) for p in old[k]])
def mirror(g):return affinity.scale(g,xfact=-1,yfact=1,origin=(50,0))
def txt(t,x,y,h=1.5,side='F',align='left'):
    g=textshape(t,x,y,h,align).buffer(.04,join_style=2)
    if side=='B':g=mirror(g)
    add(g,side+'.SilkS');textboxes[side].append(box(*g.bounds).buffer(.25));return g
def line(points,w=.2,side='F',silk=False):
    g=LineString(points).buffer(w/2,cap_style=1,join_style=1)
    if side=='B':g=mirror(g)
    add(g,side+('.SilkS' if silk else '.Cu'))

# Restore the full V2 map, without V3 component holes or circuit clearances.
# Only the obsolete legend is removed to fit the NFC marker in natural whitespace.
for k in ('F.Cu','F.SilkS'):
    g=oldg(k).difference(box(71.8,54.8,96.5,62.5))
    if k=='F.SilkS':g=g.difference(box(69,64.7,97,69.5))
    add(g,k)
txt('CAMPUS / NFC / 04',95,65.7,1.3,align='right')

add(Point(*TAG_CENTER).buffer(11.4,quad_segs=96).boundary.buffer(.10),'F.SilkS')
txt('NFC',86.5,44.2,2.9,align='center')
txt('碰一碰',86.5,49.2,1.8,align='center')
txt('空白 · 可写',86.5,53.3,1.3,align='center')
txt('标签贴背面',86.5,56.6,1.15,align='center')

# Back artwork is authored as viewed from the back, then mirrored once for fab.
txt('成都理工大学',8,7,3.1,'B')
txt('CAMPUS / CHENGDU',8,12.3,1.5,'B')
txt('穷究于理，成就于工',8,20.1,2.05,'B')
txt('机甲恐龙战队',8,24.2,1.8,'B')
txt('客访.秋霁.暮梧',8,27.7,1.7,'B')
crystal=[(68,14),(75,10),(82,14),(84,31),(75,37),(66,31),(68,14)]
line(crystal,.36,'B')
for pts in [[(75,10),(75,37)],[(68,14),(75,19),(82,14)],[(66,31),(75,26),(84,31)],[(68,14),(75,26),(82,14)]]:line(pts,.23,'B')
for i in range(5):
    pts=[(35+j*.85,37.4+i*2+1.2*math.sin(j*.14+i*.55)) for j in range(68)]
    line(pts,.16,'B')
line([(5,3),(95,3)],.20,'B');line([(5,66.4),(95,66.4)],.20,'B')
txt('把校园装进口袋',39,52,2.0,'B')
txt('无需供电 · 手机写入',39,56.3,1.5,'B')
txt('CDUT / CAMPUS NFC / V4',39,61,1.35,'B')
backc=(100-TAG_CENTER[0],TAG_CENTER[1])
add(Point(*TAG_CENTER).buffer(11.4,quad_segs=96).boundary.buffer(.10),'B.SilkS')
txt('NFC',backc[0],43.7,3.0,'B','center')
txt('空白可写标签',backc[0],49.1,1.45,'B','center')
txt('贴于此圈内',backc[0],53,1.4,'B','center')
txt('直径 ≤22mm',backc[0],56.8,1.35,'B','center')

G={}
for side in ('F','B'):
    copper=unary_union(art[side+'.Cu']).difference(NFC).difference(hole.buffer(.60))
    # All new lettering gets its own clear space in the decorative copper.
    copper=copper.difference(unary_union(textboxes[side])).intersection(board.buffer(-.75))
    copper=unary_union([p for p in polys(copper) if p.area>.008])
    mask=copper.buffer(.05,join_style=1,quad_segs=8)
    silk=unary_union(art[side+'.SilkS']).difference(mask.buffer(.20)).difference(hole.buffer(.60)).intersection(board.buffer(-.65))
    G[side+'.Cu']=copper;G[side+'.Mask']=mask;G[side+'.SilkS']=silk
    assert copper.intersection(NFC).area<1e-8
    assert copper.difference(mask).area<1e-8
    assert silk.intersection(mask).area<1e-8
    assert copper.distance(hole)>.59

def serial(g):return [dict(outer=list(p.exterior.coords),holes=[list(r.coords) for r in p.interiors]) for p in polys(g)]
data={k:serial(g) for k,g in G.items()}
data.update(outline=list(board.exterior.coords),hole=[4.8,4.8,3],nfc=dict(center_front_mm=TAG_CENTER,tag_diameter_max_mm=TAG_DIAMETER,copper_free_radius_mm=RF_RADIUS),thickness_mm=1.6)
(OUT/'geometry.json').write_text(json.dumps(data,separators=(',',':')),encoding='utf8')

def noholes(g):
    result=[]
    for p in polys(g):
        if not p.interiors:result.append(list(p.exterior.coords));continue
        cy=Polygon(p.interiors[0]).representative_point().y
        for q in split(p,LineString([(p.bounds[0]-1,cy),(p.bounds[2]+1,cy)])).geoms:result.extend(noholes(q))
    return result
(OUT/'native-polygons.json').write_text(json.dumps({k:noholes(g) for k,g in G.items()},separators=(',',':')),encoding='utf8')

def pathdata(g):
    return ' '.join('M'+' L'.join(f'{x:.5f},{y:.5f}' for x,y in r.coords)+' Z' for p in polys(g) for r in [p.exterior,*p.interiors])
def render(side,metal='silver'):
    gold='#d6ad73' if metal=='gold' else '#bec8ce';geo=lambda g:mirror(g) if side=='B' else g
    im=Image.new('RGB',(2200,1540),'#e8e3d9')
    def draw(g,col):
        m=Image.new('L',im.size,0);d=ImageDraw.Draw(m)
        for p in sorted(polys(geo(g)),key=lambda p:Polygon(p.exterior).area,reverse=True):
            d.polygon([(round(x*22),round(y*22)) for x,y in p.exterior.coords],fill=255)
            for r in p.interiors:d.polygon([(round(x*22),round(y*22)) for x,y in r.coords],fill=0)
        im.paste(col,mask=m)
    draw(physical,'#10282e');draw(G[side+'.Cu'],gold);draw(G[side+'.SilkS'],'#eee8d9')
    name=('front' if side=='F' else 'back')+'-'+metal
    im.save(OUT/(name+'.png'))
    bits=['<svg xmlns="http://www.w3.org/2000/svg" width="100mm" height="70mm" viewBox="0 0 100 70">']
    for g,col in [(physical,'#10282e'),(G[side+'.Cu'],gold),(G[side+'.SilkS'],'#eee8d9')]:bits.append(f'<path d="{pathdata(geo(g))}" fill="{col}" fill-rule="evenodd"/>')
    bits.append('</svg>');(OUT/(name+'.svg')).write_text('\n'.join(bits),encoding='utf8')
    return im
front=render('F');back=render('B');render('F','gold');render('B','gold')
sheet=Image.new('RGB',(2400,1980),'#eee9df');d=ImageDraw.Draw(sheet)
font=lambda sz:ImageFont.truetype(r'C:\Windows\Fonts\simhei.ttf',sz)
d.text((100,55),'成都理工大学 · 校园地图 NFC 纪念卡',font=font(42),fill='#173037')
d.text((100,119),'V4 无灯版｜无需焊接、供电或主控程序｜正反面示意',font=font(27),fill='#586868')
sheet.paste(front.resize((1210,847),Image.Resampling.LANCZOS),(90,220))
sheet.paste(back.resize((1210,847),Image.Resampling.LANCZOS),(1100,1010))
d.text((1430,400),'正面：校园地图',font=font(34),fill='#173037')
d.text((1430,465),'三行定制题字保留',font=font(27),fill='#586868')
d.text((1430,520),'不再有灯珠、主控和 USB',font=font(27),fill='#586868')
d.text((100,1290),'背面：NFC 贴纸位置',font=font(34),fill='#173037')
d.text((100,1355),'空白 NTAG213 成品贴纸另购',font=font(27),fill='#586868')
d.text((100,1410),'贴好后用手机写入网址',font=font(27),fill='#586868')
d.text((100,1870),'100 × 70 × 1.6 mm · 黑色阻焊 / 白色丝印 / 银色喷锡示意（沉金可选）',font=font(26),fill='#586868')
sheet.save(OUT/'preview.png')
report=dict(passed=True,board_mm=[100,70,1.6],soldered_components=0,vias=0,plated_holes=0,nfc=data['nfc'],layers={k:dict(area_mm2=g.area,polygons=len(polys(g))) for k,g in G.items()},notes=['Passive NFC tag purchased separately; no PCB antenna or NFC IC','No physical NFC reading or finished-board test performed'])
(OUT/'design-validation.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf8')
print(json.dumps(report,ensure_ascii=False,indent=2))
