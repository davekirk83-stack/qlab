from lib import *
import main
def state2(c,T,conf=0.5,freeze=False,strict=True,cur_extreme=False):
    n=len(c); st=np.zeros(n); d=0; hi=lo=c[0]; SH=SL=np.nan; tH=tL=np.nan; s=0
    for i in range(1,n):
        t=T[i]; x=c[i]
        if not (t>0): st[i]=s; continue
        if d>=0 and x>hi: hi=x
        if d<=0 and x<lo: lo=x
        if d>=0 and x<=hi-t and not (d==0 and x>=lo+t and False): SH=hi; tH=t; d=-1; lo=x
        elif d<=0 and x>=lo+t: SL=lo; tL=t; d=1; hi=x
        a=tH if freeze else t; b=tL if freeze else t
        if SH==SH and x>SH+conf*a: s=1
        elif SL==SL and x<SL-conf*b: s=-1
        st[i]=s
    return st
idx={n:load_idx(n) for n in IDX}
import lib
for lbl,kw in (('base2',{}),('freezeT',dict(freeze=True))):
    lib.state=main.state=lambda c,T,conf=0.5,kw=kw: state2(c,T,conf,**kw)
    main.show(lbl,main.book(idx,1.5e-4,.07,0.),full=False)
# per index, base
lib.state=main.state=lambda c,T,conf=0.5: state2(c,T,conf)
for k,df in idx.items():
    st=state2(df.close.values,swingT(df)); r=run(df,st,1.5e-4,.07,0)
    print(k, 'V1 OUT gross %.1f net %.1f'%(stats(r.g,'2010')[0],stats(r.g-r.c,'2010')[0]),'IN gross %.1f'%stats(r.g,None,'2009-12-31')[0],'long frac %.2f short %.2f'%((r.pos>0)['2010':].mean(),(r.pos<0)['2010':].mean()))
