from sim import *
print('Which difference between the rule text / paper book (A) and the review script (B) moves the numbers? base and 20/30/30/20')
for nm,o in (('A as described',PAPER),('A + flush test on 15-min close',dict(PAPER,deep_src='15m')),('A + unfilled ladder does not block',dict(PAPER,block_unfilled=False)),
             ('A + data from 2021 only (200d mean on >=120 days)',dict(PAPER,warm='2021')),('A + sticky CPI',dict(PAPER,cpi_mode='sticky')),('B script-aligned',SCRIPT),('B + flush on daily close',dict(SCRIPT,deep_src='daily')),('B + unfilled blocks',dict(SCRIPT,block_unfilled=True))):
    a=run(WS['10/20/30/40'],**o); b=run(WS['20/30/30/20'],**o); sa,sb=summ(a),summ(b)
    print(f"  {nm:50s} base n={sa['n']} mean={sa['mean']:+.3f} tot={sa['tot']:+.1f} fall={sa['dd']:+.1f} ratio={sa['tot']/-sa['dd']:.1f} | 20/30/30/20 mean={sb['mean']:+.3f} tot={sb['tot']:+.1f} fall={sb['dd']:+.1f} ratio={sb['tot']/-sb['dd']:.1f}")
# when did the worst fall happen under A
for k in ('10/20/30/40','20/30/30/20'):
    t=run(WS[k],**PAPER); c=t.ret.cumsum(); d=(c-c.cummax().clip(lower=0)); e=d.idxmin(); s=c[:e].idxmax(); print(k,'worst fall under A from',s.date(),'to',e.date(),round(d.min(),1), 'campaigns',len(c[s:e])-1)
