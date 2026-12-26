import sys; sys.path.insert(0, "runs/research/checker475"); from common import *
out = []
def P(*a):
    s = " ".join(str(x) for x in a); print(s); out.append(s)
m1 = load_m1(); CUT = 1.386
def block(nm, f):
    t = load_true(f); F, s = signals(t); S = Sim(F, m1); vs = surge(t.vol.astype(float)).values; take = vs >= CUT   # NaN -> False
    P(f"\n===== {nm} =====")
    def row(lab, T0):
        T = T0[T0.real].reset_index(drop=True); h = T.t < "2026-08-01"; eq = T.ig.cumsum(); dd = (eq - eq.cummax()).min()
        f_ = lambda g: f"n {len(g):3d} {g.ig.mean():+5.2f}/tr tot {g.ig.sum():+6.0f} won {100 * (g.pts > 0).mean():.0f}%" if len(g) else "n 0"
        mo = T.ig.groupby(T.t.dt.strftime("%m")).agg(["size", "sum"]); se = T.ig.std() / np.sqrt(len(T))
        P(f"{lab:52s} all {f_(T)} (se {se:.1f}) | H1 {f_(T[h])} | H2 {f_(T[~h])} | worst stretch {dd:+6.0f} | phantoms {int((~T0.real).sum())}")
        P(f"{'':52s} by month n/total: " + " ".join(f"{k}:{int(a)}/{b:+.0f}" for k, (a, b) in mo.iterrows())); return T
    C = row("C0 control (entry next open)", S.run(s))
    row("G-free: gate at once, skipped signal frees slot", S.run(s, take, "free"))
    Ph = row("G-phantom: gate at once, skipped tracked on paper", S.run(s, take, "phantom"))
    P(f"   check: phantom-rule real trades identical to control trades tagged >= cut: {set(Ph.t) == set(C.t[np.isin(C.i, np.where(take)[0])])}")
    row("L0 late control: ALL signals entered one bar late", S.run(s, None, "control", delay=1))
    row("L0r late control + skip if ran >25", S.run(s, np.ones(len(s), bool), "free", delay=1, runskip=25))
    row("L-free: gate one bar late, frees slot, skip if ran>25 (=D1)", S.run(s, take, "free", delay=1, runskip=25))
    row("L-free without the 25-pt skip", S.run(s, take, "free", delay=1))
    row("L-phantom: gate one bar late, phantom from same time", S.run(s, take, "phantom", delay=1))
    row("L-phantom + skip real entry if ran >25 (slot freed)", S.run(s, take, "phantom", delay=1, runskip=25))
    # placebo: random gate with the same pass rate under the phantom rule (= random subset of control) and under free rule
    rng = np.random.default_rng(1); idx = np.where(s != 0)[0]; pr = take[idx].mean(); res = []; resf = []
    for _ in range(300):
        tk = np.zeros(len(s), bool); tk[idx] = rng.random(len(idx)) < pr
        Tr = S.run(s, tk, "phantom", delay=1); Tr = Tr[Tr.real]; res.append(Tr.ig.mean())
    P(f"   placebo: random gate, same pass rate ({pr:.2f}), late-phantom rule, 300 draws: mean {np.mean(res):+.2f}/tr, 95th pct {np.percentile(res, 95):+.2f}, share >= the real late-phantom figure printed above: see RESULT")
    return res
r = block("Apr-20 Nov 2026 (in-sample for the cut)", "data_nq_cache/nq_true_delta_5m.csv.gz"); np.save("runs/research/checker475/placebo.npy", np.array(r))
block("8-31 Mar 2026", "data_nq_cache/nq_true_delta_5m_2026q1.csv.gz")
open("runs/research/checker475/p4.txt", "w").write("\n".join(out) + "\n")
