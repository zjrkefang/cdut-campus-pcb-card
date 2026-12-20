"""Two-layer grid routing; independent exact vector checks are in verify.py."""
from design import *
import heapq,time
import numpy as np
from PIL import Image,ImageDraw
from shapely.ops import unary_union
from shapely.geometry import LineString,GeometryCollection

STEP=.2; NX=501;NY=351
routes=[];vias=[]
padlist=[{**q,'ref':p['ref']} for p in parts for q in p['pads']]
nets={n:[q for q in padlist if q['net']==n] for n in sorted({q['net'] for q in padlist})}
hole=Point(4.8,4.8).buffer(1.5)
allowed=box(.65,.65,99.35,69.35).difference(NFC.buffer(.5)).difference(hole.buffer(.6))

def raster(g):
 im=Image.new('1',(NX,NY));d=ImageDraw.Draw(im)
 def each(z):
  if z.is_empty:return
  if z.geom_type=='Polygon':
   d.polygon([(round(x/STEP),round(y/STEP)) for x,y in z.exterior.coords],fill=1)
   for ring in z.interiors:d.polygon([(round(x/STEP),round(y/STEP)) for x,y in ring.coords],fill=0)
  elif hasattr(z,'geoms'):
   for k in z.geoms:each(k)
 each(g);return np.array(im,dtype=bool)

base=~raster(allowed)
def obstacles(net,w):
 shapes=[[],[]];vsh=[]
 for q in padlist:
  g=padgeo(q)
  # No via-in-pad, including on the routed net.
  vsh.append(g.buffer(.3+.22+.15))
  if q['net']==net:continue
  shapes[0].append(g.buffer(w/2+.22+.15))
  if q['drill']:shapes[1].append(shapes[0][-1])
 for r in routes:
  if r['net']==net:continue
  g=LineString(r['points']).buffer(r['width']/2)
  shapes[r['layer']].append(g.buffer(w/2+.22+.15))
  vsh.append(g.buffer(.3+.22+.15))
 for v in vias:
  g=Point(v['x'],v['y']).buffer(.3)
  if v['net']!=net:
   for a in shapes:a.append(g.buffer(w/2+.22+.15))
   vsh.append(g.buffer(.3+.22+.15))
 blocked=np.stack([base|raster(unary_union(g)) for g in shapes])
 vb=base|raster(unary_union(vsh))
 return blocked,vb

def node(q,z=0):return (z,round(q['gy']/STEP),round(q['gx']/STEP))
def astar(start,goals,blocked,vb):
 # Multi-target nearest-tree routing, 8 grid directions and plated through vias.
 goals=set(goals);gxy=np.array([(p[1],p[2]) for p in goals]);
 def h(p):
  dy=np.abs(gxy[:,0]-p[1]);dx=np.abs(gxy[:,1]-p[2]);return float(np.min(np.maximum(dx,dy)+.41421356*np.minimum(dx,dy)))
 heap=[(h(start),0,start)];dist={start:0};prev={};done=set();count=0
 while heap:
  _,cost,p=heapq.heappop(heap)
  if p in done:continue
  done.add(p)
  if p in goals:
   path=[p]
   while p in prev:p=prev[p];path.append(p)
   return path[::-1]
  z,y,x=p
  for dy,dx in ((0,1),(0,-1),(1,0),(-1,0),(1,1),(1,-1),(-1,1),(-1,-1)):
   yy=y+dy;xx=x+dx
   if not(0<=xx<NX and 0<=yy<NY) or blocked[z,yy,xx]:continue
   if dy and dx and (blocked[z,y,xx] or blocked[z,yy,x]):continue
   q=(z,yy,xx);c=cost+(1.41421356 if dy and dx else 1)
   # Prefer horizontal front / vertical back for visually tidy routing.
   c+=.018*(abs(dy) if z==0 else abs(dx))
   if c<dist.get(q,1e30):dist[q]=c;prev[q]=p;heapq.heappush(heap,(c+h(q),c,q))
  if not vb[y,x] and not blocked[1-z,y,x]:
   q=(1-z,y,x);c=cost+18
   if c<dist.get(q,1e30):dist[q]=c;prev[q]=p;heapq.heappush(heap,(c+h(q),c,q))
 raise RuntimeError('No route '+str(start))

def simplify(pts):
 if len(pts)<=2:return pts
 out=[pts[0]]
 for i in range(1,len(pts)-1):
  a,b,c=pts[i-1:i+2]
  if abs((b[0]-a[0])*(c[1]-b[1])-(b[1]-a[1])*(c[0]-b[0]))>1e-7:out.append(b)
 out.append(pts[-1]);return out

def route_net(net):
 ps=nets[net]
 if len(ps)<2:return
 w=.5 if net in ('GND','LED_5V','VBUS') else .3
 blocked,vb=obstacles(net,w)
 tree={node(ps[0])};connected=[ps[0]];remaining=ps[1:]
 if ps[0]['drill']:tree.add(node(ps[0],1))
 while remaining:
  target=min(remaining,key=lambda p:min((p['gx']-c['gx'])**2+(p['gy']-c['gy'])**2 for c in connected))
  start=node(target)
  assert not blocked[start],(net,target)
  path=astar(start,tree,blocked,vb)
  # Exact pad center -> grid center; both reside inside the copper pad.
  pts=[(target['gx'],target['gy'])];z=0
  for p in path:
   zz,yy,xx=p;xy=(round(xx*STEP,5),round(yy*STEP,5))
   if zz!=z:
    if len(pts)>1:routes.append(dict(net=net,layer=z,width=w,points=simplify(pts)))
    if not any(abs(v['x']-xy[0])<1e-5 and abs(v['y']-xy[1])<1e-5 for v in vias):vias.append(dict(net=net,x=xy[0],y=xy[1],diameter=.6,drill=.3))
    pts=[xy];z=zz
   elif xy!=pts[-1]:pts.append(xy)
  if len(pts)>1:routes.append(dict(net=net,layer=z,width=w,points=simplify(pts)))
  tree.update(path)
  if target['drill']:tree.add(node(target,1))
  # First tree point has to be physically joined to the exact first pad, too.
  if len(connected)==1:
   q=ps[0];xy=(round(q['gx']/STEP)*STEP,round(q['gy']/STEP)*STEP)
   if abs(xy[0]-q['gx'])+abs(xy[1]-q['gy'])>1e-8:routes.append(dict(net=net,layer=0,width=w,points=[(q['gx'],q['gy']),xy]))
  connected.append(target);remaining.remove(target)
 print(net,len(ps),'pads',len(routes),'paths',len(vias),'vias',flush=True)

if __name__=='__main__':
 t=time.time()
 # Route dense local signals first, then power trees, then remaining signals.
 active=[n for n,p in nets.items() if len(p)>1]
 order=sorted(active,key=lambda n:(0 if n in ('LED_3V3','LED_BUFFER') else 1 if n in ('VBUS','3V3','BTN_MODE','BTN_NEXT') else 2 if n.startswith('PIXEL') or n=='LED_DIN' else 3, len(nets[n])))
 for n in order:route_net(n)
 (OUT/'routing.json').write_text(json.dumps(dict(routes=routes,vias=vias,grid_mm=STEP,signal_width=.3,power_width=.5,clearance_target=.22),indent=2),encoding='utf8')
 print('Finished',round(time.time()-t,1),'sec',len(routes),'routes',len(vias),'vias')
