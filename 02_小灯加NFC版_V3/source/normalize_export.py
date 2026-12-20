"""Remove only a proven redundant via-only drill supplement from EDA output."""
from pathlib import Path
from gerbonara import ExcellonFile
import zipfile,shutil,json,hashlib,warnings
ROOT=Path(__file__).parent;OUT=ROOT/'output'
def normalize():
 main=OUT/'gerber/Drill_PTH_Through.DRL';extra=OUT/'gerber/Drill_PTH_Through_Via.DRL'
 if not extra.exists():return
 with warnings.catch_warnings():
  warnings.simplefilter('ignore');a=ExcellonFile.open(main);b=ExcellonFile.open(extra)
 def coords(f):return {(round(o.x,5),round(o.y,5),round(o.tool.diameter,5)) for o in f.objects}
 aa,bb=coords(a),coords(b)
 assert len(aa)==50 and len(bb)==36 and bb.issubset(aa),'Via drill supplement was not redundant; inspect export'
 archive=OUT/'CDUT-V3-Gerber.zip';raw=OUT/'CDUT-V3-EDA-raw-Gerber.zip';shutil.copy2(archive,raw)
 tmp=OUT/'CDUT-V3-Gerber-clean.tmp.zip'
 with zipfile.ZipFile(raw) as zi,zipfile.ZipFile(tmp,'w',zipfile.ZIP_DEFLATED) as zo:
  for item in zi.infolist():
   if Path(item.filename).name=='Drill_PTH_Through_Via.DRL':continue
   zo.writestr(item,zi.read(item.filename))
 tmp.replace(archive)
 extra.unlink()
 report=dict(passed=True,change='Removed redundant via-only drill supplement after exact coordinate/diameter subset check',main_plated_drills=50,removed_duplicate_drill_entries=36,raw_sha256=hashlib.sha256(raw.read_bytes()).hexdigest(),production_sha256=hashlib.sha256(archive.read_bytes()).hexdigest())
 (OUT/'export-normalization-validation.json').write_text(json.dumps(report,indent=2),encoding='utf8');print(report)
if __name__=='__main__':normalize()
