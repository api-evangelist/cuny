#!/usr/bin/env python3
"""Snapshot every Academic Works record (OAI-PMH, oai_dc) into data/academic-works.csv.

One row per record. college comes from the record's setSpecs: publication:<prefix> is a
college community (the AW map in scripts/build.py). set is the most specific collection.
The CSV is published at cuny.apievangelist.com/data/academic-works.csv and mirrored by the
NYC API sync (fruit path), which serves /cuny/scholarship and /cuny/colleges/{slug}/scholarship.
Read-only; ~360 requests at one every ~1.5s. Abstracts are left out to keep the file small.
"""
import csv, json, re, sys, time, urllib.parse, urllib.request, xml.etree.ElementTree as ET
from collections import Counter

sys.path.insert(0, "scripts")
BASE = "https://academicworks.cuny.edu/do/oai/"
NS = {"o": "http://www.openarchives.org/OAI/2.0/", "dc": "http://purl.org/dc/elements/1.1/"}
src = open("scripts/build.py").read()
AW = eval(re.search(r"^AW = (\{.*?\})", src, re.S | re.M).group(1))
PREFIX = {v: k for k, v in AW.items()}
SETS = dict(tuple(x) for x in json.load(open("data/academicworks-sets.json")))


def get(url):
    for i in range(6):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "cuny.apievangelist.com Academic Works snapshot"})
            return urllib.request.urlopen(req, timeout=120).read()
        except Exception as e:
            print("retry", i, e, file=sys.stderr)
            time.sleep(10 * (i + 1))
    raise SystemExit(f"OAI failed: {url}")


rows, url, page = [], BASE + "?verb=ListRecords&metadataPrefix=oai_dc", 0
while url:
    root = ET.fromstring(get(url))
    for rec in root.iterfind(".//o:record", NS):
        h = rec.find("o:header", NS)
        if h.get("status") == "deleted":
            continue
        specs = [s.text for s in h.findall("o:setSpec", NS)]
        tops = [s.split(":", 1)[1] for s in specs if s.split(":", 1)[1] in PREFIX]
        college = PREFIX[tops[0]] if tops else "cuny"
        leaf = max(specs, key=len) if specs else ""
        dc = rec.find(".//{http://www.openarchives.org/OAI/2.0/oai_dc/}dc")
        f = lambda t: [e.text.strip() for e in dc.findall(f"dc:{t}", NS) if e.text and e.text.strip()] if dc is not None else []
        date = (f("date") or [""])[0]
        links = [x for x in f("identifier") if x.startswith("http")]
        rows.append({"identifier": h.findtext("o:identifier", namespaces=NS), "title": (f("title") or [""])[0],
                     "creators": "; ".join(f("creator")), "date": date[:10], "year": date[:4],
                     "type": (f("type") or [""])[0], "college": college, "colleges": ";".join(PREFIX[t] for t in dict.fromkeys(tops)),
                     "collection": leaf.split(":", 1)[-1], "collectionName": SETS.get(leaf, ""),
                     "subjects": "; ".join(f("subject")[:10]), "url": links[0] if links else "",
                     "pdf": next((x for x in links if "viewcontent" in x), ""), "datestamp": h.findtext("o:datestamp", namespaces=NS)[:10]})
    tok = root.find(".//o:resumptionToken", NS)
    url = BASE + "?verb=ListRecords&resumptionToken=" + urllib.parse.quote(tok.text) if tok is not None and tok.text else None
    page += 1
    if page % 25 == 0:
        print(page, len(rows), flush=True)
    time.sleep(1.5)

with open("data/academic-works.csv", "w", newline="") as fh:
    w = csv.DictWriter(fh, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
c = Counter(r["college"] for r in rows)
anyc = Counter(x for r in rows for x in (r["colleges"].split(";") if r["colleges"] else []))
json.dump({"generated": time.strftime("%Y-%m-%d"), "source": BASE, "rows": len(rows), "byCollege": dict(c.most_common()),
           "anyCollege": dict(anyc.most_common()), "byType": dict(Counter(r["type"] for r in rows).most_common(15))},
          open("data/academic-works.json", "w"), indent=1)
print(len(rows), "records;", dict(c.most_common()))
