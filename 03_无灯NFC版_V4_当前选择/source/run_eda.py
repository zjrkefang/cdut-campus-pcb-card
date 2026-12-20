from pathlib import Path
import json,subprocess,sys,base64,zipfile
ROOT=Path(__file__).parent;OUT=ROOT/'output';EXE=r'D:\嘉立创\lceda-pro\lceda-pro.exe'
def call(args):
    r=subprocess.run([EXE,*args],capture_output=True,text=True,encoding='utf8');v=json.loads(r.stdout);assert v['ok'],v;return v
if sys.argv[1]=='open':
    r=call(['open','--path',str(ROOT/'native-project/成都理工大学地图卡_V4_NFC.eprj3'),'--headless','true'])
    (ROOT/'session.json').write_text(json.dumps(r),encoding='utf8');print(r)
elif sys.argv[1]=='invoke':
    s=json.loads((ROOT/'session.json').read_text());sid=s['value'].get('sessionId',s['value'].get('session'))
    r=call(['invoke','--session',sid,'--code-file',str(ROOT/'check_export.js'),'--timeout','90000'])
    v=r['value'];payload=v.get('result',v)
    if isinstance(payload,dict) and 'gerberBase64' in payload:
        b=base64.b64decode(payload.pop('gerberBase64'));(OUT/'CDUT-V4-NFC-Gerber.zip').write_bytes(b)
        with zipfile.ZipFile(OUT/'CDUT-V4-NFC-Gerber.zip') as z:
            assert z.testzip() is None;z.extractall(OUT/'gerber')
    (OUT/'EDA-DRC-and-export.json').write_text(json.dumps(r,ensure_ascii=False,indent=2),encoding='utf8');print(json.dumps(r,ensure_ascii=False))
elif sys.argv[1]=='close':
    s=json.loads((ROOT/'session.json').read_text());sid=s['value'].get('sessionId',s['value'].get('session'))
    print(call(['session','close','--session',sid,'--destroy','true']))
