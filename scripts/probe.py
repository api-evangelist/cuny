"""Probe each CUNY college for the public machine-readable surfaces: WordPress REST,
Academic Works OAI-PMH set, and row counts in each NY Open Data dataset. Read-only GETs."""
import json, urllib.request, urllib.parse, re, datetime, concurrent.futures as cf
UA={"User-Agent":"Mozilla/5.0 (compatible; cuny-api-exploration/1.0)"}
def get(url, t=20):
    try:
        r=urllib.request.urlopen(urllib.request.Request(url,headers=UA),timeout=t)
        return r.status, r.headers.get("content-type",""), r.read(20000000)
    except urllib.error.HTTPError as e: return e.code,"",b""
    except Exception as e: return 0,str(e)[:60],b""
C=json.load(open("data/colleges.json"))
DS={"campus":("irqs-74ez","campus"),"retention":("ba86-tr5c","college"),"programs":("28gk-bu58","college"),"enrollment":("487n-fp4r","college_name"),"headcount":("95p4-ep6e","cuny_institution")}
s,_,b=get("https://academicworks.cuny.edu/do/oai/?verb=ListSets"); sets=re.findall(rb"<setSpec>([^<]+)</setSpec>\s*<setName>([^<]+)</setName>",b)
sets=[(a.decode(),n.decode()) for a,n in sets]
json.dump(sets,open("data/academicworks-sets.json","w"),indent=1)
def count(ds,col,vals):
    vals=[v for v in (vals if isinstance(vals,list) else [vals]) if v]
    if not vals: return None
    w=" OR ".join(f"{col}='{v}'" for v in vals)
    s,_,b=get(f"https://data.ny.gov/resource/{ds}.json?"+urllib.parse.urlencode({"$select":"count(*)","$where":w}))
    try: return int(list(json.loads(b)[0].values())[0])
    except: return None
def probe(c):
    h=c["host"].split("/")[0]; out={"slug":c["slug"],"checked":datetime.date.today().isoformat()}
    for u in ([f"https://{h}/wp-json/",f"https://www.{h}/wp-json/"] if c["slug"]!="medicine" else []):
        s,ct,b=get(u)
        if s==200 and "json" in ct:
            try: j=json.loads(b)
            except Exception: j=None
            if isinstance(j,dict):
                out["wordpress"]={"url":u,"name":j.get("name"),"namespaces":j.get("namespaces",[])[:40]}
                ps,_,pb=get(u.rstrip("/")+"/wp/v2/posts?per_page=1")
                try: out["wordpress"]["posts"]= ps==200 and len(json.loads(pb))>0
                except Exception: out["wordpress"]["posts"]=False
                out["wordpress"]["postsStatus"]=ps
                break
        out.setdefault("wordpress_tries",[]).append([u,s])
    out["opendata"]={k:count(DS[k][0],DS[k][1],c["names"].get(k)) for k in DS}
    return out
with cf.ThreadPoolExecutor(8) as ex: res=list(ex.map(probe,C))
json.dump(res,open("data/probe.json","w"),indent=1)
for r in res: print(r["slug"], "WP" if "wordpress" in r else "--", r["opendata"])
print(len(sets),"academicworks sets")
