"""Create native EasyEDA Pro PCB, symbols, footprint library and real schematic."""
from design import *
import uuid,subprocess

NATIVE=ROOT/'native-project';(NATIVE/'pcb').mkdir(parents=True,exist_ok=True)
SD=NATIVE/'sch'/'NFC感应亮灯';SD.mkdir(parents=True,exist_ok=True)
def uid(s):return uuid.uuid5(uuid.NAMESPACE_DNS,'cdut.nfc.v5.'+s).hex[:16]
def libids(p):return [uid(p['ref']+'.'+s) for s in ['symbol','footprint','device']]

class Writer:
    def __init__(self):self.rows=[];self.ticket=20000
    def row(self,t,b,key=None):
        self.ticket+=1;m=dict(type=t,ticket=self.ticket)
        if key is not None:m['id']=key
        self.rows.append(json.dumps(m,separators=(',',':'))+'||'+json.dumps(b,ensure_ascii=False,separators=(',',':'))+'|')
    def head(self,t,key):self.row('DOCHEAD',dict(docType=t,client='cdut-nfc-v5',uuid=key,updateTime=1797900000000,version='1',editVersion='4.1.128',user={}))
    def save(self,p):p.write_text('\n'.join(self.rows)+'\n',encoding='utf8',newline='\n')

def pa(w,parent,key,val,id,**kw):
    b=dict(groupId=0,parentId=parent,layerId=3,x=None,y=None,key=key,value=val,keyVisible=False,valueVisible=False,fontFamily='default',fontSize=40,strokeWidth=6,bold=False,italic=False,origin='LEFT_BOTTOM',angle=0,reverse=False,expansion=0,mirror=False,locked=False,zIndex=-1)
    b.update(kw);w.row('ATTR',b,id)

def pad(w,q,key,paste=True):
    w.row('PAD',dict(groupId=0,netName='',layerId=1,num=q['num'],centerX=q['x']/.0254,centerY=-q['y']/.0254,padAngle=0,hole=None,
          defaultPad=dict(padType='RECT',width=q['w']/.0254,height=q['h']/.0254,radius=0),specialPad=[],padOffsetX=0,padOffsetY=0,relativeAngle=0,plated=True,padType='NORMAL',
          topSolderExpansion=.05/.0254,bottomSolderExpansion=.05/.0254,topPasteExpansion=0 if paste else -1000,bottomPasteExpansion=0,
          locked=False,zIndex=1,connectMode=None,spokeSpace=None,spokeWidth=None,spokeAngle=None,padLen=0),key)

def sa(w,parent,key,val,id,**kw):
    b=dict(parentId=parent,key=key,value=val,keyVisible=False,valueVisible=False,x=None,y=None,rotation=0,color=None,fillColor=None,fontFamily=None,fontSize=8,underline=False,italic=False,fontWeight=False,strikeout=False,align='LEFT_BOTTOM',locked=False,zIndex=2,yAxisDirection='up')
    b.update(kw);w.row('ATTR',b,id)

def shape(w,points,id,partid=None,**kw):
    b=dict(locked=False,zIndex=1,yAxisDirection='up',points=[dict(x=x,y=y) for x,y in points],closed=False,strokeColor=None,strokeStyle=None,fillColor=None,strokeWidth=1,fillStyle=None)
    if partid:b['partId']=partid
    b.update(kw);w.row('POLY',b,id)

def text(w,value,x,y,id,size=10,**kw):
    b=dict(locked=False,zIndex=2,yAxisDirection='up',x=x,y=y,rotation=0,value=value,color=None,fillColor=None,fontFamily='宋体',fontSize=size,strikeout=False,underline=False,italic=False,fontWeight=False,align='LEFT_BOTTOM')
    b.update(kw);w.row('TEXT',b,id)

# Symbol connection geometry (schematic units are 10 mil, Cartesian Y up).
SPINS={}
for p in parts:
    if p['kind']=='ic':
        sp=[('1','LA',-75,30),('8','LB',-75,-30),('7','VOUT',75,30),('2','VSS',75,-30),
            ('3','SCL',-75,-60),('4','FD',-75,-90),('5','SDA',75,-60),('6','VCC',75,-90)]
    else:sp=[(q['num'],('K' if q['num']=='1' else 'A') if p['kind']=='led' else q['num'],-30 if i==0 else 30,0) for i,q in enumerate(p['pads'])]
    SPINS[p['ref']]=sp

def libraries(w,symbols=True):
    for p in parts:
        sym,fp,dev=libids(p);pid=uid(p['ref']+'.part')
        if symbols:
            w.head('SYMBOL',sym);w.row('META',dict(title=p['value'],description='CDUT V5 native electrical symbol',tags=[],source='',docType=2),'META')
            w.row('CANVAS',dict(originX=0,originY=0,yAxisDirection='up'),'CANVAS')
            w.row('PART',dict(title=p['ref']+'.1'),pid)
            sa(w,'','Symbol',p['value'],'symattr',partId=pid)
            sa(w,'','Designator',p['ref'][0]+'?','refattr',partId=pid)
            if p['kind']=='ic':shape(w,[(-55,-105),(55,-105),(55,45),(-55,45),(-55,-105)],'body',pid)
            elif p['kind']=='capacitor':
                shape(w,[(-4,-10),(-4,10)],'plate1',pid);shape(w,[(4,-10),(4,10)],'plate2',pid)
                shape(w,[(-10,0),(-4,0)],'lead1',pid);shape(w,[(4,0),(10,0)],'lead2',pid)
            elif p['kind']=='led':
                shape(w,[(-10,-10),(-10,10)],'cathode',pid)
                shape(w,[(10,-10),(-10,0),(10,10),(10,-10)],'triangle',pid)
                shape(w,[(2,14),(-6,22)],'ray1',pid);shape(w,[(10,14),(2,22)],'ray2',pid)
            elif p['kind']=='antenna':
                xy=[(-10+20*i/80,6*math.sin(i*math.pi/10)) for i in range(81)];shape(w,xy,'coil',pid)
            else:shape(w,[(-10,-5),(10,-5),(10,5),(-10,5),(-10,-5)],'body',pid)
            for num,name,x,y in SPINS[p['ref']]:
                pi='pin'+num;left=x<0
                w.row('PIN',dict(partId=pid,locked=False,zIndex=3,display=True,x=x,y=y,length=20,rotation=0 if left else 180,color=None,pinShape='NONE',yAxisDirection='up'),pi)
                sa(w,pi,'Pin Number',num,pi+'n',partId=pid,valueVisible=True,x=x+(10 if left else -10),y=y+2,fontSize=6,align='CENTER_BOTTOM')
                sa(w,pi,'Pin Name',name,pi+'s',partId=pid,valueVisible=p['kind']=='ic',x=x+(23 if left else -23),y=y,fontSize=8,align='LEFT_MIDDLE' if left else 'RIGHT_MIDDLE')
                sa(w,pi,'Pin Type','PASSIVE',pi+'t',partId=pid)
        w.head('FOOTPRINT',fp);w.row('META',dict(title=p['footprint'],description='CDUT V5 land pattern; verify assembly orientation',tags=[],source=''),'META')
        w.row('CANVAS',dict(originX=0,originY=0,unit='mm',gridXSize=10,gridYSize=10,snapXSize=.03937,snapYSize=.03937,gridType='NONE',multiGridType='NONE',highlightValue=.5,layerBrightness='NORMAL'),'CANVAS')
        for i,q in enumerate(p['pads']):pad(w,q,('ANT' if p.get('printed') else '')+'p'+str(i),paste=not p.get('printed') and not p.get('dnp'))
        if p.get('printed'):
            for i,(a,b) in enumerate(zip(COIL,COIL[1:])):
                w.row('LINE',dict(groupId=0,layerId=1,locked=False,zIndex=-1,netName='ANT_B' if i==8 else 'ANT_A',startX=(a[0]-50)/.0254,startY=(35-a[1])/.0254,endX=(b[0]-50)/.0254,endY=(35-b[1])/.0254,width=COIL_WIDTH/.0254),'antenna'+str(i))
        pa(w,'','Footprint',p['footprint'],'fpa');pa(w,'','Designator',p['ref'][0]+'?','fpr')
        w.head('DEVICE',dev)
        attrs={'Manufacturer Part':p['mpn'],'Value':p['value'],'Name':p['value'],'Symbol':sym,'Footprint':fp,'Designator':p['ref'][0]+'?',
               'SymbolName':json.dumps(dict(name=p['value'],uuid=sym,source='')),'FootprintName':json.dumps(dict(name=p['footprint'],uuid=fp,source='')),
               'Add into BOM':'no' if p.get('printed') or p.get('dnp') else 'yes','Convert to PCB':'yes'}
        w.row('META',dict(title=p['value'],description='CDUT V5 engineering prototype',tags=[],source='',images=[],attributes=attrs),'META')

def pcb():
    w=Writer();libraries(w)
    blank=REF/'blank.epcb2'
    if not blank.exists():blank=BASE/'college-update/revision-v3/reference/blank.epcb2'
    for raw in blank.read_text(encoding='utf8').splitlines():
        try:m,b=raw.rstrip('|').split('||',1);m=json.loads(m);b=json.loads(b)
        except:continue
        if m['type']=='PREFERENCE':continue
        if m['type']=='PRIMITIVE' and 'display' not in b:b['display']=True
        if m['type']=='DOCHEAD':b.update(uuid=PCB_ID,client='cdut-nfc-v5',version='1')
        if m['type']=='META':b.update(title='V5_NFC感应亮灯',board='NFC感应亮灯')
        if m['type']=='D3_ATTRIBUTE':b.update(boardColor='black',sprayColor='silver')
        w.row(m['type'],b,m.get('id'))
    nets={q['net'] for p in parts for q in p['pads']}
    for n in sorted(nets):w.row('NET',dict(netType=None,specialColor=None,retLine=True,differentialName=None,isPositiveNet=False,equalLengthGroupName=None),json.dumps(['NET',n],separators=(',',':')))
    for p in parts:
        sym,fp,dev=libids(p);cid=uid(p['ref']+'.component')
        w.row('COMPONENT',dict(partitionId='',groupId=0,layerId=1,x=p['x']/.0254,y=(70-p['y'])/.0254,angle=0,
             attrs={'Reuse Block':'','Group ID':'','Channel ID':'','Unique ID':cid,'DeviceName':json.dumps(dict(name=p['value'],source='',uuid=dev))},locked=False,zIndex=-1,specialColor=None,pinSwap=False,pinSwapInfo={},footprintPrimitives=True),cid)
        for i,q in enumerate(p['pads']):w.row('PAD_NET',dict(partitionId='',padNet=q['net'],padLen=None,propagationDelay=None,attrsMap={}),json.dumps(['PAD_NET',cid,q['num'],('ANT' if p.get('printed') else '')+'p'+str(i)],separators=(',',':')))
        for k,v in [('Footprint',fp),('Designator',p['ref']),('Device',dev)]:pa(w,cid,k,v,uid(p['ref']+k))
    for i,r in enumerate(routes):
        for j,(a,b) in enumerate(zip(r['points'],r['points'][1:])):
            w.row('LINE',dict(groupId=0,layerId=r['layer']+1,locked=False,zIndex=-1,netName=r['net'],startX=a[0]/.0254,startY=(70-a[1])/.0254,endX=b[0]/.0254,endY=(70-b[1])/.0254,width=r['width']/.0254),uid(f'track{i}.{j}'))
    for i,v in enumerate(vias):w.row('VIA',dict(groupId=0,locked=False,netName=v['net'],ruleName='',centerX=v['x']/.0254,centerY=(70-v['y'])/.0254,holeDiameter=.3/.0254,viaDiameter=.6/.0254,viaType='NORMAL',topSolderExpansion=-1000,bottomSolderExpansion=-1000),uid('via'+str(i)))
    art=json.loads((OUT/'art-polygons.json').read_text(encoding='utf8'))
    def path(pts):
        xy=[(round(x/.0254,5),round((70-y)/.0254,5)) for x,y in pts];return [*xy[0],'L',*[v for p in xy[1:] for v in p]]
    for k,layer in [('F.SilkS',3),('B.SilkS',4)]:
        for i,p in enumerate(art[k]):w.row('FILL',dict(groupId=0,locked=False,zIndex=-1,netName='',width=0,fillStyle='SOLID',layerId=layer,path=[path(p)]),uid(k+str(i)))
    w.row('POLY',dict(groupId=0,locked=False,zIndex=-1,netName='',width=.05/.0254,layerId=11,polyType='BOARD_OUTLINE',path=path(art['outline'])),uid('outline'))
    w.row('BOARD',dict(path=[path(art['outline'])]),'BOARD')
    w.row('FILL',dict(groupId=0,locked=False,zIndex=-1,netName='',width=0,fillStyle='SOLID',layerId=12,path=[['CIRCLE',4.8/.0254,65.2/.0254,1.5/.0254]]),uid('hole'))
    w.save(NATIVE/'pcb'/'V5_NFC感应亮灯.epcb2')

def schematic():
    w=Writer();libraries(w)
    w.head('SCH_PAGE',PAGE_ID);w.row('META',dict(title='P1_NFC感应亮灯',schematic=SCH_ID,source='',zIndex=1),'META')
    w.row('CANVAS',dict(originX=0,originY=0,yAxisDirection='up'),'CANVAS')
    # Readable actual circuit: antenna left, NFC centre, capacitors/LED right.
    placements={'U1':(450,420),'ANT1':(200,420),'C2':(200,330),'C3':(200,270),'C1':(690,420),'R1':(690,520),'D1':(850,560)}
    positions={}
    for p in parts:
        ref=p['ref'];x,y=placements[ref];sym,fp,dev=libids(p);cid=uid(ref+'.component');pid=uid(ref+'.part')
        info=lambda name,id:json.dumps(dict(name=name,uuid=id,source=''),ensure_ascii=False)
        attrs={'DeviceName':info(p['value'],dev),'Devices':'[]','SymbolName':info(p['value'],sym),'Symbols':'[]','FootprintName':info(p['footprint'],fp),'Footprints':'[]'}
        w.row('COMPONENT',dict(partId=pid,x=x,y=y,rotation=0,isMirror=False,attrs=attrs,zIndex=1,yAxisDirection='up'),cid)
        for k,v in [('Symbol',sym),('Device',dev),('Footprint',fp),('Designator',ref),('Name',p['value']),('Unique ID',cid),('Add into BOM','no' if p.get('dnp') or p.get('printed') else 'yes'),('Convert to PCB','yes')]:
            vis=k in ['Name','Designator'];yy=y+(68 if p['kind']=='ic' else 32)+(12 if k=='Designator' else 0)
            sa(w,cid,k,v,uid(ref+'.sch.'+k),partId=pid,valueVisible=vis,x=x-20 if vis else None,y=yy if vis else None,fontSize=9 if k=='Designator' else 8)
        for num,name,dx,dy in SPINS[ref]:positions[(ref,num)]=(x+dx,y+dy)
    # Named-net stubs are genuine WIRE groups, with NET attributes, not ink lines.
    for p in parts:
        for q in p['pads']:
            num=q['num'];net=q['net'];x,y=positions[(p['ref'],num)]
            if net.startswith('NC_'):
                text(w,'NC',x-30,y,uid(p['ref']+num+'.nc'),7);continue
            left=next(a[2] for a in SPINS[p['ref']] if a[0]==num)<0
            xx=x-30 if left else x+30;wg=uid(p['ref']+num+'.wire')
            w.row('WIRE',dict(zIndex=1,yAxisDirection='up'),wg)
            w.row('LINE',dict(lineGroup=wg,startX=x,startY=y,endX=xx,endY=y,yAxisDirection='up',strokeColor=None,strokeStyle=None,fillColor=None,strokeWidth=1,fillStyle=None),uid(wg+'.line'))
            sa(w,wg,'NET',net,uid(wg+'.net'),valueVisible=True,x=xx,y=y+3,fontSize=8,align='RIGHT_BOTTOM' if left else 'LEFT_BOTTOM')
    text(w,'成都理工大学 V5 · NFC 感应亮灯 / 原生电气原理图',90,650,'title',18)
    text(w,'同名网络相连；ANT1 为板载两端线圈。手机 RF 场供能，D1 亮不代表 NDEF 读取成功。',90,615,'subtitle',10)
    text(w,'U1: 1 LA / 2 VSS / 3 SCL / 4 FD / 5 SDA / 6 VCC / 7 VOUT / 8 LB',90,180,'pins',10)
    text(w,'RF-only: VCC/SCL/SDA 接 GND，FD 悬空；C1=180nF；VOUT→R1→D1(A)，D1(K)→GND。',90,155,'notes1',10)
    text(w,'C2 为初始调谐值，C3 默认不装；装配后测谐振并调值。D1 阴极焊盘 1，阳极焊盘 2。',90,130,'notes2',10)
    text(w,'工程样板：未做实物 RF/亮度/读距测试；无 MCU、USB、电池或灯效固件。',90,105,'notes3',10)
    shape(w,[(65,75),(950,75),(950,685),(65,685),(65,75)],'border',strokeWidth=.5)
    w.save(SD/'P1_NFC感应亮灯.esch2')
    s=Writer();s.head('SCH',SCH_ID);s.row('META',dict(title='NFC感应亮灯',source='',board='NFC感应亮灯',zIndex=None),'META');s.save(SD/'NFC感应亮灯.ecfg')

def project():
    template=REF/'project-template.eprj3'
    if not template.exists():template=BASE/'college-update/revision-v3/native-project/成都理工大学校园地图纪念卡.eprj3'
    old=json.loads(template.read_text(encoding='utf8'))
    old.update(name=NAME,content='V5 batteryless field-powered NFC LED engineering prototype; RF tuning and hardware tests required',default_sheet=PAGE_ID,pcb_count=1)
    old['boards']=[]
    old['profile'].update(boards={},schematics={SCH_ID:dict(uuid=SCH_ID,name='NFC感应亮灯',board='NFC感应亮灯',source='',version='1',updateTime=1797900000000)},
         sheets={PAGE_ID:dict(uuid=PAGE_ID,title='P1_NFC感应亮灯',schematic_uuid=SCH_ID,zIndex=1,source='',version='1',updateTime=1797900000000)},
         pcbs={PCB_ID:dict(uuid=PCB_ID,title='V5_NFC感应亮灯',board='NFC感应亮灯',parent_uuid='',source='',version='1',updateTime=1797900000000)},panels={})
    old['config']['defaultSheet']=PAGE_ID
    (NATIVE/(NAME+'.eprj3')).write_text(json.dumps(old,ensure_ascii=False,indent=2),encoding='utf8')

if __name__=='__main__':
    pcb();schematic();project()
    for p in [NATIVE/'pcb/V5_NFC感应亮灯.epcb2',SD/'P1_NFC感应亮灯.esch2']:
        r=subprocess.run([r'D:\嘉立创\lceda-pro\lceda-pro.exe','format','validate','--file',str(p),'--max-problems','20'],capture_output=True,text=True,encoding='utf8')
        (OUT/(p.suffix[1:]+'-format.json')).write_text(r.stdout,encoding='utf8');j=json.loads(r.stdout);print(p.name,json.dumps(j,ensure_ascii=False)[:5000])
