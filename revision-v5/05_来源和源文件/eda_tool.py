from pathlib import Path
import subprocess,json,sys,base64,zipfile
ROOT=Path(__file__).parent;EXE=r'D:\嘉立创\lceda-pro\lceda-pro.exe'
def cli(*args):
    r=subprocess.run([EXE,*args],capture_output=True,text=True,encoding='utf8',timeout=180)
    if not r.stdout.strip():raise RuntimeError(repr((r.returncode,r.stderr)))
    v=json.loads(r.stdout);assert v.get('ok'),v;return v
if sys.argv[1]=='rebuild':
    for s in cli('session','list')['value']:
        if s['status']=='alive' and 'revision-v5' in (s.get('path') or ''):cli('session','close','--session',s['sessionId'],'--destroy','true')
    for script in ['design.py','native.py']:
        r=subprocess.run([sys.executable,'-X','utf8',str(ROOT/script)],capture_output=True,text=True,encoding='utf8');assert r.returncode==0,r.stdout+r.stderr
    v=cli('open','--path',str(ROOT/'native-project/成都理工大学地图卡_V5_NFC感应灯_待实测.eprj3'),'--headless','false')
    (ROOT/'session.json').write_text(json.dumps(v,ensure_ascii=False,indent=2),encoding='utf8');print(v)
elif sys.argv[1]=='docs':
    for spec in sys.argv[2:]:
        cls,_,method=spec.partition('.')
        v=cli('doc','api','--class-name',cls,*(['--method-name',method] if method else []))
        (ROOT/'reference'/(spec+'.json')).write_text(json.dumps(v,ensure_ascii=False,indent=2),encoding='utf8')
        print(json.dumps(v,ensure_ascii=False))
elif sys.argv[1]=='invoke':
    ss=cli('session','list')['value'];s=next(s for s in ss if s['status']=='alive' and 'revision-v5' in (s.get('path') or ''))
    (ROOT/'session.json').write_text(json.dumps({'value':s},ensure_ascii=False,indent=2),encoding='utf8')
    v=cli('invoke','--session',s['sessionId'],'--code-file',str(ROOT/sys.argv[2]),'--timeout','120000')
    payload=v.get('value',{}).get('result',v.get('value'))
    if isinstance(payload,dict):
        if 'files' in payload:
            for f in payload['files']:(ROOT/'output'/f['name']).write_bytes(base64.b64decode(f.pop('data')))
        for k,name in [('gerberBase64','CDUT-V5-NFC-Light-ENGINEERING-Gerber.zip'),('schematicBase64','V5原理图.pdf')]:
            if k in payload:
                data=base64.b64decode(payload.pop(k));(ROOT/'output'/name).write_bytes(data)
                if name.endswith('.zip'):
                    with zipfile.ZipFile(ROOT/'output'/name) as z:z.extractall(ROOT/'output/gerber')
    (ROOT/'output'/(Path(sys.argv[2]).stem+'.json')).write_text(json.dumps(v,ensure_ascii=False,indent=2),encoding='utf8')
    if isinstance(payload,dict):print(json.dumps({k:v for k,v in payload.items() if k not in ['before','after','netlist','pcbNetlist']},ensure_ascii=False)[:10000])
    else:print(json.dumps(v,ensure_ascii=False)[:5000])
