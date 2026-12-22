import json,urllib.request,time
from concurrent.futures import ThreadPoolExecutor
from sector import sector
p=json.load(open('prices.json')); c=json.load(open('corp.json'))
H={'User-Agent':'Mozilla/5.0'}
def f(k):
    for pg in (1,2):
        try:
            L=json.loads(urllib.request.urlopen(urllib.request.Request(f"https://m.stock.naver.com/api/stock/{k}/price?pageSize=30&page={pg}",headers=H),timeout=30).read())
        except Exception: return k,None
        for x in L:
            if x['localTradedAt']=='2026-11-13': return k,int(x['closePrice'].replace(',',''))
    return k,None
ks=[k for k,v in c.items() if sector(v['induty'],p[k]['name'])]
with ThreadPoolExecutor(6) as ex: r=dict(ex.map(f,ks))
json.dump(r,open('nov_px.json','w')); print(len(r),sum(v is None for v in r.values()))
