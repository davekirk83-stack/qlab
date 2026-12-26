"""Doc 458 data pull (data only, no results). Closed, resolved, binary Polymarket markets with
volume >= 100k USD: gamma-api market metadata + daily YES-token price history (data-api v2).
Output: data_poly/markets.csv, data_poly/hist/<conditionId>.json (daily buckets)."""
import json, os, sys, time, csv, urllib.request, urllib.parse
from concurrent.futures import ThreadPoolExecutor
OUT = os.path.join(os.path.dirname(__file__), '..', '..', 'data_poly')
os.makedirs(OUT + '/hist', exist_ok=True)
G = 'https://gamma-api.polymarket.com/markets'
H = 'https://data-api.polymarket.com/v2/prices-history'
def get(url, tries=4):
    for i in range(tries):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'}), timeout=30) as r:
                return json.load(r)
        except Exception as e:
            time.sleep(1.5 * (i + 1))
    return None
def list_markets(minvol=100000, maxn=int(sys.argv[1]) if len(sys.argv) > 1 else 12000):
    rows, off = [], 0
    while len(rows) < maxn:
        q = urllib.parse.urlencode(dict(closed='true', limit=100, offset=off, order='volumeNum', ascending='false'))
        d = get(G + '?' + q)
        if not d: break
        for m in d:
            try:
                if float(m.get('volumeNum') or 0) < minvol: return rows
                op = json.loads(m['outcomePrices']); oc = json.loads(m['outcomes'])
                if len(op) != 2 or oc != ['Yes', 'No']: continue
                if m.get('umaResolutionStatus') != 'resolved': continue
                if sorted(float(x) for x in op) != [0.0, 1.0]: continue
                tok = json.loads(m['clobTokenIds'])[0]
                ev = (m.get('events') or [{}])[0]
                rows.append(dict(cid=m['conditionId'], tok=tok, q=m['question'][:120], start=m.get('startDate'), end=m.get('endDate'),
                                 closed=m.get('closedTime'), vol=m['volumeNum'], yes=float(op[0]), event=ev.get('slug', ''),
                                 neg=int(bool(m.get('negRisk'))), fees=int(bool(m.get('feesEnabled')))))
            except Exception:
                continue
        off += 100
        if len(d) < 100: break
    return rows
def pull(r):
    fn = f"{OUT}/hist/{r['cid']}.json"
    if os.path.exists(fn): return
    d = get(f"{H}?tokenId={r['tok']}&interval=max&bucketSeconds=86400&limit=2000")
    if d and 'data' in d:
        json.dump([[x['timestamp'], x['price']] for x in d['data']], open(fn, 'w'))
if __name__ == "__main__" and (len(sys.argv) < 3):
    rows = list_markets()
    print('markets', len(rows), flush=True)
    with open(OUT + '/markets.csv', 'w', newline='') as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
    with ThreadPoolExecutor(8) as ex:
        for i, _ in enumerate(ex.map(pull, rows)):
            if i % 500 == 0: print(i, flush=True)
    print('done')

# ---- confirmation universe (volume 200k-5M, never looked at when the rules were fixed) ----
def list_confirm():
    import datetime
    rows = []
    y, mth = 2023, 6
    while (y, mth) <= (2026, 11):
        ny, nm = (y, mth + 1) if mth < 12 else (y + 1, 1)
        a, b = f'{y}-{mth:02d}-01T00:00:00Z', f'{ny}-{nm:02d}-01T00:00:00Z'
        off = 0
        while True:
            q = urllib.parse.urlencode(dict(closed='true', limit=100, offset=off, volume_num_min=200000, volume_num_max=5000000, end_date_min=a, end_date_max=b))
            d = get(G + '?' + q)
            if not d: break
            for m in d:
                try:
                    op = json.loads(m['outcomePrices']); oc = json.loads(m['outcomes'])
                    if len(op) != 2 or oc != ['Yes', 'No'] or m.get('umaResolutionStatus') != 'resolved': continue
                    if sorted(float(x) for x in op) != [0.0, 1.0]: continue
                    tok = json.loads(m['clobTokenIds'])[0]; ev = (m.get('events') or [{}])[0]
                    rows.append(dict(cid=m['conditionId'], tok=tok, q=m['question'][:120], start=m.get('startDate'), end=m.get('endDate'),
                                     closed=m.get('closedTime'), vol=m['volumeNum'], yes=float(op[0]), event=ev.get('slug', ''),
                                     neg=int(bool(m.get('negRisk'))), fees=int(bool(m.get('feesEnabled')))))
                except Exception:
                    continue
            off += 100
            if len(d) < 100 or off > 3000: break
        y, mth = ny, nm
    return rows
if __name__ == '__main__' and len(sys.argv) > 2 and sys.argv[2] == 'confirm':
    rows = list_confirm(); print('confirm markets', len(rows), flush=True)
    with open(OUT + '/markets_confirm.csv', 'w', newline='') as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
    with ThreadPoolExecutor(8) as ex:
        for i, _ in enumerate(ex.map(pull, rows)):
            if i % 500 == 0: print(i, flush=True)
    print('done2')
