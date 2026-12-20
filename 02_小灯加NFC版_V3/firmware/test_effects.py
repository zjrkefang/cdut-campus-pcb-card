from effects import frame,Button,LEVELS
def test():
    for mode in range(4):
        for lev in range(3):
            for t in range(0,10000,37):
                f=frame(mode,t,7,lev)
                assert len(f)==8
                assert all(len(c)==3 and all(isinstance(v,int) and 0<=v<=LEVELS[lev] for v in c) for c in f)
                assert frame(mode,t,7,lev,False)==[(0,0,0)]*8
    assert frame(0,100)!=frame(0,500)
    f=frame(3,0,5);assert sum(f[5])>max(sum(c) for i,c in enumerate(f) if i!=5)
    b=Button();events=[]
    for t in range(0,400,5):
        raw=0 if 100<=t<220 else 1
        if t in (105,115):raw=1
        e=b.update(raw,t)
        if e:events.append(e)
    assert events==['short'],events
    b=Button();events=[]
    for t in range(0,1400,5):
        e=b.update(0 if 100<=t<1200 else 1,t)
        if e:events.append(e)
    assert events==['long'],events
    print('PASS: all effect modes / limits / off / short press debounce / long press once')
if __name__=='__main__':test()
