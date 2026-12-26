"""Doc 468 part 1 - COIL: where the money is made and lost (description; no rule is chosen here). Live Coil (stop 50 / trail armed at +47, 27.5 behind)
and the demo rule (no fills 07:00-12:59 UTC), simulated as in doc 460 on Dukascopy 1-minute paths, IG cost 1.2 cash hours / 2.2 otherwise.
Train = 2024-01..2025-11, Test = 2025-12 on (data ends 26 Nov 2026). Tables: by New York hour of the fill, by side, by exit type, by the trade's number
in the day, by ATR third (cut on train), by weekday. Any rule suggested by these tables must be registered separately and judged on Test."""
import sys, numpy as np, pandas as pd
sys.path.insert(0, "src/research"); import coil_vol_stop as CV
CE = CV.CE; NC = CV.NC; m1 = NC.minutes(); b = NC.bars5(m1, "2023-12-15"); F = CE.features(b, -1.0); K = F[F.core != 0]; s = np.zeros(len(F), int); mk = (K.pHTF & K.pR).values
s[F.index.get_indexer(K.index[mk])] = K.core[mk].values; fu = (F.index + pd.Timedelta(minutes=5)).hour; d0 = np.where((fu >= 7) & (fu < 13), 0, s); out = []
for nm, sg in (("LIVE", s), ("DEMO RULE", d0)):
    T = CV.simulate(F, sg, m1, lambda a: 50.0, lambda a: 47.0, lambda a: 27.5); T = T[T.t >= "2024-01-01"].reset_index(drop=True); T["ig"] = T.pts - np.where(T.cash, 1.2, 2.2)
    ny = T.t.dt.tz_convert("America/New_York"); T["hr"] = ny.dt.hour; T["day"] = ny.dt.strftime("%Y-%m-%d"); T["nth"] = T.groupby("day").cumcount() + 1; T["wd"] = ny.dt.day_name().str[:3]
    T["seg"] = np.where(T.t < "2025-12-01", "train", "test"); q = T[T.seg == "train"].atr.quantile([1/3, 2/3]).values; T["atr3"] = np.where(T.atr <= q[0], "low", np.where(T.atr <= q[1], "mid", "high"))
    T.to_csv(f"runs/research/coil_profile_{nm.split()[0]}.csv", index=False)
    out.append(f"== {nm}: train n {(T.seg=='train').sum()} {T[T.seg=='train'].ig.mean():+.2f}/trade total {T[T.seg=='train'].ig.sum():+.0f} | test n {(T.seg=='test').sum()} {T[T.seg=='test'].ig.mean():+.2f}/trade total {T[T.seg=='test'].ig.sum():+.0f} | won {100*(T.ig>0).mean():.0f}% avg win {T.ig[T.ig>0].mean():+.1f} avg loss {T.ig[T.ig<0].mean():+.1f}")
    for col in ("hr", "side", "how", "nth", "atr3", "wd"):
        g = T.pivot_table(index=col, columns="seg", values="ig", aggfunc=["count", "mean", "sum"]).round(1); g.columns = [f"{a}_{b_}" for a, b_ in g.columns]
        out.append(f"-- by {col}\n" + g[[c for c in ("count_train", "mean_train", "sum_train", "count_test", "mean_test", "sum_test") if c in g.columns]].to_string())
open("runs/research/coil_profile.txt", "w").write(__doc__ + "\n" + "\n".join(out) + "\n"); print("\n".join(out))
