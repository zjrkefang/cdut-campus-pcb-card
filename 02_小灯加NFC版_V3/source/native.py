from design import *
import uuid,subprocess
ticket=20000
def uid(s):return uuid.uuid5(uuid.NAMESPACE_DNS,'cdut.nightwalk.v3.'+s).hex[:16]
rows=[]
def row(typ,b,id=None):
 global ticket
 ticket+=1;m=dict(type=typ,ticket=ticket)
 if id is not None:m['id']=id
 rows.append(json.dumps(m,separators=(',',':'))+'||'+json.dumps(b,ensure_ascii=False,separators=(',',':'))+'|')
def head(kind,id):row('DOCHEAD',dict(docType=kind,client='cdut-nightwalk-v3',uuid=id,updateTime=1797770000000,version='1',editVersion='4.1.128',user={}))
def attr(parent,key,value,id,**kw):
 b=dict(groupId=0,parentId=parent,layerId=3,x=None,y=None,key=key,value=value,keyVisible=False,valueVisible=False,fontFamily='default',fontSize=40,strokeWidth=6,bold=False,italic=False,origin='LEFT_BOTTOM',angle=0,reverse=False,expansion=0,mirror=False,locked=False,zIndex=-1)
 b.update(kw);row('ATTR',b,id)
def padrow(q,id):
 row('PAD',dict(groupId=0,netName='',layerId=12 if q['drill'] else 1,num=q['num'],centerX=q['x']/.0254,centerY=-q['y']/.0254,padAngle=0,
  hole=dict(holeType='ROUND',width=q['drill']/.0254,height=q['drill']/.0254) if q['drill'] else None,
  defaultPad=dict(padType={'rect':'RECT','circle':'ELLIPSE','oval':'OVAL'}[q['shape']],width=q['w']/.0254,height=q['h']/.0254,radius=0),specialPad=[],padOffsetX=0,padOffsetY=0,relativeAngle=0,plated=True,padType='NORMAL',topSolderExpansion=.05/.0254,bottomSolderExpansion=.05/.0254,topPasteExpansion=-1000 if q['drill'] else 0,bottomPasteExpansion=-1000 if q['drill'] else 0,locked=False,zIndex=1,connectMode=None,spokeSpace=None,spokeWidth=None,spokeAngle=None,padLen=0),id)

for p in parts:
 ref=p['ref'];fp=uid(ref+'.fp');dev=uid(ref+'.dev')
 head('FOOTPRINT',fp)
 row('CANVAS',dict(originX=0,originY=0,unit='mm',gridXSize=10,gridYSize=10,snapXSize=.03937,snapYSize=.03937,gridType='NONE',multiGridType='NONE',highlightValue=.5,layerBrightness='NORMAL'),'CANVAS')
 row('META',dict(title=p['footprint'],description='CDUT V3 verified land pattern; see assembly reference',tags=[],source=''),'META')
 for j,q in enumerate(p['pads']):padrow(q,'p'+str(j))
 attr('','Footprint',p['footprint'],'a1');attr('','Designator','U?','a2')
 head('DEVICE',dev)
 row('META',dict(title=p['value'],description=p['value'],tags=[],source='',images=[],attributes={'Manufacturer Part':p['mpn'],'Value':p['value'],'Footprint':fp,'FootprintName':json.dumps(dict(name=p['footprint'],uuid=fp,source='')),'Designator':ref[0]+'?','Add into BOM':'yes','Convert to PCB':'yes'}),'META')

# Native default board / design rules, without any former revision artwork.
for raw in (ROOT/'reference/blank.epcb2').read_text(encoding='utf8').splitlines():
 if not raw.strip():continue
 m,b=raw.rstrip('|').split('||',1);m=json.loads(m);b=json.loads(b)
 if m['type']=='PREFERENCE':continue
 if m['type']=='PRIMITIVE' and 'display' not in b:b['display']=True
 if m['type']=='D3_ATTRIBUTE':b.update(boardColor='black',sprayColor='gold')
 row(m['type'],b,m.get('id'))

for n in sorted({q['net'] for p in parts for q in p['pads']}):row('NET',dict(netType=None,specialColor=None,retLine=True,differentialName=None,isPositiveNet=False,equalLengthGroupName=None),json.dumps(['NET',n],separators=(',',':')))
for p in parts:
 ref=p['ref'];cid=uid(ref);fp=uid(ref+'.fp');dev=uid(ref+'.dev')
 row('COMPONENT',dict(partitionId='',groupId=0,layerId=1,x=p['x']/.0254,y=(70-p['y'])/.0254,angle=-p['angle'],attrs={'Reuse Block':'','Group ID':'','Channel ID':'','Unique ID':ref,'DeviceName':json.dumps(dict(name=p['value'],source='',uuid=dev))},locked=False,zIndex=-1,specialColor=None,pinSwap=False,pinSwapInfo={},footprintPrimitives=True),cid)
 for j,q in enumerate(p['pads']):row('PAD_NET',dict(partitionId='',padNet=q['net'],padLen=None,propagationDelay=None,attrsMap={}),json.dumps(['PAD_NET',cid,q['num'],'p'+str(j)],separators=(',',':')))
 for a,key,val in [('a1','Footprint',fp),('a2','Designator',ref),('a0','Device',dev)]:attr(cid,key,val,cid+a)

def path(points):
 xy=[(round(x/.0254,5),round((70-y)/.0254,5)) for x,y in points];return [*xy[0],'L',*[v for p in xy[1:] for v in p]]
common=dict(groupId=0,locked=False,zIndex=-1,netName='',width=0,fillStyle='SOLID')
G=json.loads((OUT/'geometry.json').read_text());S=json.loads((OUT/'native-polygons.json').read_text());R=json.loads((OUT/'routing.json').read_text())
for k,lid in [('F.Cu',1),('B.Cu',2),('F.SilkS',3),('B.SilkS',4),('F.Mask',5),('B.Mask',6)]:
 for i,pts in enumerate(S[k]):row('FILL',{**common,'layerId':lid,'path':[path(pts)]},uid(k+str(i)))
for i,r in enumerate(R['routes']):
 for j,(a,b) in enumerate(zip(r['points'],r['points'][1:])):
  if a==b:continue
  row('LINE',dict(groupId=0,layerId=r['layer']+1,locked=False,zIndex=-1,netName=r['net'],startX=a[0]/.0254,startY=(70-a[1])/.0254,endX=b[0]/.0254,endY=(70-b[1])/.0254,width=r['width']/.0254),uid('track'+str(i)+'.'+str(j)))
for i,v in enumerate(R['vias']):row('VIA',dict(groupId=0,locked=False,netName=v['net'],ruleName='',centerX=v['x']/.0254,centerY=(70-v['y'])/.0254,holeDiameter=.3/.0254,viaDiameter=.6/.0254,viaType='NORMAL',topSolderExpansion=-1000,bottomSolderExpansion=-1000),uid('via'+str(i)))
row('POLY',dict(groupId=0,locked=False,zIndex=-1,netName='',width=.05/.0254,layerId=11,polyType='BOARD_OUTLINE',path=path(G['outline'])),uid('outline'))
row('BOARD',dict(path=[path(G['outline'])]),'BOARD')
row('FILL',{**common,'layerId':12,'path':[['CIRCLE',4.8/.0254,65.2/.0254,1.5/.0254]]},uid('hole'))
pcb=ROOT/'native-project/pcb/PCB1.epcb2';pcb.write_text('\n'.join(rows)+'\n',encoding='utf8',newline='\n')
exe=r'D:\嘉立创\lceda-pro\lceda-pro.exe'
r=subprocess.run([exe,'format','validate','--file',str(pcb),'--max-problems','12'],capture_output=True,text=True,encoding='utf8')
(OUT/'native-format-validation.json').write_text(r.stdout,encoding='utf8');v=json.loads(r.stdout);print(json.dumps({'ok':v.get('value',{}).get('ok'),'summary':v.get('value',{}).get('summary'),'problems':v.get('value',{}).get('problems',[])[:3]},ensure_ascii=False));print('Native board rows',len(rows))
