"""Call every bound operation's x-source once (limit 1) and report any that return nothing. Read-only."""
import json, urllib.request, urllib.parse, concurrent.futures as cf
UA={"User-Agent":"Mozilla/5.0 (compatible; cuny-api-exploration/1.0)"}
m=json.load(open("data/manifest.json"))
def call(c,o):
    s=o["source"]
    if s["kind"]=="soda": url=s["url"]+"?"+urllib.parse.urlencode({"$where":s["where"],"$limit":1})
    elif s["kind"]=="oai-pmh": url=s["url"]+"?"+urllib.parse.urlencode(s["params"])
    elif s["kind"]=="wordpress": url=s["url"]+"?"+urllib.parse.urlencode({"per_page":1})
    else: return None
    try:
        b=urllib.request.urlopen(urllib.request.Request(url,headers=UA),timeout=40).read()
        ok = (len(json.loads(b))>0) if s["kind"]!="oai-pmh" else (b"<record>" in b or b"<set>" in b)
    except Exception as e: ok=False
    return (c["slug"],o["operationId"],ok,url)
jobs=[(c,o) for c in m["colleges"] for o in c["operations"] if o["status"]=="bound"]
with cf.ThreadPoolExecutor(8) as ex: res=[r for r in ex.map(lambda a:call(*a),jobs) if r]
bad=[r for r in res if not r[2]]
print(f"{len(res)-len(bad)}/{len(res)} bound operations returned data")
for r in bad: print("EMPTY",r)
