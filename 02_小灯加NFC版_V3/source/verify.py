from design import *
from shapely.ops import unary_union
from shapely.geometry import LineString
from itertools import combinations
R=json.loads((OUT/'routing.json').read_text());pd=[{**q,'ref':p['ref']} for p in parts for q in p['pads']]
geos={n:[[],[]] for n in {q['net'] for q in pd}}
for q in pd:
 g=padgeo(q);geos[q['net']][0].append(g)
 if q['drill']:geos[q['net']][1].append(g)
for r in R['routes']:geos[r['net']][r['layer']].append(LineString(r['points']).buffer(r['width']/2,quad_segs=24))
for v in R['vias']:
 for z in (0,1):geos[v['net']][z].append(Point(v['x'],v['y']).buffer(.3,quad_segs=32))
U={n:[unary_union(g) for g in gs] for n,gs in geos.items()}
problems=[];minclear=999;closest=None
for a,b in combinations(U,2):
 for z in (0,1):
  if U[a][z].is_empty or U[b][z].is_empty:continue
  d=U[a][z].distance(U[b][z])
  if d<minclear:minclear=d;closest=[a,b,z]
  if d<.199:problems.append(dict(type='copper_clearance',a=a,b=b,layer=z,mm=d))
# Connected components on each copper layer joined only by actual plated holes/vias.
conn={}
for n,gs in U.items():
 regions=[]
 for z,g in enumerate(gs):
  for p in ([g] if g.geom_type=='Polygon' else list(g.geoms)):
   if not p.is_empty:regions.append((z,p))
 parent=list(range(len(regions)))
 def find(i):
  while parent[i]!=i:i=parent[i]
  return i
 bridges=[Point(q['gx'],q['gy']) for q in pd if q['net']==n and q['drill']]+[Point(v['x'],v['y']) for v in R['vias'] if v['net']==n]
 for p in bridges:
  ids=[i for i,(z,g) in enumerate(regions) if g.buffer(.00001).covers(p)]
  for i in ids[1:]:parent[find(i)]=find(ids[0])
 roots=set()
 for q in [q for q in pd if q['net']==n]:
  p=Point(q['gx'],q['gy']);ids=[i for i,(z,g) in enumerate(regions) if z==0 and g.buffer(.00001).covers(p)]
  assert ids,(n,q)
  roots.add(find(ids[0]))
 conn[n]=len(roots)
 if len(roots)>1:problems.append(dict(type='unconnected',net=n,groups=len(roots)))
 for z,g in enumerate(gs):
  if g.intersection(NFC).area>1e-8:problems.append(dict(type='nfc_copper',net=n,layer=z))
# Physical package bodies need clearance, except lands extending under own package.
bodyclear=999
for a,b in combinations(parts,2):
 ga=box(a['x']-a['body'][0]/2,a['y']-a['body'][1]/2,a['x']+a['body'][0]/2,a['y']+a['body'][1]/2)
 gb=box(b['x']-b['body'][0]/2,b['y']-b['body'][1]/2,b['x']+b['body'][0]/2,b['y']+b['body'][1]/2)
 bodyclear=min(bodyclear,ga.distance(gb))
 if ga.distance(gb)<.2:problems.append(dict(type='package_body_clearance',a=a['ref'],b=b['ref'],mm=ga.distance(gb)))
report=dict(passed=not problems,minimum_circuit_clearance_mm=minclear,closest_nets=closest,minimum_body_clearance_mm=bodyclear,net_connected_groups=conn,problems=problems,parts=len(parts),pads=len(pd),vias=len(R['vias']),tracks=len(R['routes']),hardware_tested=False)
(OUT/'electrical-validation.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf8')
print(json.dumps(report,ensure_ascii=False,indent=2))
assert not problems
