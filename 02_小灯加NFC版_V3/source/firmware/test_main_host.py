"""Simulated machine/time modules exercise startup, main loop and shutdown."""
from pathlib import Path
import types,sys,runpy
class StopSimulation(Exception):pass
clock=0;records=[];pin_settings=[]
class Pin:
    OUT=1;IN=0;PULL_UP=2
    def __init__(self,num,mode,pull=None,value=None):
        self.num=num;pin_settings.append((num,mode,pull,value))
    def value(self):
        # A mode tap, then a next-station tap, then a held brightness key.
        if self.num==27:return int(not(900<=clock<1020))
        if self.num==28:return int(not(1600<=clock<1720 or 2200<=clock<3200))
        return 0
class NeoPixel:
    def __init__(self,pin,n,bpp,timing):
        assert pin.num==26 and n==8 and bpp==3 and timing==1
        self.data=[(0,0,0)]*n
    def fill(self,c):self.data=[c]*8
    def __setitem__(self,i,c):self.data[i]=c
    def write(self):records.append(list(self.data))
def sleep_ms(ms):
    global clock
    clock+=ms
    if clock>4200:raise StopSimulation()
def sleep_us(us):assert us>=350
modules={n:sys.modules.get(n) for n in ('machine','neopixel','time')}
sys.modules['machine']=types.SimpleNamespace(Pin=Pin)
sys.modules['neopixel']=types.SimpleNamespace(NeoPixel=NeoPixel)
sys.modules['time']=types.SimpleNamespace(ticks_ms=lambda:clock,ticks_diff=lambda a,b:a-b,sleep_ms=sleep_ms,sleep_us=sleep_us)
try:
    try:runpy.run_path(str(Path(__file__).with_name('main.py')),run_name='__main__')
    except StopSimulation:pass
finally:
    for n,v in modules.items():
        if v is None:sys.modules.pop(n,None)
        else:sys.modules[n]=v
assert len(records)>100
assert records[0]==records[-1]==[(0,0,0)]*8
assert any(any(sum(c)>0 for c in f) for f in records)
assert all(0<=v<=28 for f in records for c in f for v in c)
assert {p[0] for p in pin_settings}=={26,27,28}
print('PASS: simulated main startup, GPIO map, buttons, frame writes, shutdown blackout; not MCU timing/hardware validation')
