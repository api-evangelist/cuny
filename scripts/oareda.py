#!/usr/bin/env python3
"""Snapshot OAREDA's Student Data Book (CUNY's Tableau Server, guest site) as tidy CSVs.

Three views, each exported by Tableau as CSV (no sign-in):
  Enrollment              college x degree level x sector
  DegreesGranted          college x award level x sector
  RetentionandGraduation  first-time freshmen, university-wide, by fall cohort since 2010

Writes data/student-data-book.csv (enrollment + degrees, one row per college x level),
data/retention-cohorts.csv, and data/student-data-book.json (counts + retrieval date).
insights.cuny.edu is CUNY's own server: one request every 30 seconds, matching cuny.edu's crawl-delay.
"""
import csv, datetime, io, json, sys, time, urllib.request

BASE = "https://insights.cuny.edu/t/CUNYGuest/views/StudentDataBook/{view}.csv"
PAGE = "https://insights.cuny.edu/t/CUNYGuest/views/StudentDataBook/{view}"
UA = {"User-Agent": "Mozilla/5.0 (cuny.apievangelist.com student-data-book snapshot)"}

# OAREDA's college labels -> this project's slugs. "All" is CUNY as a whole.
SLUG = {"All": "cuny", "Baruch": "baruch", "BMCC": "bmcc", "Bronx": "bronx-cc", "Brooklyn": "brooklyn", "City": "ccny",
        "Graduate School": "graduate-center", "Guttman": "guttman", "Hostos": "hostos", "Hunter": "hunter", "John Jay": "john-jay",
        "Journalism": "journalism", "Kingsborough": "kingsborough", "LaGuardia": "laguardia", "Labor & Urban Studies": "labor-urban",
        "Law School": "law", "Lehman": "lehman", "Medgar Evers": "medgar-evers", "Medical School": "medicine", "NYCCT": "city-tech",
        "Professional Studies": "sps", "Public Health": "public-health", "Queens": "queens", "Queensborough": "queensborough",
        "Staten Island": "csi", "York": "york"}
# Degrees use upper-case award names; enrollment uses title case. One vocabulary for both.
LEVEL = {"BACHELOR'S": "Baccalaureate", "ASSOCIATE": "Associate", "CERTIFICATE": "Certificate", "ADVANCED CERTIFICATE": "Advanced Certificate",
         "MASTER'S": "Master's", "MASTER'S OF PHILOSOPHY": "Master of Philosophy", "DOCTORAL": "Doctoral", "FIRST-PROFESSIONAL": "First-professional"}


def fetch(view, first=False):
    if not first:
        time.sleep(30)
    req = urllib.request.Request(BASE.format(view=view), headers=UA)
    with urllib.request.urlopen(req, timeout=60) as r:
        text = r.read().decode("utf-8-sig")
    rows = list(csv.DictReader(io.StringIO(text)))
    if not rows:
        sys.exit(f"{view}: empty export")
    return rows


def num(v):
    return (v or "").replace(",", "").strip()


today = datetime.date.today().isoformat()
out, unknown = [], set()
for view, measure, cols in [("Enrollment", "enrollment", ("College", "Enr Col Break Calc 3", "Sector")),
                            ("DegreesGranted", "degrees", ("Deg Row Break Calc 2", "Deg Col Break Calc 1", "Deg Row Break Calc 1"))]:
    for r in fetch(view, first=measure == "enrollment"):
        name, level, sector = (r[c].strip() for c in cols)
        if name not in SLUG:
            unknown.add(name)
            continue
        out.append({"measure": measure, "college": SLUG[name], "oaredaName": name, "sector": sector,
                    "level": LEVEL.get(level, level), "value": num(r["Value or Percent"]),
                    "source": PAGE.format(view=view), "retrieved": today})
if unknown:
    sys.exit(f"unmapped OAREDA college names: {sorted(unknown)}")

ret = [{"cohort": r["Fall Cohort"], "studentType": r["New Student Description"], "outcome": r["Outcome"],
        "yearsFromEntry": r["Years From Entry"], "cohortCount": num(r["Cohort Count"]), "rate": num(r["Rate"]),
        "footnote": r["Footnote"], "source": PAGE.format(view="RetentionandGraduation"), "retrieved": today}
       for r in fetch("RetentionandGraduation")]

for path, rows in [("data/student-data-book.csv", out), ("data/retention-cohorts.csv", ret)]:
    with open(path, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)

by = {}
for r in out:
    if r["value"]:
        by.setdefault(r["measure"], {}).setdefault(r["college"], 0)
        by[r["measure"]][r["college"]] += 1
tot = {m: next((int(r["value"]) for r in out if r["measure"] == m and r["college"] == "cuny" and r["level"] == "All" and r["sector"] == "All" and r["value"]), None)
       for m in ("enrollment", "degrees")}
# Terms confirmed by hand, keyed by the CUNY total they were confirmed against. If the total moves,
# the dashboard has rolled to a new term: the label is dropped until someone confirms the new one.
CONFIRMED = {246503: ("Fall 2025", "2026-12-22: CUNY total 246,503 equals the Mayor's Management Report FY2026 CUNY headcount; its FY2025 figure, 237,671, equals NY Open Data's Fall 2024 total (366h-mnau).")}
DEG_CONFIRMED = {44701: ("2024-25", "2026-12-22: CUNY total 44,701 and doctoral 438 equal NY Open Data ybg5-afvs academic_year 2024-2025 (Sum and DOCTORAL).")}
term = CONFIRMED.get(tot["enrollment"])
dterm = DEG_CONFIRMED.get(tot["degrees"])
if not dterm:
    print(f"WARNING: CUNY degrees total {tot['degrees']} matches no confirmed year", file=sys.stderr)
if not term:
    print(f"WARNING: CUNY enrollment total {tot['enrollment']} matches no confirmed term; the dashboard may have rolled over", file=sys.stderr)
json.dump({"retrieved": today, "enrollmentTerm": term[0] if term else None, "enrollmentTermEvidence": term[1] if term else None,
           "degreesYear": dterm[0] if dterm else None, "degreesYearEvidence": dterm[1] if dterm else None, "rows": len(out), "retentionRows": len(ret),
           "cohorts": [min(r["cohort"] for r in ret), max(r["cohort"] for r in ret)],
           "totals": tot, "byCollege": by,
           "note": "The Tableau export doesn't state the term. enrollmentTerm is set only when the CUNY total matches a term confirmed by hand; degreesYear is set the same way."},
          open("data/student-data-book.json", "w"), indent=1)
print(f"{len(out)} college x level rows, {len(ret)} retention rows, totals {tot}")
