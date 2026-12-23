from design import *
import csv,hashlib,zipfile,pymupdf

PACKAGE=ROOT/'成都理工大学V5-NFC感应亮灯-工程样板'
PACKAGE.mkdir(exist_ok=True)
N=PACKAGE/'01_嘉立创原生工程';G=PACKAGE/'02_工程样板打样';P=PACKAGE/'03_预览与原理图';V=PACKAGE/'04_检查记录';S=PACKAGE/'05_来源和源文件'
for d in [G,P,V,S]:d.mkdir(exist_ok=True)
assert json.loads((OUT/'CAM-validation.json').read_text(encoding='utf8'))['passed']
assert json.loads((OUT/'geometry-validation.json').read_text(encoding='utf8'))['passed']
sch=json.loads(json.loads((OUT/'inspect.json').read_text(encoding='utf8'))['value']['netlist'])['components']
pcb=json.loads(json.loads((OUT/'export.json').read_text(encoding='utf8'))['value']['pcbNetlist'])['components']
expected={p['ref']:{q['num']:q['net'] if not q['net'].startswith('NC_') else '' for q in p['pads']} for p in parts}
observed={}
assert len(sch)==len(pcb)==7
for cid,c in sch.items():
    ref=c['props']['Designator'];a={k:v['net'] for k,v in c['pinInfoMap'].items()};b={k:v['net'] for k,v in pcb[cid]['pinInfoMap'].items()}
    assert a==b==expected[ref],(ref,a,b,expected[ref]);observed[ref]=a
(OUT/'netlist-validation.json').write_text(json.dumps(dict(passed=True,components=7,pins=sum(map(len,observed.values())),pin_networks=observed),ensure_ascii=False,indent=2),encoding='utf8')
shutil.copytree(ROOT/'native-project',N,dirs_exist_ok=True)
shutil.copy2(ROOT/'README-先看这里.md',PACKAGE/'README-先看这里.md')
shutil.copy2(OUT/'CDUT-V5-NFC-Light-ENGINEERING-Gerber.zip',G)
assembled=[p for p in parts if not p.get('printed') and not p.get('dnp')]
with (G/'BOM-五项实际装配.csv').open('w',encoding='utf-8-sig',newline='') as f:
    w=csv.writer(f);w.writerow(['Comment','Designator','Footprint','Manufacturer Part','Quantity','LCSC Part #','备注'])
    for p in assembled:w.writerow([p['value'],p['ref'],p['footprint'],p['mpn'],1,'','需嘉立创匹配库存与封装；未核验料号价格'])
rows=list(csv.DictReader((OUT/'EDA-PickAndPlace-ALL-UTF16.tsv').open(encoding='utf-16'),delimiter='\t'))
with (G/'PickAndPlace-五项实际装配.csv').open('w',encoding='utf-8-sig',newline='') as f:
    w=csv.writer(f);w.writerow(['Designator','Mid X','Mid Y','Layer','Rotation'])
    kept=[r for r in rows if r['Designator'] in {p['ref'] for p in assembled}];assert len(kept)==5
    for r in kept:
        p=next(p for p in assembled if p['ref']==r['Designator'])
        assert abs(float(r['Mid X'].replace('mm',''))-p['x'])<.001 and abs(float(r['Mid Y'].replace('mm',''))-(70-p['y']))<.001
        w.writerow([r[k] for k in ['Designator','Mid X','Mid Y','Layer','Rotation']])
(G/'装配注意.txt').write_text('工程样板，射频/亮度/读距未实测。C3不装；ANT1是PCB铜线，不采购不贴装。\nU1左上1脚（白点），D1左K右A。坐标原点左下，正面看X向右Y向上。嘉立创匹配库旋转角须结合极性人工复核。\nBOM中立创料号为空，需报价时匹配；当前库存价格未核验。\nGerber已去掉C3/ANT1的钢网开口，重新由EDA导出需再排除。\n请先阅读根目录README。',encoding='utf8')
doc=pymupdf.open(OUT/'V5原理图.pdf');doc[0].get_pixmap(matrix=pymupdf.Matrix(2,2)).save(OUT/'V5原理图.png');doc.close()
for name in ['V5正反面预览.png','front.svg','back.svg','front.png','back.png','CAM-front.png','CAM-back.png','V5原理图.pdf','V5原理图.png']:shutil.copy2(OUT/name,P/name)
for name in ['geometry-validation.json','netlist-validation.json','CAM-validation.json','inspect.json','export.json','stencil-adjustment.json','epcb2-format.json','esch2-format.json','design.json']:shutil.copy2(OUT/name,V/name)
for name in ['design.py','native.py','artlib.py','verify_geometry.py','verify_cam.py','finish_cam.py','eda_tool.py','inspect.js','sync.js','export.js','view.js','package.py']:shutil.copy2(ROOT/name,S/name)
sr=S/'reference';sr.mkdir(exist_ok=True)
for name in ['NT3H2111_2211.pdf','AN11578.pdf','APT1608SURCK.pdf','TSSOP-8_3x3mm_P0.65mm.kicad_mod']:shutil.copy2(REF/name,sr/name)
shutil.copy2(BASE/'college-update/revision-v4/reference/v2-geometry.json',sr/'v2-geometry.json')
shutil.copy2(BASE/'college-update/revision-v3/reference/blank.epcb2',sr/'blank.epcb2')
shutil.copy2(BASE/'college-update/revision-v3/native-project/成都理工大学校园地图纪念卡.eprj3',sr/'project-template.eprj3')
manifest=[]
for p in sorted(PACKAGE.rglob('*')):
    if p.is_file() and p.name!='SHA256.json':manifest.append(dict(path=p.relative_to(PACKAGE).as_posix(),sha256=hashlib.sha256(p.read_bytes()).hexdigest(),bytes=p.stat().st_size))
(PACKAGE/'SHA256.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2),encoding='utf8')
target=ROOT/(PACKAGE.name+'.zip')
with zipfile.ZipFile(target,'w',zipfile.ZIP_DEFLATED) as z:
    for p in sorted(PACKAGE.rglob('*')):
        if p.is_file():z.write(p,p.relative_to(ROOT))
with zipfile.ZipFile(target) as z:assert z.testzip() is None
print('Packaged',target,'bytes',target.stat().st_size,'files',len(manifest)+1)
