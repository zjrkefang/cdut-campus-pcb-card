"""CDUT V5: batteryless NFC field-powered indicator, engineering prototype.

All board coordinates are millimetres from the top left, viewed from the front.
The antenna is an actual two-terminal printed inductor, not decorative copper.
No claim of RF performance is made by the geometric checks.
"""
from pathlib import Path
import json, math, shutil
from collections import defaultdict
import numpy as np
from shapely.geometry import Polygon, LineString, Point, box, GeometryCollection
from shapely.ops import unary_union, split
from shapely import affinity
from PIL import Image, ImageDraw, ImageFont

ROOT=Path(__file__).resolve().parent
OUT=ROOT/'output'; OUT.mkdir(exist_ok=True)
REF=ROOT/'reference'
BASE=ROOT.parent
if not (ROOT/'artlib.py').exists():
    shutil.copy2(BASE/'college-update/revision-v3/artlib.py',ROOT/'artlib.py')
from artlib import polys,textshape

W,H=100.,70.
PCB_ID='782edf4ce0915a55'; SCH_ID='728d72bfd0075a55'; PAGE_ID='9c193de09a135a55'
NAME='成都理工大学地图卡_V5_NFC感应灯_待实测'
COIL_WIDTH=.45
COIL=[(98.4,60),(98.4,1.6),(1.6,1.6),(1.6,68.4),(97.5,68.4),
      (97.5,2.5),(2.5,2.5),(2.5,67.5),(96.6,67.5),(96.6,60)]
ANT_A=(98.4,60); ANT_B=(96.6,60)
parts=[]

def part(ref,value,mpn,x,y,body,pads,fp,kind,**extra):
    p=dict(ref=ref,value=value,mpn=mpn,x=x,y=y,body=body,pads=[],footprint=fp,kind=kind,angle=0,**extra)
    for num,dx,dy,w,h,net in pads:
        p['pads'].append(dict(num=str(num),x=dx,y=dy,gx=x+dx,gy=y+dy,w=w,h=h,net=net,drill=0,shape='rect'))
    parts.append(p);return p

u=part('U1','NTAG I2C plus 1K','NT3H2111W0FTTJ',91,60,(3,3),
    [(1,-2.15,-.975,1.1,.4,'ANT_A'),(2,-2.15,-.325,1.1,.4,'GND'),
     (3,-2.15,.325,1.1,.4,'GND'),(4,-2.15,.975,1.1,.4,'NC_FD'),
     (5,2.15,.975,1.1,.4,'GND'),(6,2.15,.325,1.1,.4,'GND'),
     (7,2.15,-.325,1.1,.4,'EH_OUT'),(8,2.15,-.975,1.1,.4,'ANT_B')],
    'TSSOP-8_3x3mm_P0.65mm','ic')

def passive(ref,value,mpn,x,y,n1,n2,kind='capacitor',dnp=False):
    return part(ref,value,mpn,x,y,(1.6,.8),[(1,-.8,0,.8,.9,n1),(2,.8,0,.8,.9,n2)],
                '0603_1608_metric',kind,dnp=dnp)

passive('C1','180nF 10% X7R 16V','GRM188R71C184KA01D',95.2,57.2,'GND','EH_OUT')
passive('C2','33pF 1% C0G / initial tuning','GRM1885C1H330FA01D',91,55.2,'ANT_A','ANT_B')
passive('C3','DNP / RF tuning','C0G 0603; select after measurement',91,52.7,'ANT_A','ANT_B',dnp=True)
passive('R1','2.2k 1%','RC0603FR-072K2L',83.8,57.2,'EH_OUT','LED_A',kind='resistor')
# Pin 1 is cathode; pin 2 is anode. Layout marks the cathode explicitly.
part('D1','Hyper-red indicator','APT1608SURCK',79,57.2,(1.6,.8),
     [(1,-.75,0,.7,.9,'GND'),(2,.75,0,.7,.9,'LED_A')],
     'LED_0603_1608_APT1608','led')
part('ANT1','PCB NFC loop / measure and tune','Printed on PCB',50,35,(0,0),
     [(1,48.4,25,.65,.65,'ANT_A'),(2,46.6,25,.65,.65,'ANT_B')],
     'CDUT_NFC_LOOP_2T_100x70','antenna',dnp=False,printed=True)

routes=[];vias=[]
def track(net,pts,layer=0,width=.25):routes.append(dict(net=net,points=pts,layer=layer,width=width))
def via(net,x,y):vias.append(dict(net=net,x=x,y=y,drill=.3,diameter=.6))
# The antenna outer terminal crosses the other turns on the bottom layer only.
via('ANT_A',98.4,60);via('ANT_A',87.2,59.025)
track('ANT_A',[(98.4,60),(98.4,58.0),(87.2,58.0),(87.2,59.025)],1)
track('ANT_A',[(87.2,59.025),(88.85,59.025)])
track('ANT_B',[(96.6,60),(95.0,60),(95.0,59.025),(93.15,59.025)])
# RF tuning capacitors: two short parallel branches; C3 initially unpopulated.
track('ANT_A',[(87.2,59.025),(87.2,55.2),(90.2,55.2)])
track('ANT_A',[(90.2,55.2),(89.3,54.3),(89.3,52.7),(90.2,52.7)])
track('ANT_B',[(93.15,59.025),(93.15,55.2),(91.8,55.2)])
track('ANT_B',[(93.15,55.2),(93.15,52.7),(91.8,52.7)])
# VOUT decoupling is 180nF total (162..198nF at room-temperature tolerance).
track('EH_OUT',[(93.15,59.675),(94.2,59.675)])
via('EH_OUT',94.2,59.675);via('EH_OUT',96.6,58.8);via('EH_OUT',82.0,56.1)
track('EH_OUT',[(96.0,57.2),(96.6,57.2),(96.6,58.8)])
track('EH_OUT',[(96.6,58.8),(96.6,58.4),(94.2,58.4),(94.2,59.675)],1)
track('EH_OUT',[(82.0,56.1),(82.0,59.675),(94.2,59.675)],1)
track('EH_OUT',[(82.0,56.1),(82.0,57.2),(83.0,57.2)])
track('LED_A',[(84.6,57.2),(84.6,58.5),(81.0,58.5),(81.0,57.2),(79.75,57.2)])
# Ground is local wiring, deliberately no copper plane underneath the loop.
track('GND',[(88.85,59.675),(87.9,59.675),(87.9,60.325),(88.85,60.325)])
via('GND',87.9,60.325);via('GND',94.0,61.6)
track('GND',[(93.15,60.325),(94.0,60.325),(94.0,61.6),(93.15,61.6),(93.15,60.975)])
track('GND',[(87.9,60.325),(87.9,62.3),(94.0,62.3),(94.0,61.6)],1)
track('GND',[(94.4,57.2),(94.4,56.2),(95.1,56.2),(95.1,58.2),(95.8,58.2),(95.8,59.0)])
via('GND',95.8,59.0)
track('GND',[(95.8,59.0),(95.8,61.6),(94.0,61.6)],1)
via('GND',78.25,57.2)
track('GND',[(78.25,57.2),(78.25,62.3),(87.9,62.3)],1)

def load_geometry():
    gp=REF/'v2-geometry.json'
    if not gp.exists():gp=BASE/'college-update/revision-v4/reference/v2-geometry.json'
    old=json.loads(gp.read_text(encoding='utf8'))
    board=Polygon(old['outline']);hole=Point(4.8,4.8).buffer(1.5,quad_segs=64)
    # All former metal artwork becomes nonconducting white ink. No RF ground plane.
    oldg=lambda k:unary_union([Polygon(p['outer'],p['holes']) for p in old[k]])
    front=unary_union([oldg('F.Cu'),oldg('F.SilkS')])
    front=front.difference(box(71.5,51,97,64)).difference(box(65,64,98,69))
    # The old lower border is unnecessary beside the real antenna.
    front=front.difference(box(0,63.0,100,70))
    back=GeometryCollection()
    def txt(t,x,y,h=1.5,side='F',align='left'):
        nonlocal front,back
        g=textshape(t,x,y,h,align).buffer(.035,join_style=2)
        if side=='F':front=front.union(g)
        else:back=back.union(affinity.scale(g,xfact=-1,yfact=1,origin=(50,0)))
    txt('NFC · 碰一碰亮灯',76,49.2,1.55)
    txt('D1',78,54.3,1.15);txt('K',77,58.8,1.0)
    txt('R1',82.6,54.3,1.1);txt('C1',94.1,54.3,1.1)
    txt('U1',89.5,62.1,1.15);txt('C2',89.5,56.3,1.0);txt('C3 DNP',88.6,50.6,.95)
    front=front.union(Point(88.5,58.25).buffer(.14))
    front=front.union(LineString([(89.5,58.5),(92.5,58.5),(92.5,61.5),(89.5,61.5),(89.5,58.5)]).buffer(.055,join_style=2))
    txt('V5 / RF PROTOTYPE',94.8,64,1.0,align='right')
    txt('成都理工大学',8,8,3.2,'B')
    txt('机电工程学院 · 机甲恐龙战队',8,14,1.8,'B')
    txt('穷究于理，成就于工',8,24,2.2,'B')
    txt('客访.秋霁.暮梧',8,29,1.9,'B')
    txt('手机开启 NFC，靠近线圈区域',8,40,1.8,'B')
    txt('感应供能时灯亮 · 移开后熄灭',8,45,1.8,'B')
    txt('无电池 / 无 USB / 无主控程序',8,50,1.6,'B')
    txt('网址留空，后续用手机写入',8,55,1.6,'B')
    txt('V5 工程样板 · 天线与亮度待实测',8,62,1.4,'B')
    coil=LineString(COIL).buffer(COIL_WIDTH/2,cap_style=2,join_style=2)
    # Antenna is covered by soldermask; silver pads and white perimeter mark it.
    front=front.union(LineString(COIL).buffer(.055,cap_style=2,join_style=2))
    front=front.difference(hole.buffer(.5)).intersection(board.buffer(-.75))
    back=back.difference(hole.buffer(.5)).intersection(board.buffer(-.75))
    top=coil;bottom=GeometryCollection();mask=GeometryCollection()
    for p in parts:
        for q in p['pads']:
            g=box(q['gx']-q['w']/2,q['gy']-q['h']/2,q['gx']+q['w']/2,q['gy']+q['h']/2)
            top=top.union(g);mask=mask.union(g.buffer(.05))
    for r in routes:
        g=LineString(r['points']).buffer(r['width']/2,cap_style=1,join_style=1)
        if r['layer']==0:top=top.union(g)
        else:bottom=bottom.union(g)
    for v in vias:
        g=Point(v['x'],v['y']).buffer(v['diameter']/2,quad_segs=24)
        top=top.union(g);bottom=bottom.union(g)
    front=front.difference(mask.buffer(.18))
    return dict(board=board,hole=hole,coil=coil,front=front,back=back,top=top,bottom=bottom,mask=mask)

def pathdata(g):
    return ' '.join('M'+' L'.join(f'{x:.5f},{y:.5f}' for x,y in r.coords)+' Z'
                    for p in polys(g) for r in [p.exterior,*p.interiors])

def noholes(g):
    result=[]
    for p in polys(g):
        if not p.interiors:result.append(list(p.exterior.coords));continue
        cy=Polygon(p.interiors[0]).representative_point().y
        for q in split(p,LineString([(p.bounds[0]-1,cy),(p.bounds[2]+1,cy)])).geoms:result.extend(noholes(q))
    return result

def estimate():
    # Quasi-static Neumann integration with finite strip GMR regularisation.
    # This is only an engineering starting point, not RF simulation or a measurement.
    pts=np.array(COIL)*.001;pos=[];dl=[]
    for a,b in zip(pts,pts[1:]):
        n=math.ceil(np.linalg.norm(b-a)/.0005);v=(b-a)/n
        for i in range(n):pos.append(a+(i+.5)*v);dl.append(v)
    p=np.array(pos);d=np.array(dl)
    r=np.sqrt(((p[:,None,:]-p[None,:,:])**2).sum(2)+(0.2235*(COIL_WIDTH+.035)*.001)**2)
    L=float(1e-7*np.sum((d@d.T)/r))
    return dict(model='quasi-static estimate only; not an RF field solution',estimated_inductance_uH=L*1e6,
                initial_chip_cap_pF=50,initial_C2_pF=33,assumed_stray_pF=4,
                estimated_resonance_MHz=1/(2*math.pi*math.sqrt(L*87e-12))/1e6,
                required_action='Measure assembled resonance, loaded read range and LED brightness; adjust C2/C3 before production')

def render(g):
    for side in ['front','back']:
        geo=lambda s:affinity.scale(s,xfact=-1,yfact=1,origin=(50,0)) if side=='back' else s
        art=g[side];bits=['<svg xmlns="http://www.w3.org/2000/svg" width="100mm" height="70mm" viewBox="0 0 100 70">']
        bits.append(f'<path d="{pathdata(g["board"].difference(g["hole"]))}" fill="#151d20" fill-rule="evenodd"/>')
        bits.append(f'<path d="{pathdata(geo(art))}" fill="#eeeade" fill-rule="evenodd"/>')
        if side=='front':
            bits.append(f'<path d="{pathdata(g["mask"].intersection(g["top"]))}" fill="#bdc7cd" fill-rule="evenodd"/>')
            for p in parts:
                if p.get('printed') or p.get('dnp'):continue
                x,y=p['x'],p['y'];w,h=p['body'];col='#7c8174' if p['kind']=='capacitor' else '#2b3234'
                if p['kind']=='led':col='#a52a2a'
                bits.append(f'<rect x="{x-w/2}" y="{y-h/2}" width="{w}" height="{h}" rx=".12" fill="{col}" stroke="#86908b" stroke-width=".04"/>')
        bits.append('</svg>');(OUT/(side+'.svg')).write_text('\n'.join(bits),encoding='utf8')
        import pymupdf
        doc=pymupdf.open(OUT/(side+'.svg'));pix=doc[0].get_pixmap(matrix=pymupdf.Matrix(5,5));pix.save(OUT/(side+'.png'));doc.close()
    sheet=Image.new('RGB',(2550,1920),'#eee9df');dr=ImageDraw.Draw(sheet);font=lambda n:ImageFont.truetype(r'C:\Windows\Fonts\simhei.ttf',n)
    dr.text((70,45),'成都理工大学 · V5 NFC 感应亮灯卡',font=font(50),fill='#18343a')
    dr.text((70,120),'手机供能 · 一颗红灯 · 周边 PCB 线圈 · 原生原理图',font=font(31),fill='#526565')
    for i,side in enumerate(['front','back']):
        im=Image.open(OUT/(side+'.png')).convert('RGB').resize((1200,840),Image.Resampling.LANCZOS)
        sheet.paste(im,(70+1210*i,230+780*i))
    dr.text((1400,380),'无大主控、USB、按键或电池',font=font(31),fill='#18343a')
    dr.text((1400,450),'保留学校、学院及定制题字',font=font(31),fill='#18343a')
    dr.text((70,1260),'工程样板：尚未做实物测试',font=font(34),fill='#9f5b35')
    dr.text((70,1330),'读取距离、灯亮度需打样调试',font=font(29),fill='#526565')
    dr.text((70,1400),'灯亮表示感应供能，不代表网址已读取',font=font(26),fill='#526565')
    dr.text((70,1825),'100 × 70 × 1.6 mm / 双层板 / 元件示意，非实物照片',font=font(28),fill='#526565')
    sheet.save(OUT/'V5正反面预览.png')

if __name__=='__main__':
    g=load_geometry();render(g)
    (OUT/'design.json').write_text(json.dumps(dict(parts=parts,routes=routes,vias=vias,coil=COIL,estimate=estimate()),ensure_ascii=False,indent=2),encoding='utf8')
    (OUT/'art-polygons.json').write_text(json.dumps({'F.SilkS':noholes(g['front']),'B.SilkS':noholes(g['back']),'outline':list(g['board'].exterior.coords)},ensure_ascii=False,separators=(',',':')),encoding='utf8')
    print('V5 geometry and previews written; populated parts:',[p['ref'] for p in parts if not p.get('dnp') and not p.get('printed')])
    print(json.dumps(estimate(),ensure_ascii=False,indent=2))
