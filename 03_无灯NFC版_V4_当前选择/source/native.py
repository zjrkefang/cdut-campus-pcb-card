from pathlib import Path
import json,uuid,subprocess
ROOT=Path(__file__).parent;OUT=ROOT/'output';BID='a7e21654c4094d23'
rows=[];ticket=20000
for raw in (ROOT/'reference/blank.epcb2').read_text(encoding='utf8').splitlines():
    if not raw.strip():continue
    meta,body=raw.rstrip('|').split('||',1);m=json.loads(meta);b=json.loads(body)
    if m['type']=='PREFERENCE':continue
    if m['type']=='PRIMITIVE' and 'display' not in b:b['display']=True
    if m['type']=='DOCHEAD':b.update(uuid=BID,client='cdut-nfc-v4',version='1')
    if m['type']=='META':b['title']='CDUT-NFC-V4'
    if m['type']=='D3_ATTRIBUTE':b.update(boardColor='black',sprayColor='silver')
    rows.append(json.dumps(m,separators=(',',':'))+'||'+json.dumps(b,ensure_ascii=False,separators=(',',':'))+'|')
def uid(s):return uuid.uuid5(uuid.NAMESPACE_DNS,'cdut.nfc.v4.'+s).hex[:16]
def row(t,b,key):
    global ticket
    ticket+=1;rows.append(json.dumps(dict(type=t,ticket=ticket,id=key),separators=(',',':'))+'||'+json.dumps(b,ensure_ascii=False,separators=(',',':'))+'|')
def path(points):
    xy=[(round(x/.0254,5),round((70-y)/.0254,5)) for x,y in points]
    return [*xy[0],'L',*[v for p in xy[1:] for v in p]]
data=json.loads((OUT/'geometry.json').read_text(encoding='utf8'));simple=json.loads((OUT/'native-polygons.json').read_text(encoding='utf8'))
common=dict(groupId=0,locked=False,zIndex=-1,netName='',width=0,fillStyle='SOLID')
for k,num in [('F.Cu',1),('B.Cu',2),('F.SilkS',3),('B.SilkS',4),('F.Mask',5),('B.Mask',6)]:
    for i,p in enumerate(simple[k]):row('FILL',{**common,'layerId':num,'path':[path(p)]},uid(k+str(i)))
row('POLY',dict(groupId=0,locked=False,zIndex=-1,netName='',width=.05/.0254,layerId=11,polyType='BOARD_OUTLINE',path=path(data['outline'])),uid('outline'))
row('BOARD',dict(path=[path(data['outline'])]),'BOARD')
row('FILL',{**common,'layerId':12,'path':[['CIRCLE',4.8/.0254,65.2/.0254,1.5/.0254]]},uid('hole'))
pcb=ROOT/'native-project/pcb/PCB1.epcb2';pcb.write_text('\n'.join(rows)+'\n',encoding='utf8',newline='\n')
r=subprocess.run([r'D:\嘉立创\lceda-pro\lceda-pro.exe','format','validate','--file',str(pcb),'--max-problems','12'],capture_output=True,text=True,encoding='utf8')
(OUT/'native-format-validation.json').write_text(r.stdout,encoding='utf8');v=json.loads(r.stdout)
assert v['ok'] and v['value']['ok'] and v['value']['summary']['error']==0 and v['value']['summary']['warning']==0,v
print(json.dumps(v,ensure_ascii=False));print('Native rows:',len(rows))
