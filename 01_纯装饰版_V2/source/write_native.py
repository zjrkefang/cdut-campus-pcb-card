from pathlib import Path
import json,uuid,shutil,subprocess
ROOT=Path(__file__).parent;OUT=ROOT/'output'
project=ROOT/'native-project'
pcb=project/'pcb'/'PCB1.epcb2'
backup=ROOT/'reference'/'blank.epcb2'
if not backup.exists():shutil.copy2(pcb,backup)
rows=[];ticket=10000
for raw in backup.read_text(encoding='utf8').splitlines():
 if not raw.strip():continue
 meta,body=raw.rstrip('|').split('||',1);m=json.loads(meta);b=json.loads(body)
 if m['type']=='PREFERENCE':continue # optional UI preferences; native default omits a schema-required field
 if m['type']=='PRIMITIVE' and 'display' not in b:b['display']=True
 if m['type']=='D3_ATTRIBUTE':b.update(boardColor='black',sprayColor='gold')
 rows.append(json.dumps(m,separators=(',',':'))+'||'+json.dumps(b,ensure_ascii=False,separators=(',',':'))+'|')
def row(typ,data,id=None):
 global ticket
 ticket+=1
 return json.dumps({'type':typ,'id':id or uuid.uuid4().hex[:16],'ticket':ticket},ensure_ascii=False,separators=(',',':'))+'||'+json.dumps(data,ensure_ascii=False,separators=(',',':'))+'|'
def path(points):
 xy=[(round(x/.0254,5),round((70-y)/.0254,5)) for x,y in points]
 return [*xy[0],'L',*[v for p in xy[1:] for v in p]]
data=json.loads((OUT/'geometry.json').read_text())
simple=json.loads((OUT/'native-polygons.json').read_text())
common={'groupId':0,'locked':False,'zIndex':-1,'netName':'','width':0,'fillStyle':'SOLID'}
for layer,num in [('F.Cu',1),('B.Cu',2),('F.SilkS',3),('B.SilkS',4),('F.Mask',5),('B.Mask',6)]:
 # Each connected region is independently selectable and editable.
 for points in simple[layer]:rows.append(row('FILL',{**common,'layerId':num,'path':[path(points)]}))
rows.append(row('POLY',{'groupId':0,'locked':False,'zIndex':-1,'netName':'','width':.05/.0254,'layerId':11,'polyType':'BOARD_OUTLINE','path':path(data['outline'])}))
rows.append(row('BOARD',{'path':[path(data['outline'])]},'BOARD'))
rows.append(row('FILL',{**common,'layerId':12,'path':[['CIRCLE',4.8/.0254,65.2/.0254,1.5/.0254]]}))
pcb.write_text('\n'.join(rows)+'\n',encoding='utf8',newline='\n')
exe=r'D:\嘉立创\lceda-pro\lceda-pro.exe'
r=subprocess.run([exe,'format','validate','--file',str(pcb),'--max-problems','12'],capture_output=True,text=True,encoding='utf8')
(OUT/'native-format-validation.json').write_text(r.stdout,encoding='utf8')
print(r.stdout);print('Wrote native board:',pcb)
