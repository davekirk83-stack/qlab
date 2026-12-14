import json,urllib.request,csv,sys
rows=[]
for y in range(1980,2027):
    for typ in ("Note","Bond"):
        u=f"https://www.treasurydirect.gov/TA_WS/securities/search?type={typ}&startDate={y}-01-01&endDate={y}-12-31&format=json"
        try:
            d=json.load(urllib.request.urlopen(u,timeout=60))
        except Exception as e:
            print(y,typ,"ERR",e,file=sys.stderr); continue
        for r in d:
            rows.append(((r.get("auctionDate") or r.get("competitiveAuctionCloseDate") or r.get("issueDate",""))[:10],r["securityTerm"],r["type"],r.get("reopening",""),r.get("offeringAmount",""),r.get("bidToCoverRatio",""),r.get("highYield",""),r.get("announcementDate","")[:10]))
rows=sorted(set(rows))
with open("data_macro/treasury_auctions.csv","w",newline="") as f:
    w=csv.writer(f);w.writerow("auctionDate term type reopening offering btc highYield announce".split());w.writerows(rows)
print(len(rows))
