"""Pure effects / button logic shared by MicroPython firmware and desktop tests."""
import math
N=8
LEVELS=(8,16,28)  # 8-bit maximum per colour; deliberately capped for first prototype.
PALETTE=((24,220,184),(56,164,255),(196,112,255),(255,168,56),
         (255,95,95),(255,208,96),(80,224,140),(72,196,255))

def frame(mode,elapsed,selected=0,level=1,enabled=True):
    if not enabled:return [(0,0,0)]*N
    cap=LEVELS[level%len(LEVELS)];out=[]
    for i in range(N):
        color=PALETTE[i]
        if mode==0:
            head=(elapsed//320)%N;dist=(head-i)%N
            gain=(1,.23,.06)[dist] if dist<3 else .005
        elif mode==1:gain=.08+.92*(.5-.5*math.cos((elapsed%3600)*2*math.pi/3600))
        elif mode==2:gain=.65
        else:gain=1 if i==selected%N else .015
        out.append(tuple(max(0,min(cap,int(c*cap*gain/255))) for c in color))
    return out

class Button:
    def __init__(self):
        self.raw=1;self.stable=1;self.changed=0;self.pressed=0;self.long_sent=False
    def update(self,raw,now):
        # now is a monotonic elapsed counter built with ticks_diff in main.py.
        if raw!=self.raw:self.raw=raw;self.changed=now
        event=None
        if raw!=self.stable and now-self.changed>=30:
            self.stable=raw
            if raw==0:self.pressed=now;self.long_sent=False
            elif not self.long_sent:event='short'
        if self.stable==0 and not self.long_sent and now-self.pressed>=800:
            self.long_sent=True;event='long'
        return event
