from design import *
from PIL import Image,ImageDraw,ImageFont,ImageFilter,ImageChops
import shutil,zipfile,hashlib,subprocess,sys

for name in ('electrical-validation.json','CAM-validation.json'):
 r=json.loads((OUT/name).read_text(encoding='utf8'));assert r['passed'],name
f=json.loads((OUT/'native-format-validation.json').read_text(encoding='utf8'));assert f['value']['ok'] and f['value']['summary']['error']==0 and f['value']['summary']['warning']==0
e=json.loads((OUT/'check_export-result.json').read_text(encoding='utf8'));assert e['ok'] and e['value']['drc']==[] and e['value']['counts']==dict(components=28,pads=91)
tests=[]
for name in ('test_effects.py','test_main_host.py'):
 r=subprocess.run([sys.executable,'-X','utf8',str(ROOT/'firmware'/name)],capture_output=True,text=True,encoding='utf8');assert r.returncode==0,r.stdout+r.stderr;tests.append(dict(name=name,passed=True,output=r.stdout.strip()))
(OUT/'firmware-validation.json').write_text(json.dumps(dict(passed=True,scope='Host simulation only; MCU peripherals / real LED waveform not tested',tests=tests),indent=2),encoding='utf8')

# A small, clearly labelled animation shows the intended landmark sequence.
base=Image.open(OUT/'assembled-preview.png').convert('RGB').resize((1100,770),Image.Resampling.LANCZOS)
frames=[]
for i in range(8):
 im=base.copy();glow=Image.new('RGB',im.size);d=ImageDraw.Draw(glow)
 for j,p in enumerate([p for p in parts if p['ref'].startswith('D')]):
  if (i-j)%8>2:continue
  gain=[1,.22,.06][(i-j)%8];x,y=p['x']*11,p['y']*11;r=15
  col=tuple(int(c*gain) for c in (40,220,175));d.ellipse((x-r,y-r,x+r,y+r),fill=col)
 im=ImageChops.screen(im,glow.filter(ImageFilter.GaussianBlur(11)))
 d=ImageDraw.Draw(im);font=ImageFont.truetype(r'C:\Windows\Fonts\simhei.ttf',18)
 d.rounded_rectangle((14,663,435,710),radius=8,fill='#153840')
 d.text((26,676),'巡游灯效模拟 · 非实物拍摄',font=font,fill='#eee8d9')
 frames.append(im)
frames[0].save(OUT/'lighting-demo.gif',save_all=True,append_images=frames[1:],duration=320,loop=0,disposal=2)

summary=dict(release='V3 functional prototype',board_mm=[100,70,1.6],assembly_parts=28,pads=91,vias=36,eda_drc_issues=0,independent_connectivity_passed=True,cam_passed=True,firmware_host_tests_passed=True,nfc='blank independent NTAG213 adhesive tag <=22mm; must purchase separately',hardware_tested=False,known_limits=['No physical prototype / temperature / USB current / NFC range measurement','SMT component supplier mapping and rotation require assembly-house review','Native editable PCB; labelled-net schematic PDF/SVG and netlist provided separately'])
(OUT/'release-validation.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2),encoding='utf8')
dest=ROOT/'CDUT-Night-Walk-v3-prototype';dest.mkdir(exist_ok=True)
def cp(src,rel):
 t=dest/rel;t.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(src,t)
cp(ROOT/'README-打样与使用.md','README-打样与使用.md')
cp(OUT/'CDUT-V3-Gerber.zip','CDUT-V3-Gerber.zip')
for p in (ROOT/'docs').glob('*'):cp(p,'docs/'+p.name)
for name in ('main.py','effects.py','test_effects.py','test_main_host.py'):cp(ROOT/'firmware'/name,'firmware/'+name)
for name in ('assembled-preview.png','board-front.png','CAM-front.png','CAM-back.png','CAM-front.svg','CAM-back.svg','lighting-demo.gif'):
 cp(OUT/name,'preview/'+name)
for p in OUT.glob('*validation.json'):cp(p,'validation/'+p.name)
cp(OUT/'check_export-result.json','validation/EDA-DRC-and-export.json')
cp(ROOT/'native-project/成都理工大学校园地图纪念卡.eprj3','native-project/成都理工大学校园地图纪念卡.eprj3')
cp(ROOT/'native-project/pcb/PCB1.epcb2','native-project/pcb/PCB1.epcb2')

# Bundle a standalone reproduction tree, including the prior revision geometry as input.
for name in ('design.py','route.py','build.py','artlib.py','native.py','verify.py','cam.py','documents.py','run_eda.py','normalize_export.py','check_export.js','package.py'):
 cp(ROOT/name,'source/'+name)
for name in ('blank.epcb2','v2-geometry.json'):cp(ROOT/'reference'/name,'source/reference/'+name)
for name in ('routing.json','geometry.json','native-polygons.json','expected-cam.json','circuit.json'):
 if (OUT/name).exists():cp(OUT/name,'source/output/'+name)
cp(ROOT/'native-project/成都理工大学校园地图纪念卡.eprj3','source/native-project/成都理工大学校园地图纪念卡.eprj3')
cp(ROOT/'native-project/pcb/PCB1.epcb2','source/native-project/pcb/PCB1.epcb2')
for name in ('main.py','effects.py','test_effects.py','test_main_host.py'):cp(ROOT/'firmware'/name,'source/firmware/'+name)
(dest/'source/REPRODUCE.md').write_text('''# Reproduction

Python dependencies: shapely, numpy, Pillow, fonttools, pymupdf, gerbonara.
Windows font path: C:/Windows/Fonts/simhei.ttf. Update the EDA executable and Python paths for your machine.

Run design.py, route.py, verify.py, build.py, native.py, documents.py in that order.
Then run run_eda.py open; run_eda.py invoke check_export.js; cam.py; run_eda.py close.
package.py is a release packager intended for the authoring workspace and expects all validation reports and previews; the editable production files are already in the package parent directory.

The embedded V2 geometry is an input reference. V2 was preserved in the original workspace.
The source/native-project copy exists for reproduction; the package-root native-project is the user-facing deliverable.
''',encoding='utf8')
manifest=[]
for p in sorted(dest.rglob('*')):
 if p.is_file() and p.name!='SHA256SUMS.txt':manifest.append(hashlib.sha256(p.read_bytes()).hexdigest()+'  '+p.relative_to(dest).as_posix())
(dest/'SHA256SUMS.txt').write_text('\n'.join(manifest)+'\n',encoding='utf8')
zipout=ROOT/'CDUT-Night-Walk-v3-prototype.zip'
with zipfile.ZipFile(zipout,'w',zipfile.ZIP_DEFLATED,compresslevel=8) as z:
 for p in sorted(dest.rglob('*')):
  if p.is_file():z.write(p,arcname=dest.name+'/'+p.relative_to(dest).as_posix())
with zipfile.ZipFile(zipout) as z:assert z.testzip() is None
print(json.dumps(summary,ensure_ascii=False,indent=2));print(zipout,zipout.stat().st_size,'bytes',len(manifest)+1,'files')
