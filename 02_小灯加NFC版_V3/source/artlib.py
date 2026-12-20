"""Trace the university's published illustrated map into manufacturing geometry.
Coordinates below refer to reference/map.png (1599 x 919 pixels).
All manufacturing artwork is vector geometry; no raster is sent to the fab.
"""
from pathlib import Path
import math,json,uuid,zipfile,shutil
from collections import defaultdict
from PIL import Image,ImageDraw,ImageFilter
from shapely.geometry import Polygon,LineString,Point,box,GeometryCollection
from shapely.ops import unary_union,split
from shapely import affinity
from fontTools.ttLib import TTFont
from fontTools.pens.basePen import BasePen

ROOT=Path(__file__).parent
OUT=ROOT/'output'; OUT.mkdir(exist_ok=True)
W,H=100.,70.
FONT=TTFont(r'C:\Windows\Fonts\simhei.ttf')
GLYPHS=FONT.getGlyphSet(); CMAP=FONT.getBestCmap(); UPM=FONT['head'].unitsPerEm
layers=defaultdict(list); labels=[]; text_geometries=defaultdict(list)

def polys(g):
    if g.is_empty:return []
    if g.geom_type=='Polygon':return [g]
    return [p for s in g.geoms for p in polys(s)] if hasattr(g,'geoms') else []

class FlatPen(BasePen):
    def __init__(self):super().__init__(GLYPHS);self.rings=[];self.cur=[]
    def _moveTo(self,p):self.cur=[p]
    def _lineTo(self,p):self.cur.append(p)
    def _qCurveToOne(self,p1,p2):
        p0=self.cur[-1]
        for i in range(1,9):
            t=i/8;self.cur.append(tuple((1-t)**2*p0[j]+2*(1-t)*t*p1[j]+t*t*p2[j] for j in (0,1)))
    def _curveToOne(self,p1,p2,p3):
        p0=self.cur[-1]
        for i in range(1,13):
            t=i/12;self.cur.append(tuple((1-t)**3*p0[j]+3*(1-t)**2*t*p1[j]+3*(1-t)*t*t*p2[j]+t**3*p3[j] for j in (0,1)))
    def _closePath(self):
        if len(self.cur)>2:self.rings.append(self.cur)
        self.cur=[]
    def _endPath(self):self._closePath()

def textshape(text,x,y,h,align='left'):
    pieces=[];cursor=0
    for ch in text:
        name=CMAP.get(ord(ch))
        if name is None:raise ValueError('Missing font character '+ch)
        pen=FlatPen();GLYPHS[name].draw(pen);g=GeometryCollection()
        for ring in pen.rings:
            p=Polygon(ring).buffer(0)
            g=g.symmetric_difference(p)
        pieces.append(affinity.translate(g,xoff=cursor));cursor+=GLYPHS[name].width
    g=unary_union(pieces)
    if g.is_empty:return g
    g=affinity.scale(g,xfact=h/UPM,yfact=-h/UPM,origin=(0,0))
    minx,miny,maxx,maxy=g.bounds
    dx=x-minx-(maxx-minx)*(0.5 if align=='center' else 1 if align=='right' else 0)
    return affinity.translate(g,xoff=dx,yoff=y-miny)

def add(g,layer='F.Cu'):
    if not g.is_empty:layers[layer].append(g.buffer(0))
def line(points,w=.24,layer='F.Cu',closed=False):
    if closed:points=points+[points[0]]
    add(LineString(points).buffer(w/2,join_style=1,cap_style=1,quad_segs=4),layer)
def txt(t,x,y,h=1.65,side='F',align='left',cut=True):
    # Reinforce small labels for conventional white silkscreen printing.
    h=max(h,1.5)
    g=textshape(t,x,y,h,align).buffer(.05,join_style=2)
    add(g,side+'.SilkS')
    text_geometries[side].append(g)
    if cut:labels.append((side,box(*g.bounds).buffer(.25)))
def mp(x,y):return (7+(x-180)*.066,13.5+(y-60)*.058)
def ml(points,w=.7,layer='F.Cu',closed=False):line([mp(*p) for p in points],w,layer,closed)
def chip(x,y,w,h,angle=0,rows=4):
    cx,cy=mp(x,y); w*=.066;h*=.058
    keep=affinity.translate(affinity.rotate(box(-w/2-.38,-h/2-.38,w/2+.38,h/2+.38),angle,origin=(0,0)),cx,cy)
    layers['F.Cu']=[g.difference(keep) for g in layers['F.Cu']]
    frame=box(-w/2,-h/2,w/2,h/2).boundary.buffer(.12,join_style=2)
    pins=[]
    n=max(2,int(w/.65));m=max(2,int(h/.65))
    for i in range(n):
        q=-w/2+(i+.5)*w/n
        for s in (-1,1):pins.append(box(q-.14,s*h/2-.14,q+.14,s*h/2+.14).buffer(.07,join_style=2))
    for i in range(m):
        q=-h/2+(i+.5)*h/m
        for s in (-1,1):pins.append(box(s*w/2-.14,q-.14,s*w/2+.14,q+.14).buffer(.07,join_style=2))
    # Leads are exposed metal; core edge is white silkscreen with a central die.
    for g in pins:add(affinity.translate(affinity.rotate(g,angle,origin=(0,0)),cx,cy))
    inner=box(-w/2+.42,-h/2+.42,w/2-.42,h/2-.42)
    if inner.area>0:add(affinity.translate(affinity.rotate(inner,angle,origin=(0,0)),cx,cy))
def dorm(x,y,nx,ny,dx=29,dy=25):
    for i in range(nx):
        for j in range(ny):
            cx,cy=mp(x+i*dx,y+j*dy)
            q=box(cx-.62,cy-.38,cx+.62,cy+.38)
            add(q.boundary.buffer(.105,join_style=2))
def stadium(x,y,w,h):
    cx,cy=mp(x,y);w*=.066;h*=.058
    outer=box(cx-w/2+.9,cy-h/2+.9,cx+w/2-.9,cy+h/2-.9).buffer(.9,quad_segs=12)
    inner=outer.buffer(-.47)
    add(outer.difference(inner))
    add(inner.buffer(-.45).boundary.buffer(.08),'F.SilkS')
    line([(cx-w/2+.95,cy),(cx+w/2-.95,cy)],.16,'F.SilkS')
    add(Point(cx,cy).buffer(.55,quad_segs=20).boundary.buffer(.08),'F.SilkS')
    for sign in (-1,1):
        yy=cy+sign*(h/2-1.1)
        line([(cx-.8,yy),(cx-.8,yy-sign*1.05),(cx+.8,yy-sign*1.05),(cx+.8,yy)],.16,'F.SilkS')

