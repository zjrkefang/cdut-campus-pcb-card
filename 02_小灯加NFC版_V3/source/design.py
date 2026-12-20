from pathlib import Path
import json,math
from shapely.geometry import Point,box,Polygon
from shapely import affinity

ROOT=Path(__file__).parent;OUT=ROOT/'output';OUT.mkdir(exist_ok=True)
parts=[]
def pad(num,x,y,w,h,net,drill=0,shape='rect'):
    return dict(num=str(num),x=x,y=y,w=w,h=h,net=net,drill=drill,shape=shape)
def part(ref,value,footprint,x,y,pads,body,mpn='',angle=0):
    p=dict(ref=ref,value=value,footprint=footprint,x=x,y=y,pads=pads,body=body,mpn=mpn or value,angle=angle,side='F')
    for q in pads:
        a=math.radians(angle);dx,dy=q['x'],q['y']
        q['gx']=x+dx*math.cos(a)-dy*math.sin(a)
        q['gy']=y+dx*math.sin(a)+dy*math.cos(a)
        q['angle']=angle
    parts.append(p);return p
def two(ref,val,x,y,net1,net2,foot='0805',angle=0):
    if foot=='1812':dx,w,h=2.1,1.5,3.2;body=[4.73,3.41]
    else:dx,w,h=.95,1.0,1.35;body=[2.0,1.25]
    return part(ref,val,foot,x,y,[pad(1,-dx,0,w,h,net1),pad(2,dx,0,w,h,net2)],body,angle=angle)

# Pin numbering and pitch come from Seeed's official XIAO RP2040 footprint.
# Original footprint is USB-right; screen-space +90 degrees points USB down.
names={1:'LED_3V3',2:'BTN_MODE',3:'BTN_NEXT',12:'3V3',13:'GND',14:'VBUS'}
pp=[]
for n in range(1,15):
    ox=(7.62-(n-1)*2.54) if n<=7 else (-7.62+(n-8)*2.54)
    oy=-7.62 if n<=7 else 7.62
    pp.append(pad(n,-oy,ox,1.8,1.8,names.get(n,f'NC_U1_{n}'),.95,'circle'))
part('U1','Seeed XIAO RP2040','XIAO_RP2040_DIP',85.5,58.0,pp,[17.8,21.0],mpn='102010428')

def mapxy(x,y):return (x*.76+1.4,y*.90+2.0)
positions=[(18.5,45.0),(29.0,40.4),(23.0,31.0),(47.2,18.5),(62.8,17.0),(68.8,26.4),(77.9,27.0),(71.4,43.0)]
landmarks=['西区运动场','砚湖片区','行政片区','机电工程学院','东区教学楼','东区图书馆','东区运动场','松林园']
for i,(old,name) in enumerate(zip(positions,landmarks),1):
    x,y=mapxy(*old)
    ps=[pad(1,-1.565,-.89,1.8,1.0,'LED_5V',shape='oval'),
        pad(2,-1.565,.89,1.8,1.0,f'PIXEL_{i}' if i<8 else 'NC_D8_OUT',shape='oval'),
        pad(3,1.565,.89,1.8,1.0,'GND',shape='oval'),
        pad(4,1.565,-.89,1.8,1.0,'LED_DIN' if i==1 else f'PIXEL_{i-1}',shape='oval')]
    p=part(f'D{i}','WS2812B-MINI-V6','WS2812B_MINI_V6_3535',x,y,ps,[3.5,3.5]);p['landmark']=name
    two(f'C{i}','100nF 16V X7R',x,y+3.7,'LED_5V','GND')

# AHCT level translator: /OE=GND, A=RP2040 output, Y=5V data.
part('U2','SN74AHCT1G125DBVR','SOT23_5',71.0,63.0,
    [pad(1,-1.1375,-.95,1.325,.6,'GND'),pad(2,-1.1375,0,1.325,.6,'LED_3V3'),pad(3,-1.1375,.95,1.325,.6,'GND'),
     pad(4,1.1375,.95,1.325,.6,'LED_BUFFER'),pad(5,1.1375,-.95,1.325,.6,'LED_5V')],[1.6,2.9])
two('R1','330R 1%',69.0,67.0,'LED_BUFFER','LED_DIN')
two('R2','100k 1%',73.0,67.0,'LED_3V3','GND')
two('R3','10k 1%',45.0,60.0,'3V3','BTN_MODE')
two('R4','10k 1%',64.8,66.2,'3V3','BTN_NEXT')
two('C9','100nF 16V X7R',72.8,58.4,'LED_5V','GND')
two('C10','10uF 16V X5R',55.2,66.2,'LED_5V','GND')
two('C11','10uF 16V X5R',7.8,59.0,'LED_5V','GND')
two('F1','PTC 0.5A 1812',60.0,66.2,'VBUS','LED_5V','1812')
parts[-1]['mpn']='MF-MSMF050-2'
for ref,x,net in [('S1',52.0,'BTN_MODE'),('S2',65.0,'BTN_NEXT')]:
    part(ref,'TL3342F160QG','SW_SPST_TL3342',x,59.9,
      [pad(1,-3.15,-1.9,1.7,1,net),pad(1,3.15,-1.9,1.7,1,net),
       pad(2,-3.15,1.9,1.7,1,'GND'),pad(2,3.15,1.9,1.7,1,'GND')],[6.4,5.5])

NFC=box(72.8,22.0,98.0,47.2)
def padgeo(q):
    if q['shape']=='circle':g=Point(q['gx'],q['gy']).buffer(q['w']/2,quad_segs=96)
    elif q['shape']=='oval':
        if q['w']>=q['h']:
            d=(q['w']-q['h'])/2;g=box(-d,0,d,.000001).buffer(q['h']/2,quad_segs=96)
        else:
            d=(q['h']-q['w'])/2;g=box(0,-d,.000001,d).buffer(q['w']/2,quad_segs=96)
        g=affinity.translate(affinity.rotate(g,q['angle'],origin=(0,0)),q['gx'],q['gy'])
    else:
        g=box(-q['w']/2,-q['h']/2,q['w']/2,q['h']/2)
        g=affinity.translate(affinity.rotate(g,q['angle'],origin=(0,0)),q['gx'],q['gy'])
    return g

if __name__=='__main__':
    (OUT/'circuit.json').write_text(json.dumps({'parts':parts,'nfc_keepout':[72.8,22.0,98.0,47.2],'nfc_tag':'NTAG213 round sticker <=22 mm; blank, adhesive assembly on back'},ensure_ascii=False,indent=2),encoding='utf8')
    print('parts',len(parts),'pads',sum(len(p['pads']) for p in parts))
