"""Independent DC geometry checks, excluding ANT1's intentional inductive link."""
from design import *

objects=[]
def add(net,layer,g,name):objects.append(dict(net=net,layer=layer,g=g,name=name))
for p in parts:
    for q in p['pads']:
        add(q['net'],0,box(q['gx']-q['w']/2,q['gy']-q['h']/2,q['gx']+q['w']/2,q['gy']+q['h']/2),p['ref']+'.'+q['num'])
for i,r in enumerate(routes):add(r['net'],r['layer'],LineString(r['points']).buffer(r['width']/2),f'track{i}')
for i,v in enumerate(vias):
    for l in [0,1]:add(v['net'],l,Point(v['x'],v['y']).buffer(v['diameter']/2),f'via{i}')
errors=[];minimum=99;pair=None
for i,a in enumerate(objects):
    for b in objects[i+1:]:
        if a['net']==b['net'] or a['layer']!=b['layer']:continue
        d=a['g'].distance(b['g'])
        if d<minimum:minimum=d;pair=[a['name'],b['name']]
        if d<.149:errors.append(dict(a=a['name'],b=b['name'],distance=d))
g=load_geometry();coil=g['coil']
for o in objects:
    if o['layer']==0 and o['net'] not in ['ANT_A','ANT_B']:
        d=coil.distance(o['g'])
        if d<.149:errors.append(dict(a='ANT1 coil',b=o['name'],distance=d))
for o in objects:
    if g['board'].boundary.distance(o['g'])<.5:errors.append(dict(edge=o['name']))
    if o['g'].distance(g['hole'])<.3:errors.append(dict(hole=o['name']))
# Multilayer graph: only a physical via connects its two layer instances.
components={}
for net in sorted({o['net'] for o in objects}):
    oo=[o for o in objects if o['net']==net];parent=list(range(len(oo)))
    def find(i):
        while parent[i]!=i:parent[i]=parent[parent[i]];i=parent[i]
        return i
    for i,a in enumerate(oo):
        for j,b in enumerate(oo[:i]):
            if (a['layer']==b['layer'] and a['g'].distance(b['g'])<1e-7) or (a['name'].startswith('via') and a['name']==b['name']):parent[find(i)]=find(j)
    groups=defaultdict(list)
    for i,o in enumerate(oo):groups[find(i)].append(o['name'])
    components[net]=list(groups.values())
    if len(groups)>1:errors.append(dict(disconnected_net=net,groups=list(groups.values())))
rep=dict(passed=not errors,minimum_distinct_net_clearance_mm=minimum,closest_pair=pair,errors=errors,connectivity=components,
         intentional_inductor='ANT1 joins ANT_A to ANT_B through a continuous printed coil; excluded from DC short test',
         limits='Geometry only. Does not establish RF resonance, component function, phone compatibility or LED brightness.')
(OUT/'geometry-validation.json').write_text(json.dumps(rep,ensure_ascii=False,indent=2),encoding='utf8')
print(json.dumps(rep,ensure_ascii=False,indent=2));assert not errors
