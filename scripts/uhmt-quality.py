"""Measure the NY-uHMT station files (read-only; files fetched to a scratch dir, never republished).
Writes pilots/ny-uhmt/stations.json: station metadata (from the network's readme) + our quality measures."""
import csv, json, sys, os, datetime as dt, collections, re
SRC = sys.argv[1]
META = {  # from https://datadb.noaacrest.org/public/uhmt/readme.docx (2022-12-07)
 1:("QBG","Queens Botanical Garden","Garden","43-50 Main St, Flushing, NY 11355",40.75062,-73.82873),
 2:("QCC","Queensborough Community College","College","222-05 56th Ave, Bayside, NY 11364",40.75685,-73.7562),
 3:("REM","Ronald Edmonds Learning Center MS113","School","300 Adelphi St, Brooklyn, NY 11205",40.68843,-73.97116),
 4:("BRW","James Madison High School","School","3787 Bedford Ave, Brooklyn, NY 11229",40.609793,-73.948326),
 5:("MTP","Middletown Plaza (NYCHA)","Housing","3033 Middletown Rd, Bronx, NY 10461",40.84375,-73.83107),
 6:("DKN","Dyckman Houses (NYCHA)","Housing","3754 10th Ave, New York, NY 10034",40.86086,-73.92219),
 7:("WBG","Williamsburg Houses (NYCHA)","Housing","176 Maujer St, Brooklyn, NY 11206",40.71064,-73.94253),
 8:("PGD","Eagle Academy for Young Men of Harlem","School","6 Edgecombe Ave, New York, NY 10030",40.81738,-73.947514),
 9:("FRW","Far Rockaway (NYCHA)","Housing","38-20 Beach Channel Dr, Far Rockaway, NY 11691",40.59684,-73.77221),
 10:("BAY","BayView (NYCHA)","Housing","61 Pike St, New York, NY 10002",40.63361,-73.88611),
 11:("BPK","Baisley Park","Housing","116-45 Guy R Brewer Blvd, Jamaica, NY 11434",40.68531,-73.78296),
 12:("ERV","East River (NYCHA)","Housing","418 East 105th Street, New York, NY 10029",40.78849,-73.94018),
 13:("AST","Astoria Houses (NYCHA)","Housing","4-25 Astoria Blvd, Astoria, NY 11102",40.77306,-73.93289),
 14:("HBR","Haber Houses (NYCHA)","Housing","2410 Surf Ave, Brooklyn, NY 11224",40.57338,-73.99098),
 15:("WWM","Walt Whitman Middle School","School","72 Veronica Place, Brooklyn, NY 11226",40.64836,-73.95343),
 16:("JHS","JHS 14 Shellbank Intermediate School","School","2424 Batchelder St, Brooklyn, NY 11235",40.59292,-73.93793),
 17:("BHS","BASE High School, Brooklyn Botanic Garden","School","883 Classon Ave, Brooklyn, NY 11225",40.67004,-73.96102),
 18:("MDC","Mary D. Carter School (PS151Q)","School","50-05 31st Ave, Woodside, NY 11377",40.75761,-73.90819),
}
LO, HI = dt.datetime(2017,1,1), dt.datetime(2026,12,31)  # the network began in 2017; outside this, the logger clock was wrong
out = []
for f in sorted(os.listdir(SRC)):
    m = re.match(r"Site(\d+)_(.+)_Fifteen\.csv", f)
    if not m: continue
    site = int(m.group(1)); meta = META.get(site)
    n = bad_ts = 0; good = []; years = collections.Counter(); null = collections.Counter()
    for r in csv.DictReader(open(os.path.join(SRC, f))):
        n += 1
        try: t = dt.datetime.strptime(r["TIMESTAMP"], "%Y-%m-%d %H:%M:%S")
        except ValueError: bad_ts += 1; continue
        if not (LO <= t <= HI): bad_ts += 1; continue
        good.append(t); years[t.year] += 1
        for k in ("AirTF", "RH", "Rainfall_Tot"):
            if r.get(k) in ("", "NAN", "NaN", None): null[k] += 1
    good.sort()
    span_days = (good[-1] - good[0]).days + 1 if good else 0
    expected = span_days * 96
    out.append({
        "id": m.group(2).lower().replace("_", "-"), "site": site, "code": meta[0] if meta else None, "name": meta[1] if meta else m.group(2).replace("_", " "),
        "type": meta[2] if meta else None, "address": meta[3] if meta else None,
        "lat": meta[4] if meta else None, "long": meta[5] if meta else None,
        "file": f"https://datadb.noaacrest.org/public/uhmt/Processed_Data/{f}",
        "variables": ["AirTF", "RH", "Rainfall_Tot"],
        "rows": n, "rowsOutsidePlausibleDates": bad_ts,
        "firstObservation": good[0].isoformat() if good else None,
        "lastObservation": good[-1].isoformat() if good else None,
        "completeness": round(len(good) / expected, 3) if expected else None,
        "nullReadings": dict(null), "rowsByYear": dict(sorted(years.items())),
    })
    if meta is None: out[-1]["note"] = "Not in the network readme's station table; the file name has a site number the table gives to another station"
json.dump({"source": "https://datadb.noaacrest.org/public/uhmt/", "policy": "https://crest.cuny.edu/uhmt/data.html",
           "measured": dt.date.today().isoformat(), "stations": out}, open("pilots/ny-uhmt/stations.json", "w"), indent=1)
for s in out: print(s["site"], s["code"], s["name"][:28].ljust(28), s["firstObservation"][:10], s["lastObservation"][:10], s["completeness"], s["rowsOutsidePlausibleDates"])
