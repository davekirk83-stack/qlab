def rank_ls(sig,k=3):
    w=pd.DataFrame(0.0,index=sig.index,columns=sig.columns)
    for d,row in sig.iterrows():
        s=row.dropna()
        kk=k if len(s)>=8 else 2
        if len(s)<2*kk: continue
        o=s.sort_values(kind="mergesort")
        w.loc[d,o.index[-kk:]]=0.5/kk; w.loc[d,o.index[:kk]]=-0.5/kk
    return w
