// Checker 497 engine (own code). Longs in x coords; shorts via x=-price.
#include <math.h>
// cand sorted ascending bar indices; entry at close of cand bar; stop price given.
// mode 0 RUN (trail on TL after armed), 1 fixed target tgtR. arm_close: 1 -> arm on close>=E+R else high.
// newonly: only use swing ids > id known at entry. one: one trade at a time.
// out rows: [ej, xj, entry, stop0, exitpx, etype(0 stop,1 tgt,2 time,3 end), costpx, mfe]
int run(int N, const double*o,const double*h,const double*l,const double*c,const double*TL,const int*TLid,
        int nc,const int*cand,const double*stop0,int mode,double tgtR,int maxbars,double cost,int one,
        int newonly,int arm_close,double armR,int tgt_cost,double*out){
  int n=0, busy=-1;
  for(int k=0;k<nc;k++){
    int e=cand[k]; if(e<0||e>=N-1) continue; if(one && e<busy) continue;
    double E=c[e], S=stop0[k], R=E-S; if(!(R>0)) continue;
    double stop=S, mfe=0, X=0; int armed=(armR<=0), et=3, j=e, id0=TLid[e]; double cst=cost*fabs(E);
    for(;;){
      j++;
      if(j>=N){ j=N-1; X=c[j]; et=3; cst+=cost*fabs(X); break; }
      if(o[j]<=stop){ X=o[j]; et=0; cst+=cost*fabs(X); break; }
      if(l[j]<=stop){ X=stop; et=0; cst+=cost*fabs(X); break; }
      if(h[j]-E>mfe) mfe=h[j]-E;
      if(mode==1 && h[j]>=E+tgtR*R){ X=E+tgtR*R; if(o[j]>X) X=o[j]; et=1; if(tgt_cost) cst+=cost*fabs(X); break; }
      if(j-e>=maxbars){ X=c[j]; et=2; cst+=cost*fabs(X); break; }
      if(mode==0){
        if(!armed){ double ref = arm_close? c[j]: h[j]; if(ref>=E+armR*R) armed=1; }
        if(armed){ double tl=TL[j]; if(tl==tl && (!newonly || TLid[j]>id0)){ double lv=tl-0.001*fabs(tl); if(lv>stop && lv<c[j]) stop=lv; } }
      }
    }
    double*r=out+8*n; r[0]=e; r[1]=j; r[2]=E; r[3]=S; r[4]=X; r[5]=et; r[6]=cst; r[7]=mfe; n++;
    busy=j;   // next entry allowed at a bar >= exit bar
  }
  return n;
}
