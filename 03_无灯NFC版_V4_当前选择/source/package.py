from pathlib import Path
import json,shutil,hashlib,zipfile,csv,io
from PIL import Image,ImageDraw,ImageFont
ROOT=Path(__file__).parent;OUT=ROOT/'output';DOC=ROOT/'docs'
for name in ('design-validation.json','CAM-validation.json'):
    assert json.loads((OUT/name).read_text(encoding='utf8'))['passed'],name
v=json.loads((OUT/'native-format-validation.json').read_text(encoding='utf8'))
assert v['value']['ok'] and v['value']['summary']['error']==0 and v['value']['summary']['warning']==0
e=json.loads((OUT/'EDA-DRC-and-export.json').read_text(encoding='utf8'))
assert e['ok'] and e['value']['drc']==[] and e['value']['counts']==dict(components=0,pads=0,vias=0)
cam=json.loads((OUT/'CAM-validation.json').read_text(encoding='utf8'))
assert cam['production_zip_sha256']==hashlib.sha256((OUT/'CDUT-V4-NFC-Gerber.zip').read_bytes()).hexdigest()
prior=json.loads((ROOT/'reference/prior-release-hashes.json').read_text(encoding='utf8'))
for name,digest in prior.items():assert hashlib.sha256((ROOT.parent.parent/name).read_bytes()).hexdigest()==digest,name
with (DOC/'配件清单.csv').open('w',encoding='utf-8-sig',newline='') as f:
    w=csv.writer(f);w.writerow(['配件','每卡数量','要求','安装','是否随PCB裸板提供'])
    w.writerow(['NTAG213 空白可写 NFC 成品贴纸',1,'圆形完整外径≤22 mm；含天线；不锁定；非裸芯片','背面白圈内粘贴；之后手机写入','否，另购'])
im=Image.open(OUT/'back-silver.png').convert('RGB');d=ImageDraw.Draw(im)
x,y=13.5*22,50.8*22;r=11*22
d.ellipse((x-r,y-r,x+r,y+r),fill='#e8eadf',outline='#c5c9b6',width=4)
ft=lambda s:ImageFont.truetype(r'C:\Windows\Fonts\simhei.ttf',s)
for text,yy,sz in [('NTAG213',y-70,36),('空白 NFC 贴纸',y-13,29),('另购 · ≤22mm',y+42,25)]:
    d.text((x,yy),text,font=ft(sz),fill='#284148',anchor='mm')
d.rounded_rectangle((625,1010,1385,1100),radius=10,fill='#e8eadf')
d.text((650,1030),'贴纸示意：背面左下角白圈内居中粘贴',font=ft(31),fill='#284148')
d.line([(620,1050),(550,1075)],fill='#e8eadf',width=5)
im.save(DOC/'NFC贴纸位置.png')
summary=dict(release='V4 passive NFC / no LEDs',board_mm=[100,70,1.6],soldered_components=0,pads=0,vias=0,plated_holes=0,npth=1,eda_drc_issues=0,cam_passed=True,nfc_both_layers_copper_free=True,nfc_tag='NTAG213 complete adhesive tag <=22mm, purchased separately, blank and unlocked',hardware_tested=False,prior_versions_preserved=True)
(OUT/'release-validation.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2),encoding='utf8')
dest=ROOT/'CDUT-Campus-NFC-v4';dest.mkdir(exist_ok=True)
def cp(src,rel):
    t=dest/rel;t.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(src,t)
cp(ROOT/'README-下单与NFC使用.md','README-下单与NFC使用.md')
cp(OUT/'CDUT-V4-NFC-Gerber.zip','CDUT-V4-NFC-Gerber.zip')
for p in DOC.iterdir():
    if p.is_file():cp(p,'docs/'+p.name)
for p in OUT.iterdir():
    if p.suffix in ('.png','.svg'):cp(p,'preview/'+p.name)
    if p.name.endswith('validation.json') or p.name=='EDA-DRC-and-export.json':cp(p,'validation/'+p.name)
cp(ROOT/'native-project/成都理工大学地图卡_V4_NFC.eprj3','native-project/成都理工大学地图卡_V4_NFC.eprj3')
cp(ROOT/'native-project/pcb/PCB1.epcb2','native-project/pcb/PCB1.epcb2')
for name in ('build.py','native.py','run_eda.py','check_export.js','cam.py','artlib.py','package.py'):
    cp(ROOT/name,'source/'+name)
for name in ('blank.epcb2','v2-geometry.json','prior-release-hashes.json'):cp(ROOT/'reference'/name,'source/reference/'+name)
cp(OUT/'geometry.json','source/output/geometry.json')
cp(ROOT/'native-project/成都理工大学地图卡_V4_NFC.eprj3','source/native-project/成都理工大学地图卡_V4_NFC.eprj3')
cp(ROOT/'native-project/pcb/PCB1.epcb2','source/native-project/pcb/PCB1.epcb2')
(dest/'source/REPRODUCE.md').write_text('''# Reproduce V4

Python dependencies: shapely, Pillow, fonttools, gerbonara.
Windows font used: C:/Windows/Fonts/simhei.ttf. Update local font / EDA executable paths when moving machines.

Run build.py, native.py, run_eda.py open, run_eda.py invoke, run_eda.py close, then cam.py.
If EDA reports the board is not ready, retry invoke after opening.
The package-root native-project is the editable deliverable; this copy is for reproduction.
The full V2 geometry input is bundled and no V2/V3 workspace directory is required.
package.py performs authoring-workspace checks against prior release ZIP hashes and is not needed to regenerate the PCB or Gerber.

Gerber does not encode the order's selected finish or final board thickness. Use the Chinese README when ordering.
''',encoding='utf8')
lines=[]
for p in sorted(dest.rglob('*')):
    if p.is_file() and p.name!='SHA256SUMS.txt':lines.append(hashlib.sha256(p.read_bytes()).hexdigest()+'  '+p.relative_to(dest).as_posix())
(dest/'SHA256SUMS.txt').write_text('\n'.join(lines)+'\n',encoding='utf8')
archive=ROOT/'CDUT-Campus-NFC-v4.zip'
with zipfile.ZipFile(archive,'w',zipfile.ZIP_DEFLATED,compresslevel=8) as z:
    for p in sorted(dest.rglob('*')):
        if p.is_file():z.write(p,arcname=dest.name+'/'+p.relative_to(dest).as_posix())
with zipfile.ZipFile(archive) as z:
    assert z.testzip() is None
    for line in lines:
        digest,name=line.split('  ',1);assert hashlib.sha256(z.read(dest.name+'/'+name)).hexdigest()==digest,name
    with zipfile.ZipFile(io.BytesIO(z.read(dest.name+'/CDUT-V4-NFC-Gerber.zip'))) as g:
        assert g.testzip() is None
        drills=[n for n in g.namelist() if n.lower().endswith('.drl')]
        assert len(drills)==1,drills
print(json.dumps(summary,ensure_ascii=False,indent=2))
print(archive.resolve(),archive.stat().st_size,'bytes',len(lines)+1,'files; ZIP CRC and all manifest hashes passed.')
