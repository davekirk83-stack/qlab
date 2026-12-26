import re,sys,collections
def compact(path, per=200):
    stmts=[l.strip() for l in open(path) if l.strip()]
    out=[]; groups=collections.OrderedDict()
    for s in stmts:
        m=re.match(r"^(INSERT(?: OR REPLACE| OR IGNORE)? INTO \w+(?: \([^)]*\))? VALUES )(\(.*\));$", s, re.S)
        if m:
            groups.setdefault(m.group(1),[]).append(m.group(2))
        else:
            out.append(s)
    for head,vals in groups.items():
        for i in range(0,len(vals),per):
            out.append(head+",".join(vals[i:i+per])+";")
    return out
if __name__=='__main__':
    per=int(sys.argv[2]) if len(sys.argv)>2 else 200
    for s in compact(sys.argv[1],per): print(s)
