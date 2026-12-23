"""Remove stencil apertures for the printed antenna and unpopulated C3 only."""
from design import *
import zipfile,shutil
from gerbonara import GerberFile
z=OUT/'CDUT-V5-NFC-Light-ENGINEERING-Gerber.zip'
if not (OUT/'EDA-original-Gerber.zip').exists():shutil.copy2(z,OUT/'EDA-original-Gerber.zip')
p=OUT/'gerber/Gerber_TopPasteMaskLayer.GTP';f=GerberFile.open(p)
omit=[q for part in parts if part.get('printed') or part.get('dnp') for q in part['pads']]
removed=[];kept=[]
for o in f.objects:
    if any(abs(o.x-q['gx'])<.001 and abs(70-o.y-q['gy'])<.001 for q in omit):removed.append([o.x,70-o.y])
    else:kept.append(o)
assert len(removed) in [0,4] and len(kept)==16,(removed,len(kept))
f.objects=kept;f.save(p)
# Export provides both all-PTH and via-only drill files; this board has only via PTH.
drillall=OUT/'gerber/Drill_PTH_Through.DRL';drillvia=OUT/'gerber/Drill_PTH_Through_Via.DRL'
if drillvia.exists():
    content=lambda fp:[s for s in fp.read_text().splitlines() if not s.startswith(';')]
    assert content(drillall)==content(drillvia)
    drillvia.unlink()
with zipfile.ZipFile(z,'w',zipfile.ZIP_DEFLATED) as a:
    for fp in sorted((OUT/'gerber').iterdir()):a.write(fp,fp.name)
(OUT/'stencil-adjustment.json').write_text(json.dumps(dict(removed_apertures_front_mm=[[q['gx'],q['gy']] for q in omit],reason='C3 is DNP; ANT1 is copper printed on PCB, not an assembled component',duplicate_drill_removed='Drill_PTH_Through_Via.DRL duplicates the all-PTH file on this board; verified identical coordinates',native_reexport_note='EDA export includes these apertures despite negative paste expansion; repeat exclusion when re-exporting',remaining_apertures=16),ensure_ascii=False,indent=2),encoding='utf8')
print('Stencil apertures removed:',removed)
