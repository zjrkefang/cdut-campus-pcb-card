from design import *
from collections import defaultdict
from xml.sax.saxutils import escape
import csv,json,html,shutil,hashlib,subprocess
from PIL import Image,ImageDraw,ImageFont
import pymupdf

DOC=ROOT/'docs';DOC.mkdir(exist_ok=True)
def writecsv(path,headers,rows):
 with path.open('w',newline='',encoding='utf-8-sig') as f:
  w=csv.writer(f);w.writerow(headers);w.writerows(rows)
mpn={'R1':'RC0805FR-07330RL','R2':'RC0805FR-07100KL','R3':'RC0805FR-0710KL','R4':'RC0805FR-0710KL',
 'C9':'GRM21BR71C104KA01L','C10':'GRM21BR61C106KE15L','C11':'GRM21BR61C106KE15L'}
for i in range(1,9):mpn['C'+str(i)]='GRM21BR71C104KA01L'
groups=defaultdict(list)
for p in parts:groups[(mpn.get(p['ref'],p['mpn']),p['value'],p['footprint'])].append(p['ref'])
rows=[]
for (m,v,fp),refs in groups.items():
 note='SMT；实际来料方向以装配图焊盘编号为准'
 if refs==['U1']:note='手焊；配两条 1x7 / 2.54mm 直排针；USB 朝卡片底边'
 if refs==['U2']:note='必须 AHCT 5V 供电型号；不要替换为 HC'
 if refs[0].startswith('D'):note='必须 MINI-V6 对应引脚；1=VDD, 2=DOUT, 3=GND, 4=DIN'
 rows.append([','.join(refs),len(refs),v,fp,m,note])
rows.extend([['JH1,JH2',2,'1x7 2.54mm through-hole straight male pin header','2.54mm pitch; square pin <=0.64mm','通用排针','模块与载板之间保留绝缘塑胶间隔；手焊'],['TAG1',1,'NTAG213 writable blank NFC sticker, round <=22mm','adhesive back','成品标签；非裸芯片','贴于背面指定圈内；先不写入、不锁定'],['USB',1,'5V USB-C data cable','external','自备','下载需数据线；正常使用 USB 5V']])
writecsv(DOC/'BOM.csv',['Designator','Quantity','Value','Footprint','Suggested MPN / specification','Assembly note'],rows)
writecsv(DOC/'Placement-reference.csv',['Designator','Center X (mm)','Center Y (mm)','Rotation deg CCW','Layer','Value','Convention'],[[p['ref'],f"{p['x']:.4f}",f"{70-p['y']:.4f}",-p['angle'],'Top',p['value'],'Board bottom-left origin; vendor rotation review required'] for p in parts])
writecsv(DOC/'SMT-placement-reference.csv',['Designator','Mid X','Mid Y','Layer','Rotation'],[[p['ref'],f"{p['x']:.4f}mm",f"{70-p['y']:.4f}mm",'Top',-p['angle']] for p in parts if p['ref']!='U1'])
netlist=defaultdict(list)
pinrows=[]
for p in parts:
 for i,q in enumerate(p['pads']):
  netlist[q['net']].append(dict(ref=p['ref'],pin=q['num'],land=i))
  pinrows.append([p['ref'],q['num'],i,q['net'],q['gx'],q['gy'],q['drill']])
(DOC/'netlist.json').write_text(json.dumps(netlist,ensure_ascii=False,indent=2),encoding='utf8')
writecsv(DOC/'Pin-net-table.csv',['Ref','Pin number','Unique land index','Net','X mm from left','Y mm from top','Drill mm'],pinrows)

# A complete named-net schematic: every physical electrical part and every pin.
bits=['<svg xmlns="http://www.w3.org/2000/svg" width="1800" height="1660" viewBox="0 0 1800 1660"><rect width="1800" height="1660" fill="#fffdf6"/>']
def text(t,x,y,size=16,color='#233c42'):
 bits.append(f'<text x="{x}" y="{y}" font-size="{size}" fill="{color}" font-family="Arial,SimHei,sans-serif">{escape(t)}</text>')
def ln(x1,y1,x2,y2):bits.append(f'<path d="M{x1},{y1} L{x2},{y2}" fill="none" stroke="#1a8881" stroke-width="2"/>')
text('CDUT NIGHT WALK V3 / ELECTRICAL SCHEMATIC',35,42,29)
text('Same net label = electrically connected. All pin numbers are physical module/package pins. Carrier board: 100 x 70mm.',35,75)
text('U1 USB VBUS -> F1 -> LED_5V; 3V3 comes from XIAO onboard regulator. Blank passive NFC tag has no electrical connection.',35,103)
# Variable-height component cards in five independently stacked columns.
ys=[145]*5
ordered=[parts[0],next(p for p in parts if p['ref']=='U2')]+[p for p in parts if p['ref'] not in ('U1','U2')]
for p in ordered:
 col=min(range(5),key=lambda i:ys[i]);x=30+col*354;y=ys[col]
 unique={}
 for q in p['pads']:unique.setdefault(q['num'],q['net'])
 h=75+len(unique)*29
 bits.append(f'<rect x="{x}" y="{y}" width="326" height="{h}" rx="7" fill="#ffffff" stroke="#9fada9"/>')
 text(p['ref']+'  '+p['value'],x+12,y+27,17)
 text(p['footprint'],x+12,y+50,13,'#687c7b')
 for j,(pin,n) in enumerate(unique.items()):
  yy=y+78+j*29
  ln(x+15,yy-5,x+65,yy-5);text(pin,x+20,yy-10,12);text(n,x+75,yy,15)
  if n.startswith('NC_'):
   ln(x+57,yy-11,x+69,yy+1);ln(x+57,yy+1,x+69,yy-11)
 ys[col]+=h+18
text('D1->D8: 1 VDD, 2 DOUT, 3 GND, 4 DIN; each C1-C8 = 100nF from LED_5V to GND. D8 DOUT intentionally open.',35,1600,16)
text('NFC TAG1: NTAG213 preassembled sticker <=22mm, unprogrammed/unlocked. No battery. Revision is a prototype, not hardware tested.',35,1630,16)
bits.append('</svg>');(DOC/'Electrical-schematic.svg').write_text('\n'.join(bits),encoding='utf8')
d=pymupdf.open(DOC/'Electrical-schematic.svg');pdf=pymupdf.open('pdf',d.convert_to_pdf());pdf.save(DOC/'Electrical-schematic.pdf');d.close();pdf.close()

# Explicit pad-number assembly drawing in top view, including pin 1 location.
im=Image.new('RGB',(2600,2100),'#fffdf6');dd=ImageDraw.Draw(im)
font=lambda n:ImageFont.truetype(r'C:\Windows\Fonts\simhei.ttf',n)
dd.text((60,28),'夜游成理 V3 · 正面装配图 / TOP VIEW',font=font(47),fill='#18383e')
scale=24;ox=100;oy=170
pt=lambda x,y:(ox+x*scale,oy+y*scale)
dd.rounded_rectangle((*pt(0,0),*pt(100,70)),radius=50,fill='#eef0e7',outline='#54716c',width=3)
dd.ellipse((*pt(3.3,3.3),*pt(6.3,6.3)),fill='white',outline='black',width=2)
dd.rectangle((*pt(72.8,22),*pt(98,47.2)),outline='#b27848',width=3)
dd.text(pt(74,23),'NFC 区：两面禁铜',font=font(27),fill='#8c552e')
for p in parts:
 x,y=p['x'],p['y'];w,h=p['body']
 dd.rectangle((*pt(x-w/2,y-h/2),*pt(x+w/2,y+h/2)),outline='#315e63',width=3)
 for q in p['pads']:
  px,py=q['gx'],q['gy'];pw,ph=q['w'],q['h']
  rect=(*pt(px-pw/2,py-ph/2),*pt(px+pw/2,py+ph/2))
  dd.rectangle(rect,fill='#d4b57c',outline='#533f21',width=1)
  if q['drill']:dd.ellipse((*pt(px-q['drill']/2,py-q['drill']/2),*pt(px+q['drill']/2,py+q['drill']/2)),fill='white')
  dd.text(pt(px-.2,py-.4),q['num'],font=font(19),fill='#111')
 dd.text(pt(x-w/2,y-h/2-1.6),p['ref'],font=font(27),fill='#123a43')
 if p['ref'].startswith('D'):
  dd.text(pt(x-2,y+1.9),p['landmark'],font=font(22),fill='#264b50')
dd.text((100,1900),'LED：1=VDD  2=DOUT  3=GND  4=DIN；U2：1=/OE  2=A  3=GND  4=Y  5=VCC',font=font(31),fill='#163d43')
dd.text((100,1950),'U1 用两条 1×7 排针，USB 朝下；NFC 标签贴背面；上方为器件顶视图。',font=font(31),fill='#163d43')
dd.text((100,2000),'坐标 CSV 原点在板左下，Y 向上；不同贴片厂的旋转定义需逐项复核。',font=font(31),fill='#163d43')
im.save(DOC/'Assembly-top.png');im.save(DOC/'Assembly-top.pdf',resolution=200)

guide='''# 夜游成理 V3 · 功能样板

本版保留 V2 的校园地图主题与三行个性文字，新增 8 个 RGB 地标灯、两个按键、空白 NFC 标签位。V2 文件没有覆盖。

## 下单前看这里

- 这是第一版功能样板，已做软件规则检查与导出文件核对，尚未焊接实测。请先少量打样、装一块验证，验证后再批量制作。
- 只下单 PCB 得到的是裸板，不能亮灯。亮灯还要购买 BOM 元件、焊接、给 XIAO 写入程序。
- `CDUT-V3-Gerber.zip` 是裸板生产包；`BOM.csv`、`SMT-placement-reference.csv`、`Assembly-top.pdf` 给装配方。坐标是参考文件，贴片厂必须按元件实物和焊盘编号检查旋转方向，不能跳过元件匹配直接投单。
- PCB：100×70mm、2 层、FR-4、1.6mm、1oz、黑色阻焊、白色丝印。金色艺术效果请选沉金；喷锡仍可生产，但金色会变银色。过孔盖油，不额外开窗。保留所有铜层和阻焊艺术区域，不做自动删铜。无需阻抗控制、盲埋孔。
- SMT 元件都在正面。U1 模块用两条 1×7、2.54mm 直排针手工连接，保留排针塑胶间隔，避免模块底部与载板接触。USB 口朝底边。两排中心距 15.24mm。U1 手焊放在回流后；模块不按普通贴片芯片投料。
- 不含电池与充电电路。USB-C 5V 供电；需要移动展示可用常规 USB 电源。兼容带自动断电功能的充电宝与否需实测。

## 装配与首次通电

1. 按 BOM 核对封装与数值。LED 必须与 WS2812B-MINI-V6 的引脚定义一致；不要按同尺寸随意代换。U2 必须是 AHCT 5V 逻辑缓冲器，不是 HC。
2. 先装正面 SMT 元件，按装配图检查 U2 的 1 脚、D1-D8 的 1 脚和 DIN/DOUT 方向。贴片电容无极性。
3. 模块装排针前单独通过 USB 写入 MicroPython 并验证可连接，然后再装到载板。排针焊点不能桥连。
4. 断电测 VBUS/GND、LED_5V/GND、3V3/GND 是否短路。首次上电使用带限流的 5V 电源和电流表，由懂焊接的人进行调试。先用最低亮度，核对模块 3V3、灯电源和发热，再逐级测试。
5. 用程序依次单独点亮 D1-D8 并切换红绿蓝，排查链路与通道顺序；测试两个按键；最后贴 NFC 标签并实测手机读取。

F1 是 LED 支路的 0.5A 自恢复保险丝，不是恒流器，也不保护 USB 模块内部所有故障。程序亮度限制不是硬件限流。LED 总电流、USB 压降、温升与 NFC 读取距离都尚未测量。

## 写入程序

1. 访问 MicroPython 官方的 SEEED_XIAO_RP2040 下载页，选择稳定版 UF2。不是 ESP32、SAMD21 或其他 XIAO 型号。
2. 依 Seeed 官方步骤让模块进入 BOOT 引导模式，通过 USB 数据线连接电脑，把 UF2 拖入出现的 RPI-RP2 磁盘。
3. 用 Thonny 连接 MicroPython (Raspberry Pi Pico/RP2040)，将 `firmware/main.py` 和 `firmware/effects.py` 保存到模块根目录，重新上电。
4. 程序使用 GP26 数据、GP27 模式键、GP28 下一站键。默认中低亮度，上电短暂清屏后开始巡游。

操作：模式键短按依次切换巡游、呼吸、常亮、选站；长按约 0.8 秒开关灯。下一站键短按进入选站并前进一站，长按切换三个亮度。关灯为软件灭灯，模块仍耗电；拔掉 USB 才是断电。

## NFC 留空与写入

购买直径不超过 22mm 的 NTAG213 成品可写贴纸（不是裸芯片），贴在背面标识圈内。该位置两面没有铜箔或过孔，标签由手机无线取能，不依赖 USB。不要用金属贴膜盖住标签。

目前没有预设 URL，也没有锁定。之后用支持 NFC 写入的手机应用新建 NDEF 网址记录并靠近标签写入即可；先试读，满意前不要执行永久只读锁定。某些出厂格式标签需先格式化为 NDEF。NFC 标签不在 Gerber 里，工厂打板不会自动带上，需要单独购买并粘贴。实际兼容性和读距需用目标手机实测。

## 文件与验证范围

- `native-project`：嘉立创 EDA 专业版可编辑 PCB，含元件、焊盘、网络、走线和图案；项目不包含可同步更新 PCB 的原生电气原理图。
- `docs/Electrical-schematic.pdf/svg`、`Pin-net-table.csv`、`netlist.json`：完整物理引脚连接图与网表。同名网络相连，NC 开头的网络为特意悬空。
- `docs/BOM.csv`：28 个焊接元器件，另有排针和 NFC 标签；建议替代料须复核电气规格及封装。
- `validation/`：原生格式、EDA DRC、独立几何连通性与 CAM 检查报告；这些检查不等于实物功能合格。
- `firmware/test_effects.py`：电脑端灯效、亮度边界和按键去抖测试，不是 MCU 外设或硬件测试。
- 装配效果图中的光晕和主控外形为示意；实际亮度、器件外观与黑色阻焊色泽以样板为准。

## 成本取舍

优先选现成 USB-C 模块，省去首版电池、充电器、电源开关和主控下载电路；代价是模块会凸起、元件单价高于成熟的大批量裸芯片方案。实际成本需按数量、沉金面积、元件供应、贴片起步费与运费取得报价，本包没有实时承诺价格。少量首样可询价“裸板 + 元件自购 + 手工装配”，贴片厂若不接来料模块，可仅贴其他 SMT 元件。

地图依据学校公开校园示意图艺术化重绘，仅作纪念品图案，不作测绘或实时导航。

生产钻孔文件已去除 EDA 导出的重复过孔补充文件；保留前已逐孔核对坐标与孔径，确认它完全包含在主镀通孔文件中。最终生产包为 50 个镀通孔（14 个模块安装孔、36 个过孔）和 1 个非镀通孔；原始导出哈希与整理记录见 `validation/export-normalization-validation.json`。
'''
(ROOT/'README-打样与使用.md').write_text(guide,encoding='utf8')
sources=[('校园公开示意图','https://www.cdut.edu.cn/files/mapcl.pdf'),('Seeed XIAO RP2040 文档','https://wiki.seeedstudio.com/XIAO-RP2040/'),('Seeed 官方封装','https://files.seeedstudio.com/wiki/XIAO-KiCad-Library/New_XIAO_Series_Footprints.zip'),('Seeed 原理图','https://files.seeedstudio.com/wiki/XIAO-RP2040/res/Seeed-Studio-XIAO-RP2040-v1.3.pdf'),('MicroPython 官方固件','https://micropython.org/download/SEEED_XIAO_RP2040/'),('Worldsemi LED 数据手册','https://www.world-semi.com/downloads/datasheets/en/ws2812b-mini-v6-1.0.pdf'),('TI AHCT 缓冲器','https://www.ti.com/lit/ds/symlink/sn74ahct1g125.pdf'),('Bourns 保险丝','https://www.bourns.com/docs/product-datasheets/mfmsmf.pdf'),('E-Switch 按键','https://www.e-switch.com/system/asset/product_line/data_sheet/165/TL3342.pdf'),('NXP NTAG 系列','https://www.nxp.com/products/NTAG213_215_216')]
(DOC/'Sources.md').write_text('# 设计依据\n\n'+'\n'.join(f'- {a}: {u}' for a,u in sources)+'\n\n以数据手册、实物引脚和装配审核为准。0805 阻容建议型号按标称规格列出，未锁定供应商库存。\n',encoding='utf8')
# Make the project unambiguously PCB-only; remove references to unused starter sheets/panels.
prj=ROOT/'native-project/成都理工大学校园地图纪念卡.eprj3';v=json.loads(prj.read_text(encoding='utf8'))
v.update(content='CDUT Night Walk V3: 8 RGB LEDs, USB-C XIAO RP2040 carrier, blank passive NFC tag area',default_sheet='60ba57fcc063f0df',pcb_count=1)
for k in ('schematics','sheets','panels'):v['profile'][k]={}
v['profile']['pcbs']={k:p for k,p in v['profile']['pcbs'].items() if k=='60ba57fcc063f0df'}
v['config']['defaultSheet']='60ba57fcc063f0df';prj.write_text(json.dumps(v,ensure_ascii=False,indent=2),encoding='utf8')
print('BOM, placement, schematic, assembly drawing and Chinese guide written.')
