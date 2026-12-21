#!/usr/bin/env python3
"""Snapshot the research datasets DataCite credits to CUNY into data/research-datasets.csv.

One row per DOI. A dataset belongs to a college when one of its creators lists a CUNY
affiliation that names that college (or a center inside it). The CSV is published at
cuny.apievangelist.com/data/research-datasets.csv and mirrored by the NYC API's sync
(the "fruit" path), which serves /cuny/research-datasets and
/cuny/colleges/{slug}/research-datasets. Read-only against DataCite; ~22 requests.
"""
import csv, json, re, time, urllib.parse, urllib.request
from collections import Counter

Q = 'creators.affiliation.name:"City University of New York"'
BASE = "https://api.datacite.org/dois"

# affiliation text -> college slug; first match wins, so specific patterns come first
PATTERNS = [
    (r"school of medicine|sophie davis", "medicine"),
    (r"graduate school of public health|school of public health|\bsph\b", "public-health"),
    (r"newmark|graduate school of journalism", "journalism"),
    (r"school of law|cuny law", "law"),
    (r"school of professional studies", "sps"),
    (r"labor and urban studies|murphy institute", "labor-urban"),
    (r"macaulay", "macaulay"),
    (r"graduate center|graduate school and university center|advanced science research center|\basrc\b|gc cuny|cuny gc", "graduate-center"),
    (r"borough of manhattan|\bbmcc\b", "bmcc"),
    (r"bronx community", "bronx-cc"),
    (r"guttman", "guttman"),
    (r"hostos", "hostos"),
    (r"kingsborough", "kingsborough"),
    (r"laguardia|la guardia", "laguardia"),
    (r"queensborough", "queensborough"),
    (r"city college of technology|city tech|citytech", "city-tech"),
    (r"medgar evers", "medgar-evers"),
    (r"staten island", "csi"),
    (r"john jay", "john-jay"),
    (r"baruch", "baruch"),
    (r"brooklyn college", "brooklyn"),
    (r"hunter", "hunter"),
    (r"lehman", "lehman"),
    (r"queens college", "queens"),
    (r"york college", "york"),
    (r"city college|\bccny\b|grove school|levich", "ccny"),
]
CUNY = re.compile(r"city university of new york|\bcuny\b", re.I)


def get(url):
    for i in range(5):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "cuny.apievangelist.com research snapshot"})
            return json.load(urllib.request.urlopen(req, timeout=120))
        except Exception:
            time.sleep(3 * (i + 1))
    raise SystemExit(f"DataCite failed: {url}")


def college_of(aff):
    a = aff.lower()
    for pat, slug in PATTERNS:
        if re.search(pat, a):
            return slug
    return None


rows, url = [], BASE + "?" + urllib.parse.urlencode(
    {"query": Q, "resource-type-id": "dataset", "page[size]": 1000, "page[cursor]": 1, "affiliation": "true"})
while url:
    d = get(url)
    for r in d["data"]:
        a = r["attributes"]
        colleges, cuny_creators, cuny_affs = [], [], []
        for c in a.get("creators") or []:
            affs = [x.get("name", "") if isinstance(x, dict) else str(x) for x in c.get("affiliation") or []]
            hit = [x for x in affs if CUNY.search(x) or college_of(x)]
            if hit:
                cuny_creators.append(c.get("name", ""))
                for x in hit:
                    cuny_affs.append(x)
                    s = college_of(x)
                    if s and s not in colleges:
                        colleges.append(s)
        if not cuny_creators:
            continue  # matched on a non-creator field; not credited to a CUNY creator
        subj = [s.get("subject", "") for s in a.get("subjects") or [] if s.get("subject")]
        rows.append({
            "doi": a["doi"].lower(),
            "title": ((a.get("titles") or [{}])[0].get("title") or "").strip(),
            "year": a.get("publicationYear") or "",
            "publisher": a.get("publisher") if isinstance(a.get("publisher"), str) else (a.get("publisher") or {}).get("name", ""),
            "repository": (r.get("relationships", {}).get("client", {}).get("data") or {}).get("id", ""),
            "college": colleges[0] if colleges else "cuny",
            "colleges": ";".join(colleges),
            "cunyCreators": "; ".join(dict.fromkeys(cuny_creators)),
            "creatorCount": len(a.get("creators") or []),
            "cunyAffiliations": "; ".join(dict.fromkeys(cuny_affs)),
            "subjects": "; ".join(subj[:10]),
            "license": ((a.get("rightsList") or [{}])[0] or {}).get("rightsIdentifier", "") if a.get("rightsList") else "",
            "url": a.get("url") or "",
            "doiUrl": "https://doi.org/" + a["doi"].lower(),
            "registered": (a.get("registered") or "")[:10],
        })
    url = d.get("links", {}).get("next")
    time.sleep(1)

rows.sort(key=lambda r: (-int(r["year"] or 0), r["doi"]))
with open("data/research-datasets.csv", "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0]))
    w.writeheader()
    w.writerows(rows)
c = Counter(r["college"] for r in rows)
anyc = Counter(x for r in rows for x in (r["colleges"].split(";") if r["colleges"] else []))
json.dump({"generated": time.strftime("%Y-%m-%d"), "query": Q, "rows": len(rows), "byCollege": dict(c.most_common()),
           "anyCollege": dict(anyc.most_common())},
          open("data/research-datasets.json", "w"), indent=1)
print(len(rows), "datasets;", dict(c.most_common()))
