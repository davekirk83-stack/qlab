// Checker 495 engine. All logic for LONGS in x coordinates (shorts: x = -price, high=-low, low=-high).
#include <math.h>
#include <stdlib.h>
typedef struct {
  int mode;        // 0 trail/time, 2 fixed target, 3 thirds
  double armR;     // trail armed once high >= ent + armR*R ; <=0 -> armed at the fill
  int use_trail;   // 1: swing-level trail from TL ; 2: chandelier ; 0: none
  int be;          // 1: stop to entry once high >= ent + 1R
  int newonly;     // 1: only swing lows that became known AFTER arming
  int maxbars;     // time limit (bars after fill)
  double tgtR;     // mode 2
  double cost;     // fraction of price on stop/time exits
  double chK;      // chandelier multiple
} P;
typedef struct { int N; const double *o,*h,*l,*c; const double *TL; const int *TLid;
                 const double *c4,*atr4; const int *id4; } A;

static inline double under(double lvl){ return lvl - 0.001*fabs(lvl); }

// simulate exit for a long filled during bar j0 at ent with stop0. out: [gross px, cost px, mfe px, etype(0 stop,1 tgt,2 time,3 end)]
static int sim_exit(const A*a, const P*p, int j0, double ent, double stop0, double *out){
  double R = ent - stop0, stop = stop0, mfe = 0, gross = 0, cost = 0, hc = ent;
  int armed = (p->armR <= 0), bedone = 0, armid = -2, lastid4 = a->id4 ? a->id4[j0] : 0;
  int t1 = 0, t2 = 0; double rem = 1.0;
  int j = j0; int et = 3;
  if (armed && a->TLid) armid = -3;      // immediate: any level counts
  for (;; ) {
    // ---- end-of-bar update for bar j (information known at its close) ----
    if (j > j0) {
      if (a->h[j] - ent > mfe) mfe = a->h[j] - ent;
      if (!armed && a->h[j] >= ent + p->armR*R) { armed = 1; armid = a->TLid ? a->TLid[j] : 0; if(!p->newonly) armid=-3; }
      if (p->be && !bedone && a->h[j] >= ent + R) { bedone = 1; if (ent > stop) stop = ent; }
    } else if (armed && p->newonly) armid = a->TLid ? a->TLid[j] : 0;
    if (armed) {
      if (p->use_trail == 1) {
        double tl = a->TL[j];
        if (tl == tl && a->TLid[j] != armid) { double lv = under(tl); if (tl < a->c[j] && lv > stop) stop = lv; }
      } else if (p->use_trail == 2) {
        if (a->id4[j] != lastid4) { lastid4 = a->id4[j]; if (a->c4[j] > hc) hc = a->c4[j]; }
        double at = a->atr4[j];
        if (at == at) { double lv = hc - p->chK*at; if (lv < a->c[j] && lv > stop) stop = lv; }
      }
    }
    // ---- next bar ----
    j++;
    if (j >= a->N) { j = a->N-1; gross += rem*(a->c[j]-ent); cost += rem*p->cost*fabs(a->c[j]); et = 3; break; }
    double oj = a->o[j];
    if (oj <= stop) { gross += rem*(oj-ent); cost += rem*p->cost*fabs(oj); et = 0; break; }
    if (a->l[j] <= stop) { gross += rem*(stop-ent); cost += rem*p->cost*fabs(stop); et = 0; break; }
    if (p->mode == 2 && a->h[j] >= ent + p->tgtR*R) { double tg = ent+p->tgtR*R; if (oj>tg) tg=oj; gross += tg-ent; if(tg-ent>mfe) mfe=tg-ent; et = 1; break; }
    if (p->mode == 3) {
      if (!t1 && a->h[j] >= ent + R)   { double tg = ent+R;   if(oj>tg) tg=oj; gross += (tg-ent)/3.0; rem -= 1.0/3; t1 = 1; }
      if (!t2 && a->h[j] >= ent + 3*R) { double tg = ent+3*R; if(oj>tg) tg=oj; gross += (tg-ent)/3.0; rem -= 1.0/3; t2 = 1; }
    }
    if (j - j0 >= p->maxbars) { if (a->h[j]-ent > mfe) mfe = a->h[j]-ent; gross += rem*(a->c[j]-ent); cost += rem*p->cost*fabs(a->c[j]); et = 2; break; }
  }
  out[0] = gross; out[1] = cost; out[2] = mfe; out[3] = et;
  return j;
}

// Structure entry (state machine written from the rule text). Returns number of trades.
// res rows: sig, ej, xj, ent, stop, gross, cost, mfe, etype
int run_entry(int N, const double*o,const double*h,const double*l,const double*c,
              const double*SLl,const double*SHl,const char*bo,const char*bc,
              const double*TL,const int*TLid,const double*c4,const double*atr4,const int*id4,
              const P*p, int market, int skip_fillstop, int n24, int n6, double minr, double maxr,
              int one_at_a_time, double*res, int maxres, int*counts){
  A a = {N,o,h,l,c,TL,TLid,c4,atr4,id4};
  int state = 0, pb_start = 0, sig_j = 0, n = 0; double pb_low = 0, lim = 0, stop = 0, sig_pbl = 0;
  int busy_until = -1; double out[4];
  for (int j = 7; j < N; j++) {
    double lj = l[j];
    if (state == 2) {
      if (j - sig_j > n6) { counts[1]++; state = 0; }
      else if (lj <= lim) {
        double ent = o[j] >= lim ? lim : o[j];
        state = 0;
        if (lj <= stop) {            // stopped on the fill bar
          counts[2]++;
          if (!skip_fillstop && n < maxres) {
            double ex = o[j] < stop ? o[j] : stop;
            double*r = res + 9*n++; r[0]=sig_j; r[1]=j; r[2]=j; r[3]=ent; r[4]=stop; r[5]=ex-ent; r[6]=p->cost*fabs(ex); r[7]=0; r[8]=0;
          }
          continue;
        }
        int xj = sim_exit(&a, p, j, ent, stop, out);
        if (n < maxres) { double*r = res + 9*n++; r[0]=sig_j; r[1]=j; r[2]=xj; r[3]=ent; r[4]=stop; r[5]=out[0]; r[6]=out[1]; r[7]=out[2]; r[8]=out[3]; }
        if (one_at_a_time) { j = xj; }
        continue;
      }
      else if (lj < sig_pbl) { counts[3]++; state = 0; }
      else continue;
    }
    if (state == 0) {
      double s = SLl[j];
      if (bo[j] && s == s && lj < s) { state = 1; pb_start = j; pb_low = lj; }
    }
    if (state == 1) {
      if (lj < pb_low) pb_low = lj;
      if (j - pb_start > n24 || !bc[j]) { state = 0; continue; }
      double H = SHl[j];
      if (H != H) continue;
      if (c[j] > H) {
        state = 0; counts[0]++;
        double e = market ? c[j] : H;
        double st = under(pb_low);
        double risk = e - st;
        if (risk <= 0 || risk/fabs(e) < minr || risk/fabs(e) > maxr) { counts[4]++; continue; }
        if (market) {
          int xj = sim_exit(&a, p, j, e, st, out);
          if (n < maxres) { double*r = res + 9*n++; r[0]=j; r[1]=j; r[2]=xj; r[3]=e; r[4]=st; r[5]=out[0]; r[6]=out[1]+p->cost*fabs(e); r[7]=out[2]; r[8]=out[3]; }
          if (one_at_a_time) j = xj;
        } else { stop = st; sig_j = j; sig_pbl = pb_low; lim = H; state = 2; }
      }
    }
  }
  return n;
}

// Random long entries at the OPEN of candidate bars (sorted). rp = stop distance as fraction of price.
// One at a time (greedy in time order). res rows: ej, xj, ent, stop, gross, cost, mfe, etype
int run_random(int N, const double*o,const double*h,const double*l,const double*c,
               const double*TL,const int*TLid,const double*c4,const double*atr4,const int*id4,
               const P*p, int ncand, const int*cand, const double*rp, int skip_fillstop, double*res){
  A a = {N,o,h,l,c,TL,TLid,c4,atr4,id4};
  int n = 0, last = -1; double out[4];
  for (int i = 0; i < ncand; i++) {
    int j = cand[i];
    if (j <= last || j < 0 || j >= N-1) continue;
    double ent = o[j], stop = ent - rp[i]*fabs(ent);
    if (l[j] <= stop) {
      if (!skip_fillstop) { double*r = res + 8*n++; r[0]=j; r[1]=j; r[2]=ent; r[3]=stop; r[4]=stop-ent; r[5]=p->cost*fabs(stop); r[6]=0; r[7]=0; }
      last = j; continue;
    }
    int xj = sim_exit(&a, p, j, ent, stop, out);
    double*r = res + 8*n++; r[0]=j; r[1]=xj; r[2]=ent; r[3]=stop; r[4]=out[0]; r[5]=out[1]; r[6]=out[2]; r[7]=out[3];
    last = xj;
  }
  return n;
}
