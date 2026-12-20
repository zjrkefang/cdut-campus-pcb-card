"""XIAO RP2040 / CDUT V3. Copy this and effects.py to the module root."""
from machine import Pin
import neopixel,time
from effects import Button,frame

pixels=neopixel.NeoPixel(Pin(26,Pin.OUT,value=0),8,bpp=3,timing=1)
mode_key=Pin(27,Pin.IN,Pin.PULL_UP)
next_key=Pin(28,Pin.IN,Pin.PULL_UP)
buttons=(Button(),Button())
mode=0;selected=0;level=1;enabled=True
pixels.fill((0,0,0));pixels.write();time.sleep_us(350)
print('CDUT Night Walk V3: mode=GP27, next=GP28, data=GP26')
time.sleep_ms(500)
now=0;last=time.ticks_ms();next_frame=0
try:
    while True:
        tick=time.ticks_ms();now+=time.ticks_diff(tick,last);last=tick
        e=buttons[0].update(mode_key.value(),now)
        if e=='short':mode=(mode+1)%4;enabled=True
        elif e=='long':enabled=not enabled
        e=buttons[1].update(next_key.value(),now)
        if e=='short':selected=(selected+1)%8;mode=3;enabled=True
        elif e=='long':level=(level+1)%3
        if now>=next_frame:
            for i,c in enumerate(frame(mode,now,selected,level,enabled)):pixels[i]=c
            pixels.write()
            time.sleep_us(350)  # V6 datasheet reset latch >280 microseconds.
            next_frame=now+25
        time.sleep_ms(5)
finally:
    pixels.fill((0,0,0));pixels.write();time.sleep_us(350)
